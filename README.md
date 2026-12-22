# mlblood

ML-style syntax for [Blood](https://github.com/anomalyco/blood). You write `.mbl` files; mlblood turns them into readable `.blood` files, runs stock `blood` on those, and points any error back at your `.mbl` line.

```haskell
module shop

import std.num (parse_u64)

pub type Percent = u64 where self <= 100

pub record Line
  pub sku   : str
  pub price : u64
  pub qty   : u64 = 1

pub def discount(price : u64, off : Percent) -> u64
  ensures result <= price
=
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
  needs Rates, std.tasks.Tasks
=
  let (a, b) = all
    Rates.rate("EUR")
    Rates.rate("USD")
  a + b

pub def total(prices : Vec u64, off : Percent) -> u64 =
  prices.fold(0, \(sum, price) -> sum + cut(price))
  where
    def cut(price : u64) -> u64 = discount(price, off)
```

This is v0.2. The syntax, what comes later and why are in [FUTURE.md](FUTURE.md).

## Use it

You need `blood` on your `PATH` (tested with 0.0.19).

```sh
blood build -o mlblood      # in this folder
```

Then, in any Blood package that holds `.mbl` files:

```sh
mlblood check
mlblood test                # takes `blood test` flags, such as -k NAME
mlblood run -- ARGS
```

The Blood goes to `src/generated/`, or to `generated/` when the package has no `src`. mlblood only replaces or deletes files there that it wrote itself. `.mbl` and `.blood` files can share a package and a module, so anything mlblood lacks can go in a `.blood` file beside it.

## Examples

* [examples/ledger](examples/ledger): a 350-line budget report. Try `mlblood run -- sample.txt` there.
* [examples/shop](examples/shop): the v0.1 and v0.2 examples from `FUTURE.md`.
* [examples/forms](examples/forms): every form at least once.

`examples/check.sh` tests all three.

## What may surprise you

* **Plain parameters are borrows.** `def id(x : a) -> a = x` is refused, because `x` still belongs to the caller. Write `def id(move x : a) -> a = x` to take it over, `mut x` to change it, or return `x.clone()`.
* **Calls have no space: `f(a, b)`.** `f a` works for one simple argument. There is no currying.
* **A loop's name must be the last thing a step does.** `go(i + 1)` goes round again; any other last value ends the loop. `1 + go(i)` is an error.
* **Lambdas only go straight into a call.** Blood can't store one in a value yet.
* **A `catch` arm names the error's type**: `LineError.TooShort -> ..`, not `.TooShort -> ..`.
* **No plain type aliases.** `type Row = u64` needs a `where` rule. `newtype Row = u64` makes a type of its own; `.raw` gets the value back.
* **A `where` helper sees its function's parameters, not its `let`s.** Pass those in.
* **`Option.map` gives its input away, `Vec.map` only lends it.** So it is `o.map(\(move x) -> x + 1)`, but `xs.map(\x -> x + 1)`.
* **Every `fork` has to be joined on every path.** Join them all before the first `?`: `let p = x.join()`, `let q = y.join()`, then `p? + q?`.
* **Bare numbers sometimes need a type**: `let total : u64 = 0`.
* **A one-word test title can clash with a function of the same name.**

## Known gaps

* A crash under `mlblood run` names the generated `.blood` line. `mlblood test` names the `.mbl` line.
* Only the commonest refusals are reworded. The rest keep Blood's wording, without its hint.
* `blood lint` reports on the generated files.
* In a workspace, `mlblood` translates only the package you are in. Run it once in each member that has `.mbl` files, or Blood finds the others empty.

## Work on it

```sh
blood check && blood test && blood lint
examples/check.sh
```

`src/lex.blood` → `parse*.blood` → `ast.blood` → `emit*.blood` is the translation. `lsp.blood` and `remap.blood` bring errors back, and `project.blood` handles files.
