-- Sets itself up when this folder is a plugin of its own. Call `setup` first to change anything.
if vim.fn.has("nvim-0.11") == 1 then
  require("blood-ml").setup()
end
