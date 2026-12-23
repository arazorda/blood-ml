# blood-ml in your editor

Each of these gives you colours, errors as you type, definitions on hover, go to definition, and formatting.

They run `blood-ml lsp`, so first put `blood-ml` on your `PATH`, from the top of this repository:

```sh
blood build -o ~/.blood/bin/blood-ml
```

Do it again after an update, and restart the editor.

## Zed

Run `zed: install dev extension` and choose the `editors/zed` folder. Zed builds it with [Rust](https://rustup.rs).

Click the triangle beside `def main()` to run the package, or beside a test to run tests with that exact title. The tasks use `blood-ml` on your `PATH` and a POSIX shell. For a title with escapes, use the command line.

## VS Code, Cursor and others like them

It isn't on a marketplace yet, so build it with Node 22 or newer.

```sh
cd editors/vscode
npm ci
npm run package
code --install-extension blood-ml.vsix      # or: cursor --install-extension blood-ml.vsix
```

You can also run `Extensions: Install from VSIX...` in the editor. Files are formatted when you save them; `"[mbl]": { "editor.formatOnSave": false }` turns that off. If `blood-ml` isn't on your `PATH`, set `blood-ml.path`.

**Run Test** appears above each test. **Show Generated Blood** opens the last translation alongside the source. **Convert Blood File to blood-ml** keeps the original. See [the extension](vscode) for snippets and check and test tasks.

## Neovim

You need Neovim 0.11 or newer, and a C compiler for the colours. With lazy.nvim, or LazyVim (in `lua/plugins/blood-ml.lua`):

```lua
return {
  "arazorda/blood-ml",
  lazy = false,
  config = function(plugin)
    vim.opt.rtp:append(plugin.dir .. "/editors/nvim")
    require("blood-ml").setup()
  end,
}
```

From a clone, `{ dir = "~/path/to/blood-ml/editors/nvim", lazy = false }` is enough. `setup({ cmd = { "/path/to/blood-ml", "lsp" } })` starts another `blood-ml`. The grammar is built the first time you open a `.mbl` file. LazyVim formats on save by itself; otherwise, call `vim.lsp.buf.format()`.

* `:BloodMlGenerated` opens the last translation in a split.
* `:BloodMlTest` on a test header saves the file and runs that test. It needs the grammar and a title without escapes.
* `:BloodMlConvert` saves the open `.blood` file and writes a new `.mbl` beside it. Move one out of the package before checking.

## Helix

Add [these entries](helix/languages.toml) to your `languages.toml`. For colours, run the following from the top of this repository. Use the config folder shown by `hx --health` if yours is elsewhere.

```sh
mkdir -p ~/.config/helix/runtime/queries/mbl
cp editors/tree-sitter/queries/highlights.scm ~/.config/helix/runtime/queries/mbl/
hx --grammar fetch
hx --grammar build
hx --health mbl
```

If you already use `use-grammars.only`, include `mbl`. When updating the grammar, copy the highlights again.

## Other editors

Any editor that speaks the language server protocol can run `blood-ml lsp` for `.mbl` files. For colours there is a tree-sitter grammar in [tree-sitter](tree-sitter), and a TextMate one in [vscode/syntaxes](vscode/syntaxes).
