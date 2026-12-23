# From Blood to blood-ml

Here is one function from [shop](../examples/shop/src/cart.mbl), first as Blood reads it, then as you write it.

```blood
namespace shop.cart

pub fn page_size() -> u64 needs { std.sys.Fs } {
    let text = std.sys.Fs.read_text("page_size.txt") ?? ""
    std.num.parse_u64(text.trim()) ?? 25
}
```

```haskell
module shop.cart

import std.sys (Fs)
import std.num (parse_u64)

pub def page_size() -> u64
  needs Fs =
  let text = Fs.read_text("page_size.txt") ?? ""
  text.trim() |> parse_u64 ?? 25
```

The last line of the header ends in `=`. The body starts in the column of `needs`. A pipe gives the next call its **first** argument. Both versions read the file once and give 25 if either step fails.

## Names and types

The tables use fragments. A new line in the right column starts a step, a field or a clause. [forms](../examples/forms/src) puts them together in working programs.

| Blood | blood-ml |
|---|---|
| `namespace shop.cart` | `module shop.cart` |
| `std.num.parse_u64(s)` | `import std.num (parse_u64 as number)`<br>`number(s)` |
| `std.sys.Fs` | `import std.sys as sys`<br>`sys.Fs` |
| `// note`, `/// docs` | `-- note`, `--- docs` |
| `priv const N: u64 = 3` | `const N : u64 = 3` |
| `pub type Percent = u64 where self <= 100` | `pub type Percent = u64 where self <= 100` |
| `pub struct Line { pub qty: u64 = 1 }` | `pub record Line`<br> `pub qty : u64 = 1` |
| `priv linear struct Token { priv id: u64 }` | `linear record Token`<br> `id : u64` |
| `pub enum Seat { Free, priv Held { by: str } }` | `pub data Seat = Free \| priv Held { by : str }` |
| `@derive(Copy, Eq)` before the type | `deriving Copy, Eq` at the end of its body |
| `@derive impl<a, b> Eq for Pair<a, b>;` | `deriving Eq for Pair a b` |
| `pub struct OrderId { pub raw: u64 }` | `pub newtype OrderId = u64` |
| `OrderId { raw: n }` in a value or a pattern | `OrderId(n)` |
| `Map<str, Vec<Line>>` | `Map str (Vec Line)` |
| `(str, u64)`, `[u8]`, `[u8; 4]` | Same |
| `(u64) -> bool`, `fn(u64) -> bool` | `u64 -> bool`, `fn u64 -> bool` |
| `(a, mut b) -> c fails E` | `(a, mut b) -> c fails e` |
| `view str from { s }`, `from { a, b }`, `from {}` | `view str from s`, `from (a, b)`, `from nothing` |

Write `pub` on every definition and field another module needs. Variants, trait and service members follow their owner unless marked `priv`. A `type` needs a rule. A `newtype` makes a distinct type. The short form `OrderId(n)` works where blood-ml can see the `newtype` in the package or workspace.

## Functions and values

| Blood | blood-ml |
|---|---|
| `priv fn add(a: u64, b: u64) -> u64 { a + b }` | `def add(a, b : u64) -> u64 = a + b` |
| `fn sort<a: Ord>(mut xs: Vec<a>)` | `pub def sort(mut xs : Vec a)`<br> `given Ord a` |
| `fn keys<key, val>(m: Map<key, val>)` | `pub def keys(m : Map key val)`<br> `forall key val` |
| `<a: ?Discard>` | `allows linear a` |
| `requires n > 0 ensures { r => r <= n }` | `requires n > 0`<br> `ensures result <= n` |
| `@inline @overflow(wrap)` | Same. Write `=` for a named attribute argument. |
| `Line { price: 5, ..line }` | `Line { price = 5, ..line }` |
| `resize(.{ width: 3 })` | `resize(.{ width = 3 })` or `resize(width = 3)` |
| `f(x)`, `f(x, y)` | `f(x)` or `f x`, then `f(x, y)` for two |
| `less(total, off)` | `total \|> less(off)` |
| `Option<u64>.None`, `Vec.new<Line>()` | `Option.None @u64`, `Vec.new @Line()` |
| `xs.filter({ x => x.price > 100 })` | `xs.filter \x -> x.price > 100` |
| `xs.fold(0, { n, x => n + x.qty })` | `xs.fold(0) \(n, x) -> n + x.qty` |
| `f({ let n: u64 = 2; n * n })` | `f(do`<br> `let n : u64 = 2`<br> `n * n)` |
| `[x.name.clone() for x in xs if !x.hidden]` | `[x.name.clone() for x in xs if not x.hidden]` |
| `[0; 4]`, `xs[i]`, `xs[a..b]`, `x.0` | Same |
| `!(x == y) && (a \|\| b)` | `not x == y and (a or b)` |
| `"$x ${f(y)}"`, `r"\d+"`, `r#"a"b"#`, `b"ab"`, `c"ab"` | Same, as are `"""` blocks and strings such as `sql"SELECT $id"` |
| `quote { $x + $(one()) }` | `quote $x + $(one())`. A splice of several items is `..$xs`. |

One lowercase letter declares a type variable by itself. Declare longer names in the type's head or with `forall`. A helper under `where` becomes a private function. It can use the outer parameters. Pass it any `let` values it needs.

Keep the brackets against the name. `f()` takes no arguments and `f(())` takes one. A lambda after a call is its last argument. A `?` on that line belongs to the lambda. Write `f(xs, \x -> g(x))?` to pass on a failure of `f`.

