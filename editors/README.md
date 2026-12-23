# blood-ml in your editor

All three give you colours, errors as you type, definitions on hover, go to definition, and formatting.

They run `blood-ml lsp`, so first put `blood-ml` on your `PATH`, from the top of this repository:

```sh
blood build -o ~/.blood/bin/blood-ml
```

Do it again after an update, and restart the editor.

## Zed

Run `zed: install dev extension` and choose the `editors/zed` folder. Zed builds it with [Rust](https://rustup.rs).

## VS Code, Cursor and others like them

It isn't on a marketplace yet, so build it with Node:

```sh
cd editors/vscode
npm install
npm run package
code --install-extension blood-ml.vsix      # or: cursor --install-extension blood-ml.vsix
```

You can also run `Extensions: Install from VSIX...` in the editor. Files are formatted when you save them; `"[mbl]": { "editor.formatOnSave": false }` turns that off. If `blood-ml` isn't on your `PATH`, set `blood-ml.path`.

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

## Other editors

Any editor that speaks the language server protocol can run `blood-ml lsp` for `.mbl` files. For colours there is a tree-sitter grammar in [tree-sitter](tree-sitter), and a TextMate one in [vscode/syntaxes](vscode/syntaxes).
