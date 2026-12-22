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

This is v0.5. The syntax, what comes later and why are in [FUTURE.md](FUTURE.md); what to watch out for is in [LIMITS.md](LIMITS.md).

## Use it

You need `blood` on your `PATH` (tested with 0.0.19).

```sh
blood build -o blood-ml      # in this folder
```

Then, in any Blood package or workspace that holds `.mbl` files:

```sh
blood-ml check
blood-ml test                # takes `blood test` flags, such as -k NAME
blood-ml run -- ARGS
blood-ml fmt                 # one look for every .mbl file; --check only lists
```

The Blood goes to `src/generated/`, or to `generated/` when the package has no `src`. blood-ml only replaces or deletes files there that it wrote itself. `.mbl` and `.blood` files can share a package and a module, so anything blood-ml lacks can go in a `.blood` file beside it.

## In Zed

The extension gives you colours, errors as you type, definitions on hover, go to definition, and formatting when you save.

1. Put `blood-ml` on your `PATH`: `blood build -o ~/.blood/bin/blood-ml` in this folder.
2. In Zed, run `zed: install dev extension` and choose this repository's `editors/zed` folder. Zed builds it with [Rust](https://rustup.rs).
3. Open a `.mbl` file.

Your files are never touched: what you type is checked in a copy under `~/.cache/blood-ml`. Any other editor that speaks the language server protocol can run `blood-ml lsp`, and [editors/tree-sitter](editors/tree-sitter) has the grammar.

## Examples

* [examples/ledger](examples/ledger): a 350-line budget report. Try `blood-ml run -- sample.txt` there.
* [examples/shop](examples/shop): the v0.1 and v0.2 examples from `FUTURE.md`.
* [examples/forms](examples/forms): every form at least once.
* [examples/tea](examples/tea): most of the language on one page, as in [this picture](examples/tea/tea.png).
* [examples/today](examples/today): a to-do list in a native window, using Blood's `ui`. Run `blood pkg fetch` there, then `blood-ml run -- list.md`.

<img src="examples/today/today.png" width="420" alt="The to-do list: a progress bar, a text field, a filter and five tasks, two of them ticked">

`examples/check.sh` tests all five. The first run downloads `ui`.

## What may surprise you

* **Plain parameters are borrows.** `def id(x : a) -> a = x` is refused, because `x` still belongs to the caller. Write `def id(move x : a) -> a = x` to take it over, `mut x` to change it, or return `x.clone()`.
* **Calls have no space: `f(a, b)`.** `f a` works for one simple argument. There is no currying.
* **A loop's name must be the last thing a step does.** `go(i + 1)` goes round again; any other last value ends the loop. `1 + go(i)` is an error.
* **Lambdas only go straight into a call.** Blood can't store one in a value yet.

[LIMITS.md](LIMITS.md) has the full list, with what to do instead.

## Work on it

```sh
blood check && blood test && blood lint
examples/check.sh
```

`src/lex.blood` → `parse*.blood` → `ast.blood` → `emit*.blood` is the translation. `report.blood` and `remap.blood` bring errors back, `relay.blood` those of a running program, and `project.blood` handles files. `format.blood` is `fmt`. For editors, `server.blood` speaks the protocol (`rpc.blood`), checks in a copy (`shadow.blood`) and asks `blood lsp` about names (`asker.blood`).
