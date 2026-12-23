-- blood-ml in Neovim 0.11 or newer: colours, errors as you type, hover, go to definition, formatting.
local M = {}

local here = vim.fs.dirname(vim.fs.dirname(vim.fs.abspath(debug.getinfo(1, "S").source:sub(2))))
local grammar = vim.fs.normalize(here .. "/../tree-sitter/src")

--- Compiles the grammar when it is missing or older than its source. Returns where it is, or nil and why.
local function parser()
  local source = grammar .. "/parser.c"
  local out = vim.fn.stdpath("data") .. "/blood-ml/mbl.so"
  local made, from = vim.uv.fs_stat(out), vim.uv.fs_stat(source)
  if not from then
    return made and out, "there is no grammar at " .. source
  end
  if made and made.mtime.sec >= from.mtime.sec then
    return out
  end
  vim.fn.mkdir(vim.fs.dirname(out), "p")
  -- Built beside and moved over, so another Neovim never loads half a file.
  local new = out .. "." .. vim.uv.os_getpid()
  local ok, ran = pcall(function()
    return vim.system({ vim.env.CC or "cc", "-shared", "-fPIC", "-O2", "-I", grammar, source, grammar .. "/scanner.c", "-o", new }):wait()
  end)
  if not ok or ran.code ~= 0 then
    return made and out, "a C compiler is needed to build its grammar: " .. (ok and ran.stderr or tostring(ran))
  end
  vim.uv.fs_rename(new, out)
  return out
end

--- What a line says about the one below it.
local function opens(line)
  line = line:gsub("%s*%-%-.*$", "")
  local last = line:match("([%w_]+)$")
  local words = { ['do'] = 1, quote = 1, loop = 1, of = 1, ["then"] = 1, ["else"] = 1, try = 1, catch = 1, where = 1, all = 1, race = 1, race_ok = 1, scope = 1, fork = 1, defer = 1, errdefer = 1 }
  local first = line:match("^%s*(%a+)")
  -- A body starts in the column of the lines about its function, not further in.
  local clauses = { needs = 1, fails = 1, from = 1, deriving = 1, given = 1, forall = 1, allows = 1, requires = 1, ensures = 1 }
  if clauses[first] then
    return false
  end
  local head = line:gsub("^%s*pub%s+", ""):gsub("^%s*priv%s+", ""):gsub("^%s*shareable%s+", ""):gsub("^%s*extern%s+", ""):gsub("^%s*linear%s+", "")
  local holds = head:match("^(%a+)%s")
  return line:match("=$") and not line:match("[=<>!]=$")
    or line:match("%->$")
    or line:match("%?%?$")
    or line:match("%f[%w_]loop %b()$")
    or line:match("[%(%[{]$")
    or (last and words[last])
    or first == "for" or first == "while" or first == "provide"
    or line:match("%f[%w_]with_timeout%b()$") or line:match("%f[%w_]scope%b()$")
    or ((holds == "trait" or holds == "impl" or holds == "service" or holds == "layer" or holds == "record") and not line:match("="))
    or (head:match("^%s*def%s") and not line:match("="))
end

--- The indent of line `vim.v.lnum`, for 'indentexpr'.
function M.indent()
  local above = vim.fn.prevnonblank(vim.v.lnum - 1)
  if above == 0 then
    return 0
  end
  local width = vim.fn.indent(above) + (opens(vim.fn.getline(above)) and 2 or 0)
  local first = vim.fn.getline(vim.v.lnum):match("^%s*(%S+)")
  if first == "else" or first == "catch" then
    -- Under the `if` or `try` it belongs to: the nearest line further left.
    for at = above, 1, -1 do
      local word = vim.fn.getline(at):match("^%s*(%a+)")
      if vim.fn.getline(at):match("%S") and vim.fn.indent(at) < width and (word == "if" or word == "try" or word == "else" or word == "let") then
        return vim.fn.indent(at)
      end
    end
  end
  return width
end

--- `opts.cmd` is how to start the server, if `blood-ml` isn't on the PATH.
function M.setup(opts)
  if M.ready then
    return
  end
  M.ready = true
  vim.filetype.add({ extension = { mbl = "mbl" } })
  vim.lsp.config("blood_ml", {
    cmd = opts and opts.cmd or { "blood-ml", "lsp" },
    filetypes = { "mbl" },
    root_markers = { "workspace.blood", "package.blood" },
  })
  vim.lsp.enable("blood_ml")

  local function start(buf)
    local o = vim.bo[buf]
    o.commentstring = "-- %s"
    o.comments = ":---,:--"
    o.expandtab, o.shiftwidth, o.softtabstop, o.tabstop = true, 2, 2, 2
    o.indentexpr = "v:lua.require'blood-ml'.indent()"
    o.indentkeys = "o,O,!^F,=else,=catch"
    if M.loaded == nil then
      local path, why = parser()
      M.loaded = path and pcall(vim.treesitter.language.add, "mbl", { path = path }) or false
      if not M.loaded then
        vim.notify("blood-ml: no colours, because " .. (why or "its grammar can't be loaded"), vim.log.levels.WARN)
      end
    end
    if M.loaded then
      vim.treesitter.start(buf, "mbl")
    end
  end
  vim.api.nvim_create_autocmd("FileType", {
    group = vim.api.nvim_create_augroup("blood-ml", {}),
    pattern = "mbl",
    callback = function(e)
      start(e.buf)
    end,
  })
  -- Files opened before this ran, as when a plugin manager loads it late.
  for _, buf in ipairs(vim.api.nvim_list_bufs()) do
    if vim.api.nvim_buf_is_loaded(buf) and vim.api.nvim_buf_get_name(buf):match("%.mbl$") then
      vim.bo[buf].filetype = "mbl"
    end
  end
end

return M