## Decisions and loops

| Blood | blood-ml |
|---|---|
| `if ok { a } else { b }` | `if ok then a else b` |
| `match x { .Some(n) if n > 0 => n, _ => 0 }` | `case x of`<br> `.Some(n) if n > 0 -> n`<br> `_ -> 0` |
| `.Leaf \| .Node(0, _) => 0` | `.Leaf \| .Node(0, _) -> 0` |
| `let .Some(x) = o else { return 0 }` | `let .Some(x) = o else return 0` |
| `if x is .Some(n) { return n }` | `if x is .Some(n) then return n` |
| `let (a, b) = pair`, `let Line { qty, .. } = line` | Same |
| `while n > 1 { n /= 2 }` | `while n > 1`<br> `n /= 2` |
| `for x: u64 in xs { use_it(x) }` | `for x : u64 in xs`<br> `use_it(x)` |
| `loop { break n }` | `loop`<br> `break n` |
| `loop (i = 0) { if i == n { break i }; continue(i + 1) }` | `loop go(i = 0) =`<br> `if i == n then i else go(i + 1)` |

A named loop's call has to end its step. Any other last value ends the loop. You can also keep `loop (i = 0)`, `break` and `continue(i + 1)`. A `for` can take an `else` for the case where nothing left it early.

## Traits, effects and tests

| Blood | blood-ml |
|---|---|
| `pub trait Priced { fn cost(x: Self) -> u64 }` | `pub trait Priced`<br> `def cost(x : Self) -> u64` |
| `impl Priced for Line { fn cost(x: Line) -> u64 { x.price } }` | `impl Priced for Line`<br> `def cost(x : Line) -> u64 = x.price` |
| `pub shareable service Clock { fn now() -> u64 }` | `pub shareable service Clock`<br> `def now() -> u64` |
| `pub layer Clock.Fixed(n: u64): Clock { fn now() -> u64 { n } }` | `pub layer Clock.Fixed(n : u64) provides Clock`<br> `def now() -> u64 = n` |
| `priv bundle Demo = { Rates.Unit }` | `bundle Demo = Rates.Unit` |
| `extern service C { fn open(path: str, ...mode: u32) -> i32 = "open"; }` | `pub extern service C`<br> `def open(path : str, ...mode : u32) -> i32 = "open"` |
| `needs { Fs, Tasks } fails { IoError, Malformed }` | `needs Fs, Tasks`<br> `fails IoError, Malformed` |
| `provide { Clock.Fixed(1) } { Clock.now() }` | `provide Clock.Fixed(1)`<br> `Clock.now()` |
| `fail Bad {}`, `read()?`, `read() ?? 0` | Same |
| `try { read()? } catch { Bad { .. } => 0, _ => ? }` | `try read()?`<br>`catch`<br> `Bad { .. } -> 0`<br> `_ -> rethrow` |
| `let assert .Ok(n) = try read()` | Same. Use `case try read() of` to handle both results. |
| `defer close(move fd)`, `errdefer cleanup()` | Same |
| `all { f()?, g()? }` | `all`<br> `f()?`<br> `g()?` |
| `scope { let t = fork { f()? }; t.join()? }` | `scope`<br> `let t = fork f()?`<br> `t.join()?` |
| `with_timeout(d) { read()? }` | `with_timeout(d)`<br> `read()?` |
| `test "double" { assert twice(3) == 6 }` | `test "double" =`<br> `assert twice(3) == 6` |
| `test "same sum" (a: u32, b: u32) { … }` | `test "same sum" (a, b : u32) =` |

`race` and `race_ok` take one branch per line, like `all`. A service can name a `default` layer. A layer can hold state (`let count : u64 = 0`) and end with `..` to pass the remaining public calls to the layer outside it.

## Five things Blood still checks

1. A plain parameter is lent. To return an arbitrary `a`, write `def id(move x : a) -> a = x`. To change the caller's value, use `mut` on both sides of the call.
2. `Vec.map` lends its item. `Option.map` gives it away. Write `xs.map \x -> x + 1` and `o.map \(move x) -> x + 1`.
3. A callback can use names around it. A function kept in a field or a list needs a `fn` type and can capture nothing.
4. `try f(g()?)` keeps only the failure of `f`. Put `f(g()?)?` in a `try` block to keep failures from both steps. To keep them as a value they must have one error type.
5. Join every task before a `?` can leave its scope. Write `let p = x.join()` and `let q = y.join()` first, then `p? + q?`.

## Move a package a file at a time

Start with a clean checkout and passing tests. From the package folder, try one file.

```sh
blood test
blood-ml convert src/cart.blood
git status --short
```

Read `src/cart.mbl` beside the original. The two define the same names. Move the original out of the package before running `blood-ml test`. To try again, remove the new file and restore the original.

Once you are happy with the result, `blood-ml convert --replace src/rates.blood` removes that original after writing its replacement. A refusal leaves that file alone. Other files in the same command can still be converted.

```sh
blood-ml check
blood-ml test
blood-ml fmt --check
```

Look in `src/generated/` for the Blood. If the package uses its own folder as the source, look in `generated/`. Adjust `batches` in `package.blood` and any tests that read source by path. Commit the generated files too if others should be able to build with plain `blood`. [Limits](../LIMITS.md#blood-ml-convert) lists what can stop a conversion.
