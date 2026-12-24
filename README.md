# blood-ml

ML-style syntax for [Blood](https://github.com/anomalyco/blood). You write `.mbl` files; blood-ml turns them into readable `.blood` files, runs stock `blood` on those, and points any error back at your `.mbl` line.

```haskell
module shop

import std.num (parse_u64)

pub type Percent = u64 where self <= 100

pub record Line
  pub sku   : str
  pub price : u64
  pub qty   : u64 = 1

pub def discount(price : u64, off : Percent) -> u64
  ensures result <= price =
  price - price * off / 100

pub def quantity(text : str) -> u64 =
  text.trim() |> parse_u64 ?? 1

pub def sum_to(n : u64) -> u64 =
  loop go(i = 0, acc = 0) =
    if i > n then acc else go(i + 1, acc + i)

test "a quarter off" =
  assert discount(200, 25) == 150
```

Traits, services and concurrency read the same way:

```haskell
pub service Rates
  def rate(code : str) -> u64

pub layer Rates.Fixed(value : u64) provides Rates
  def rate(code : str) -> u64 = value

pub def both() -> u64
  needs Rates, std.tasks.Tasks =
  let (a, b) = all
    Rates.rate("EUR")
    Rates.rate("USD")
  a + b

pub def total(prices : Vec u64, off : Percent) -> u64 =
  prices.fold(0) \(sum, price) -> sum + cut(price)
  where
    def cut(price : u64) -> u64 = discount(price, off)
```

This is v0.0.10, and blood-ml is written in itself: see [src](src). The syntax, what comes later and why are in [FUTURE.md](FUTURE.md); what to watch out for is in [LIMITS.md](LIMITS.md).

## Use it

Build with stock Blood (tested with 0.0.22).

```sh
blood build -o blood-ml      # in this folder
```

By default blood-ml looks for `blood` on `PATH`. To choose a compiler for the CLI and language server, run `export BLOOD=/path/to/blood` before starting them. A relative path such as `./tools/blood` starts at the launch directory, even when the editor checks a temporary copy. An empty value restores the default. An invalid path reports an error without trying another compiler.

Then, in any Blood package or workspace that holds `.mbl` files:

```sh
blood-ml new my-app                                    # or --lib / --workspace
blood-ml check [--json]
blood-ml lint [--dead] [--json]
blood-ml build -o app                                  # takes `blood build` flags
blood-ml test                                          # takes `blood test` flags, such as -k NAME
blood-ml run -- ARGS                                   # also: bench, profile
blood-ml clean                                         # removes generated Blood
blood-ml fmt [--check] [--diff] [--stdin | FILES]      # --diff never writes
blood-ml convert --stdin | [--replace] (FILES | --package [DIR])
blood-ml --version
```

Use `--color=auto|always|never` (or `NO_COLOR`) for diagnostic colours. `--json` emits `{"ok":true,"diagnostics":[]}` with 1-based lines/columns and half-open byte ranges.

The Blood goes to `src/generated/`, or to `generated/` when the package has no `src`. blood-ml only replaces or deletes files there that it wrote itself. `.mbl` and `.blood` files can share a package and a module, so anything blood-ml lacks can go in a `.blood` file beside it.

The [cookbook](docs/cookbook.md) shows early returns, record updates, constant patterns, raw multiline strings, number bounds, set iteration and byte buffers. [From Blood to blood-ml](docs/from-blood.md) puts the two languages side by side and shows how to move a package one file at a time.

`convert` turns Blood you already have into blood-ml, comments and line breaks included (`--stdin` also converts bare declarations and expressions; `--package --replace` converts a package and updates explicit `batches` paths in `package.blood`). It translates its result back, and only writes a file that means exactly the same. What blood-ml has no words for it refuses, and says where. Of the 5,577 files that make up Blood (its compiler, library, packages and apps) it takes 5,570.

## In your editor

There are extensions for Zed, VS Code (and Cursor) and Neovim, and a configuration for Helix: colours, errors and lint warnings as you type, quick fixes, hover (including `std` and dependencies), go to definition, outlines, workspace symbol search, scoped completion, signature help, references, conservative local rename, folding, formatting, and running individual tests. [editors](editors) says how to install each.

Your files are never touched while you type: unsaved text is checked in a copy under `~/.cache/blood-ml`. Lint runs after a clean check, and local rename refuses ambiguous edits.

## Examples

* [examples/ledger](examples/ledger): a 350-line budget report. Try `blood-ml run -- sample.txt` there.
* [examples/shop](examples/shop): the v0.0.1 and v0.0.2 examples from `FUTURE.md`.
* [examples/forms](examples/forms): every form at least once.
* [examples/tea](examples/tea): most of the language on one page, as in [this picture](examples/tea/tea.png).
* [examples/today](examples/today): a to-do list in a native window, using Blood's `ui`. Run `blood pkg fetch` there, then `blood-ml run -- list.md`.

<img src="examples/today/today.png" width="420" alt="The to-do list: a progress bar, a text field, a filter and five tasks, two of them ticked">

`examples/check.sh` tests all five. The first run downloads `ui`. It also converts the Blood in [tests/convert](tests/convert) and checks that its tests end as before, which needs Python 3.

## What may surprise you

* **Plain parameters are borrows.** `def id(x : a) -> a = x` is refused, because `x` still belongs to the caller. Write `def id(move x : a) -> a = x` to take it over, `mut x` to change it, or return `x.clone()`.
* **Calls have no space: `f(a, b)`.** `f a` works for one simple argument. There is no currying.
* **Brackets with nothing in them hand over nothing.** `.Ok ()` puts the value `()` in `.Ok`; `.Ok()` is refused.
* **A loop's name must be the last thing a step does.** `go(i + 1)` goes round again; any other last value ends the loop. `1 + go(i)` is an error.
* **A lambda that is kept can't use what is around it.** `let f : fn u64 -> u64 = \x -> x + 1` works, but `\x -> x + n` only goes straight into a call.

[LIMITS.md](LIMITS.md) has the full list, with what to do instead.

## Work on it

```sh
blood check && blood test && blood lint
examples/check.sh
```

blood-ml is written in blood-ml, and the Blood it becomes is in `src/generated`, so plain `blood` can build it. After a change in `src/*.mbl`, run `./blood-ml check` and then `blood build -o blood-ml`.

`lex` → `parse*` → `ast` → `emit*` is the translation. `report` and `remap` bring errors back, `relay` those of a running program, and `project` handles files. `format` is `fmt`. For `convert`, `blood_*` read Blood into the same tree and `print*` write it as blood-ml. For editors, `server` speaks the protocol (`rpc`), checks in a copy (`shadow`) and asks `blood lsp` about names (`asker`).

## License

[MIT](LICENSE)
