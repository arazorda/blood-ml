# blood-ml — Architecture, Roadmap & Future Direction

> ML / Haskell / PureScript-style syntax for [Blood](https://github.com/anomalyco/blood). It is a standalone transpiler (**Option B**). Proofs would need changes to Blood itself (the `arazorda/blood` fork), but not a frontend inside the compiler (**Option A**).

Claims marked **[tested]** were checked by compiling and running small Blood programs on stock `blood 0.0.22` (`macos-arm64`). Claims marked **[read]** come from reading the fork at `b7f7e95`. Everything else is design intent. What trips people up in practice is in [LIMITS.md](LIMITS.md).

---

## 1. Why Blood as the Foundation

Blood is an MIT-licensed, self-hosting, pre-alpha systems language. It compiles to native code (LLVM, plus fast ARM64/x86-64 dev backends) and WebAssembly.

What we build on:
* **Memory safety without GC or lifetime annotations**: affine by default, `linear` types that must be consumed once, `@derive(Copy)`, explicit `.clone()`, and `view T` borrows whose origins are inferred.
* **Capability effects and typed errors**: `needs { Service }` and `fails { Error }`, wired with `provide { Layer } { ... }`, plus `?`, `??`, `try`/`catch`, `defer` and `errdefer`.
* **Callback effects already work.** A function that takes a callback needs no `needs` clause for it. `fails E` forwards the callback's failures. **[tested]**
* **Structured concurrency and deterministic testing**: `scope`, `fork`, `all`, `race`, `with_timeout`, simulated clocks, property tests with shrinking and replay.
* **Fast incremental checks**: definitions are stored by content hash; upstream reports about 0.2 s for a one-line change in 3.6M lines.
* **Some static verification already** (see §5):
  * A range refinement such as `type Percent = u64 where self <= 100` is proven at compile time or refused. **[tested]**
  * A `requires` that is provably false at a call is a compile error; an unknown one is checked at runtime. **[tested]**
* **Libraries**: `std/` and first-party `pkg/` (UI, SQL, HTTP, JSON, regex and more).

**Pre-alpha caveats**
* The ownership checker still accepts some unsafe programs (upstream `SECURITY.md`).
* Separately, Rule 15 is an *unbuilt feature*: a capturing closure can't be stored yet. It is not a soundness gap.
* Crypto and TLS are unaudited. Windows is experimental.
* Upstream takes Issues but **not outside PRs**, and keeps no backward compatibility before 1.0.

---

## 2. Strategy: stay a transpiler

**Decided 2026-12-23.** The fork used to be the next stage after v0.0.2. Building real programs changed that: most of what [LIMITS.md](LIMITS.md) lists is Blood's own rules, which a new frontend wouldn't lift. A fork would fix only what needs types (choosing `move` or borrow in a lambda, handing over a newtype by name, `where` helpers that see `let`s) and some error positions. In return we would track a compiler that arrives as snapshots of thousands of files. So Option B carries on.

Proofs don't need the frontend to move either. If we fork Blood for `proved` or for contracts callers can rely on, that work can live in Blood itself, and blood-ml can go on emitting text: `pub proved fn ..`. Option A below is kept as a record, not a plan.

### Option B: standalone transpiler (this repo)

`*.mbl` → lexer + layout → **ML syntax tree** → scope resolution + desugaring → `.blood` text + span map → stock `blood`

* Anyone with a stock `blood` release can use it.
* Emitted `.blood` is readable, so there is no lock-in.
* `.mbl` and hand-written `.blood` files can share a package. `blood check` ignored a stray `.mbl` file. **[tested]**

### Option A: integrated frontend (`arazorda/blood`), not planned

`*.mbl` → lexer + layout → **same ML syntax tree** → same desugaring → `blood.Surface` → `resolve` / `check` / `own` / `prove` / `emit`

The lexer, layout engine, parser and most of the desugaring move over. The emitter and command wrapper do not. The hard part of A is the compiler integration below, not the parser.

### Rules for Option B
1. **Write blood-ml in itself.** It is the largest program there is in it, so what is awkward to say shows here first.
2. **Own the syntax tree; do not mirror `blood.Surface`.** A copied `Surface` drifts, and it has no place for `where` helpers, imports or theorems. Only the last step (text now, `Surface` later) should be swappable.
3. **Desugaring may use names and scopes, but never types.** If a feature needs type information, it waits for the fork.
4. **Track byte spans from day one**, and emit a span map with every file.
5. **Read errors from the text of `blood check`.** It only says where each one starts, but it reuses what it has checked before: 0.03 to 0.5 s, against up to 2 s for `blood lsp`, which has exact ranges. The JSON output is the same text, wrapped. **[tested]**
6. **Keep the grouping, and show it where it surprises.** Brackets go wherever Blood would group otherwise, and always round bit operators, `??` and `!`: in Blood, `x ?? 1 + 2` means `x ?? (1 + 2)`. **[tested]**
7. **A name made up for the output is nobody else's.** A `where` helper gets a `_` more while any file of the package uses its name.

An app *inside* the fork can use the real parser: a probe that called `blood.parse` built and ran. A standalone package can't, because the package name `blood` is reserved. **[tested]** Use the first as a test oracle if it helps.

### Traps in Option A **[read]**
* **More than three parse entry points.** Besides the three in `compiler/resolve/names.blood`, `blood.parse` is called directly in `diag/span.blood`, `ingest/stage_v3/change_scan.blood`, `drive_core/workspace/native_link.blood`, `lint/std_naming.blood`, `rewrite/derive_copy.blood` and `find/find.blood`.
* **Derived code is Blood text.** `ingest/frozen_bind/unit_bind.blood` parses generated `@derive impl` stubs under the *source file's* path. Choosing the parser by `.mbl` extension would send Blood text to the ML parser.
* **One failure is silent.** On large stages, `change_scan.blood` treats a parse failure as "not a trait".
* **The store keeps source text.** Each item's text is saved and sometimes parsed again, so stored items need a syntax tag.
* **Lint fixes and hints are written in Blood syntax**, for example inserting `@derive(Copy)`.
* **File discovery** checks for `.blood` in about 20 places in `drive/` and `drive_core/`.

### Keeping the fork alive
* Upstream publishes snapshots: 0.0.19 arrived as one commit touching 6,889 files. Keep fork changes additive, with **one deep compiler change in flight at a time**.
* The compiler must build with the previously pinned release, so new features can't be used in `std/` or `compiler/` until the fork ships its own pinned build.
* Ask upstream for line directives in source, such as `// #line "cart.mbl" 42`. Crashes, tests and debuggers would then name `.mbl` lines without our help. Filed as [anomalyco/blood#292](https://github.com/anomalyco/blood/issues/292). Structured `--json` diagnostics come second, and aren't filed yet.

---

## 3. Syntax

**Priority: reads like calm English prose.** Words over symbols, `:` for "has type", `->` for "gives", and indentation instead of braces. The semantics stay Blood's: strict, linear/affine and effect-typed.

### Rules

| Topic | Rule | Why |
|---|---|---|
| Calls | `f(a, b)` with **no space** is a call, and it chains. `f a` is allowed for one simple argument. `f (a, b)` is an error with a suggested fix. | Blood has no currying, and method chains are everywhere. Same idea as F#. |
| Types | Written side by side: `Vec a`, `Option Line`, `Result a e` | No angle brackets |
| Function types | `(a, b) -> c`, including GADT constructors | One convention, matching how functions are defined |
| Blocks | `=` followed by an indented block. **No `do`.** After lines such as `needs` and `fails`, the last of them ends with the `=`, and the body starts in their column. | Blood is strict, so `do` carries no meaning. A lone `=` line was the least readable part of real programs, and with no `=` nothing shows where the code begins. |
| Lambdas | `\x -> ..`, in the brackets or after them: `v.col("root", box) \(mut v) -> ..`. A lambda after the call is its last argument. | Nested blocks end without `)))`. Haskell's `BlockArguments` |
| Type variables | A **single** lowercase letter is a type variable. Longer ones are declared: `forall key val`, or in the head of a type. | Otherwise the typo `u46` silently becomes a generic. `pub struct point` is legal Blood. **[tested]** |
| Constraints | `given Ord a` | Frees `where`, which would clash with GADT bodies |
| Linear values | `allows linear a` (Blood's `?Discard`) | Reads as English |
| `where` | Only two jobs: refinements (`u64 where self <= 100`) and local helpers | It had four |
| Contracts | `requires lo <= hi`, `ensures result <= hi` | `result` replaces the `r ->` binder |
| Variants | `.Open` — a space before the dot means a variant, no space means a member. No chains that start a line with a dot. | `f .None` and `f.None` stay distinct |
| Pipes | `x \|> f(a)` means `f(x, a)`. Binds tighter than `??`. One that starts a line takes everything above it in that value, however far in it sits. Only further in than an `if` whose `else` is on its line, it is refused: it looks as if it were for the last part alone. | Blood's library takes the subject **first**, unlike OCaml and F# |
| Logic | `and`, `or`, `not`. `not x == y` means `not (x == y)`. | Blood's `!x == y` means `(!x) == y` |
| Records | `:` for types, `=` for values: `Line { sku = "tea", price = 200 }` | One colon, one meaning |
| Loops | `loop go(i = 0, acc = 0) = ...`; a non-tail `go` is an error. `loop` with no name runs until a `break`. | See below |
| Unit | `f()` hands over nothing and `.Ok ()` the value `()`, whatever the name. `.Ok()` and `now ()` are refused. | Blood refuses `.Ok()` too. **[tested]** What a call means shouldn't depend on a capital letter |
| Layers | `layer Fixed(value : u64) provides Rates` | Keeps `:` for types |
| Keywords | Contextual wherever possible, except in expressions: `all`, `race`, `race_ok`, `scope`, `fork` and `with_timeout` are reserved | `data` is used as a name thousands of times in `std/` and `pkg/`. Blood can tell `all {` from a name `all`; indentation can't: `for x in all` followed by a block could mean either. |
| Names | `snake_case` | Matches every library call |
| Comments | `--` for notes, `---` for docs (Blood's `///`). `a--b` is refused. | One comment sign, which can't be two minus signs by accident |
| Catching | Arms name the error's type (`Er.Bad { why } -> ..`); `rethrow` passes the error on (Blood's `_ => ?`) | Blood refuses `.Bad` there. **[tested]** |
| Failures as values | `case try f(x) of`, with `.Ok(v)` and `.Err(why)`. `let assert .Ok(v) = ..` stops the program when the value is another. | One `case` for what went well and what didn't |
| Imports | `import a.b (x, y as z)` or `import a.b as q`. Locals hide imports. | Full paths appear in the generated Blood |
| Fixed arrays | `[u64; 3]`, as in Blood | `Array f32 n` waits for sized arrays (v5) |
| Borrows | `-> view str from s`, `from (a, b)`, `from nothing` | Reads as English, and is Blood's own word |
| Kept functions | `fn u64 -> str` is a function that can be stored. It needs no brackets as a result: in `def f() -> fn a -> b fails e` the `fails` is `f`'s. | Blood's word for it. A bare arrow is a callback, which can't be stored |
| Newtypes | `newtype Ref a = Item a given Eq a`: what they ask for comes last. `User(x)` wraps one value, and `User` alone is the function that does. | The same words as for records and functions |
| Privacy | No `pub` means private, for definitions and fields. `priv` only stands where things are otherwise as visible as what holds them: what a service or trait asks for, a variant, an `impl` | Blood treats unmarked ones as public, so the output always says which |

### Things to say up front in the README
* **Plain parameters are borrows.** `def id(x : a) -> a = x` is refused; it must be `def id(move x : a) -> a = x`. **[tested]** This is the biggest surprise for ML programmers, so its error message must be the best one.
* **No currying or partial application.**
* **No plain type aliases.** Blood refuses `type Row = u64` without a rule. **[tested]** Use `newtype`, which makes a distinct type.
* **A one-word test name can clash with a function of the same name.** **[tested]**

### Why named loops instead of automatic tail calls
Blood guarantees no tail calls. Silently rewriting recursion into a loop is unsafe:
* A `requires` that trapped on the recursive call stopped trapping after the rewrite. **[tested]**
* Carrying a borrowed `Vec` as loop state is refused. **[tested]**
* A near-miss stays recursive, and deep recursion crashes with a stack overflow. **[tested]**

A named loop maps directly onto Blood's `loop`/`continue`, and outer values can be used without passing them along.

---

## 4. How the Syntax Grows

Stages are in order, not dated. From v0.0.3 on, stages only **add** syntax; code from an earlier stage keeps working, unless v0.0.8 took it out: `quote` became a keyword, and what could be read in two ways is refused, with what to write instead.

| Stage | Adds | Runs on | Status |
|---|---|---|---|
| **v0.0.1** Everyday code | types, functions, effects, loops, tests | stock Blood | **Built** (`src/`, see `README.md`) |
| **v0.0.2** Abstractions | traits, services, layers, helpers, concurrency | stock Blood | **Built** |
| **v0.0.3** Errors and tools | nothing | stock Blood | **Built** |
| **v0.0.4** Editor support | nothing | stock Blood | **Built** |
| **v0.0.5** Formatter | nothing; goes last, once the syntax has settled | stock Blood | **Built** |
| **v0.0.6** Itself | lists with `for`, types for a call, raw and `"""` strings; `convert` | stock Blood | **Built** |
| **v0.0.7** Gaps | attributes, named arguments, free loops, `forall`, `do`, `extern service` | stock Blood | **Built** |
| **v0.0.8** Everything | `from`, `quote`, `fn` types, `..` in a layer, `priv` where a service hides something, `let assert`, a `newtype`'s `given` | stock Blood | **Built** |
| **v0.0.9** Sure footing | nothing: go to definition and hover for locals, types and imports, and a test that converts Blood's packages and runs their tests before and after (`tests/convert`). The separate step that was to settle names first isn't needed: the emitter already knows what is in scope at each name, and 15 probes of clashing names found nothing that changed its meaning silently | stock Blood | **Built** |
| **v0.0.10** Tooling, LSP & lifts | lambda tuple/record patterns, trait default `where` helpers, single-eval newtype `is`, leading `case` in `${..}`; `new`, `build`, `lint`, `clean`, `bench`, `profile`, `--version`, `--json`, ANSI color, streaming `test`; `fmt --stdin`/`--diff`; `convert --stdin`/`--package`; rich LSP (`blood show` hover, lint, symbols, references, local rename, completion, signature help, folding, quick fixes, incremental cache); parallel workspace translation; editor test runners, Helix & CI | stock Blood | **Built** |
| **v0.0.11** Diagnostics and compiler selection | record and trait errors, pattern hints, `BLOOD` for the CLI and LSP, tested cookbook | stock Blood | **Built** |
| **v1** Native frontend | nothing — same source, native errors | fork | Dropped; see §2 |
| **v2** Proofs | `proved` | fork of Blood, still through blood-ml | Design; opens the fork |
| **v3** Associated types | `type Item` in traits | fork | Design |
| **v4** Stored closures | `needs r` in function types | fork | Design; check upstream's Rule 15 plans first |
| **v5** Undecided | GADTs, sized arrays, `theorem` | fork | Sketch only |

### v0.0.1 — Everyday code (stock Blood)

```haskell
module shop.cart

import std.sys (Fs, IoError, MemFs, write_text)
import std.num (parse_u64)

pub type Percent = u64 where self <= 100

pub data Status
  = Open
  | Paid { at : u64 }
  deriving Copy, Eq

pub record Line
  pub sku   : str
  pub price : u64
  pub qty   : u64 = 1

pub def describe(status : Status) -> str =
  case status of
    .Open        -> "open"
    .Paid { at } -> "paid at ${at}"

pub def page_size() -> u64
  needs Fs =
  let text = Fs.read_text("page_size.txt") ?? ""
  text.trim() |> parse_u64 ?? 25

pub def discount(price : u64, off : Percent) -> u64
  ensures result <= price =
  price - price * off / 100

pub def write_line(path, line : str)
  needs Fs
  fails IoError =
  let fd = Fs.open(path, .Truncate)?
  defer Fs.close_quiet(move fd)
  Fs.write_all(fd, line)?

pub def expensive(lines : Vec Line) -> Vec Line =
  lines.filter \line -> line.price > 100

pub def sum_to(n : u64) -> u64 =
  loop go(i = 0, acc = 0) =
    if i > n then acc else go(i + 1, acc + i)

pub def each(xs : Vec a, f : a -> b fails e) -> Vec b
  fails e =
  let out : Vec b = []
  for x in xs
    out.push(f(x)?)
  out

pub def sort(mut xs : Vec a)
  given Ord a =
  xs.sort()

pub def pass_on(move x : a) -> a
  allows linear a =
  x

test "page size comes from the file" =
  provide MemFs
    write_text("page_size.txt", "50\n")?
    assert page_size() == 50
```

`fails e` must be emitted as `fails E`; Blood accepts only that spelling. **[tested]**

### v0.0.2 — Abstractions (stock Blood)

```haskell
pub trait Priced
  def total(item : Self) -> u64

impl Priced for Line
  def total(item : Line) -> u64 = item.price * item.qty

pub service Rates
  def rate(code : str) -> u64 fails RateError

pub layer Rates.Fixed(value : u64) provides Rates
  def rate(code : str) -> u64 = value

pub def in_currency(line : Line, code : str) -> u64
  needs Rates
  fails RateError =
  line.total() * Rates.rate(code)?

pub def invoice(lines : Vec Line, off : Percent) -> u64 =
  lines.fold(0) \(sum, line) -> sum + cost(line)
  where
    def cost(line : Line) -> u64 = discount(line.total(), off)

pub def load_both(a, b : str) -> (str, str)
  needs Fs, Tasks
  fails IoError, Malformed =
  all
    Fs.read_text(a)?
    Fs.read_text(b)?

pub newtype OrderId = u64
```

A `where` helper becomes a private function. It may use the outer function's **parameters**, because their types are written down. It can't use inner `let` values, since that would need type inference. It must state its own `needs` and `fails`. It shares the outer function's type variables and what they are `given`. Helpers can call each other, and one handed over by name (`xs.map(cost)`) becomes a lambda.

The rest of v0.0.2, as built:
* **Newtypes** are records with one field, `raw`, but are built and matched like functions: `OrderId(5)`, `case id of OrderId(n) -> ..`, `ids.map(OrderId)`. This works across the `.mbl` files of one package; elsewhere write `OrderId { raw = 5 }`. Passing one by name only suits a function that lends its input, as `Vec.map` does; for `Option.map`, write `\(move x) -> OrderId(move x)`. **[tested]**
* **Traits** can take types (`trait Into a`, `impl Into u64 for Line`) and have default functions. An `impl` for a generic type says what it needs with `given`. Blood has no supertraits, constants or `needs` in traits. **[tested]**
* **Services** can be `shareable` and name a `default` layer. **Layers** can hold state: `let count : u64 = ..` (the type is required), then `defer`. `bundle AtPar = Rates.Unit` groups layers that take no values.
* **A layer's state is a plain value or one call to a `def`.** Blood refuses anything else there, even `k + 1`, as `layer_step`. **[tested]**
* **Concurrency**: `all`, `race` and `race_ok` run each line of their block together. `scope`, `scope(max_concurrency = 2)`, `with_timeout(d)` and `fork` take a block, and `fork f(x)?` takes one expression. These words are keywords, though Blood code that uses them as names can still be reached: `xs.all(f)`, `import a.b (all as every)`.

### v0.0.3 — Errors and tools (stock Blood)

No new syntax:
* Our own wording for the refusals that were terse: private records, a test named like a function, `deriving Clone`, operators, and what Blood can't compile yet. A guess at a misspelt name is only shown when it is close.
* Crashes under `blood-ml run` name the `.mbl` line, as they do under `test`. The program's errors stream through blood-ml to do this, so it sees no terminal there. Line directives in Blood ([anomalyco/blood#292](https://github.com/anomalyco/blood/issues/292)) would make that unnecessary.
* Every member of a workspace is translated at once, from anywhere in it, and members can use each other's newtypes as functions.

### v0.0.4 — Editor support (stock Blood)

No new syntax:
* `blood-ml lsp`, a language server: errors as you type, definitions on hover, go to definition.
* Parsing goes on after a mistake. A half-typed line costs itself and the rest of its block; what comes before it, and every other function, is still checked. `blood-ml check` reports several mistakes at once for the same reason.
* Errors come from `blood check` in a copy of the project, which takes 0.1 to 0.5 s after an edit. `blood lsp` checks everything afresh each time (0.1 s for a tiny package, about 2 s for the examples), so it only answers questions about names. **[tested]**
* Extensions for Zed, VS Code and Neovim (`editors`), with a tree-sitter grammar. The grammar knows words, not layout, so it can't disagree with blood-ml about what is right.

### v0.0.5 — Formatter (stock Blood)

No new syntax. `blood-ml fmt`, and formatting on save in the editor:
* Two spaces a level, one space where a space means nothing, at most one blank line, and one round every definition of more than one line.
* `->` in neighbouring cases and `:` in neighbouring fields line up when their left sides differ by ten characters or less. There are no settings.
* Where lines break is the author's choice, as with gofmt. Comments stay with what they are about.
* Before a file is written, the result has to give exactly the same Blood as before, and keep every comment. If it doesn't, the file is left alone.

### v0.0.6 — Itself (stock Blood)

```haskell
let names = [p.name.clone() for p in params if not p.hidden]

let none = Option.None @u64
let some = Vec.with_capacity @(Option Line)(8)

let help = """
  usage: $name [FILES]
    --check  only look
  """
let digits = r"\d+"

let p = find_project(".")? ??
  complain("no package here")
  return 2

let got = try
  parse_line(read()?)
```

* `blood-ml convert` turns Blood into blood-ml. It reads Blood into the same tree, prints that, translates it back, and refuses to write anything that isn't the same Blood, token by token.
* blood-ml's own source was converted with it: 27 files, 5,600 lines. Blood identifies code by what it says, and afterwards took every cached test result as still good. The same held for the 62 files it could convert in eight of Blood's own packages, but for fields of hidden types, which lose their `pub`. **[tested]**
* `src/generated` is committed, so a fresh clone builds with plain `blood`.
* **Lists use `for`, not Haskell's `[e | x <- xs]`.** `for x in xs` is already how blood-ml goes through things, `|` already separates patterns, and it reads as a sentence.
* **Types for a call use `@`, as in Haskell.** They always follow the whole name, though Blood also allows `Option<u64>.None`.
* **`"""` works as in Haskell and Blood**: the line that closes it says how far in the text is.
* A `try` with a block and no `catch` keeps the failures of every step in it. `try f(g()?)` only keeps those of `f`.

### v0.0.7 — Gaps (stock Blood)

```haskell
@inline @overflow(wrap)
def mix(a, b : u64) -> u64 = (a ^ b) * 31

pub def keys(m : Map key val) -> Vec key
  forall key val =
  ...

let steps = loop
  n /= 2
  if n < 2 then break n

loop (i = 0, sum : u64 = 0)
  if i > n then break sum
  continue(i + 1, sum + i)

for x : u64 in xs
  if x > 9 then return x
else return 0

open_window("Today", width = 460)
flags |= 4
let zeros = [0u8; 16]
let magic = b"\x7fELF"
xs.sort_by \(a, b : Line) : Ordering -> a.qty.cmp(b.qty)

let n = max(3, do
  let a = 2
  a * a)

extern service Sleep
  @c_symbol("nanosleep")
  def sleep(ns : u64) -> i32
```

* **What to add came from counting.** `convert` ran over the 3,251 files of Blood's library, packages and apps. After v0.0.6 it could write 461 of them, and what stopped it most went in. After v0.0.7 it was 2,691. The rest had to wait for v0.0.8.
* **Attributes are Blood's**, except that a value inside uses `=`, as everywhere: `@json.Name("x", skip = true)`. `@derive` stays `deriving`.
* **`forall`, as in Haskell**, so that the typo `u46` is still an error.
* **`:` says what a lambda gives**, `\(x : u64) : str -> ..`, since `:` always means "has type".
* **`do` only stands where steps couldn't otherwise**: inside a call, or as a scope of its own. After `=` it would say nothing, so there it is refused.
* On the line of a `then`, an `else` belongs to the `if`, not to a `for`.

### v0.0.8 — Everything (stock Blood)

```haskell
def longer(a, b : str) -> view str from (a, b) =
  if a.len() < b.len() then b else a

def nobody() -> str from nothing = "nobody"

record Rule
  name  : str
  holds : fn u64 -> bool

def derive_counted(s : Schema) -> DerivePlan =
  let b = std.meta.builder(s)
  let one = std.meta.u64_lit(mut b, 1)
  let body = quote 0u64
  for _ in s.fields()
    body = quote $body + $one
  std.meta.emit(b, [ImplFn { name = "fields", overflow = .Default, body }])

shareable service Clock
  def now() -> u64
  priv def zone() -> str

layer Clock.Late provides Clock
  needs Clock
  def now() -> u64 = Clock.now() + 100
  def zone() -> str = Clock.zone()
  ..

layer Host = Files, Network

deriving Eq for Pair a b

resize(.{ width = 3, tall = true })
sql"SELECT name FROM people WHERE id = $id"

test "adding goes either way" (a, b : u32) =
  assert a.to_u64() + b.to_u64() == b.to_u64() + a.to_u64()
```

* **The aim was that everything Blood can say can be said here.** `convert` now takes 5,570 of the 5,577 files that make up Blood itself: 3,249 of the 3,251 of its library, packages and apps, and 2,321 of the 2,326 of its compiler, tools and examples. The other seven have a whole `match` inside a string (4), a function called `quote` (2) or no `namespace` (1).
* **Converted code is still good Blood.** All 2,137 converted files of Blood's packages were checked together, and its compiler accepts them. Of the 11,772 tests that ran, all but 14 end as they did before; those 14 read Blood files that had moved. **[tested]**
* **`quote` is a word of its own, as `$` is only a sign there and in strings.** `$x` puts in what `x` holds, `$(f(x))` what a call gives, and `..$xs` each of a list. It replaces what templates do in Haskell.
* **A lambda goes where a `fn` is wanted**: in a record's field, a list, or a `let` with a type.
* **A layer's `let` can stand between its functions**, in the order they happen.
* **Several `module`s can share a file**, each with imports of its own. `convert` needed it; new code reads better with one.
* **`deriving` stands last**, also in a function's header (for `@derive` marks such as Blood's exports) and in a service.
* `...mode : u32` is a C function's open end, in an `extern service` only.
* **Two outside reviews came last**, and took out what could be read in two ways: `a--b`, `.Ok()`, a `|>` hung under an `if`, `given Eq (key u64)`. They also added `let assert`, `given` for a `newtype`, and `fn` types without brackets as a result.

### v0.0.10 — Tooling, LSP & stock-Blood lifts (stock Blood)

* **CLI & diagnostics**: `blood-ml new` (app, `--lib`, `--workspace`), `build`, `lint` (`--dead`, `--entry`, `--json`, local-only source mapping, unused imports, implicit test-batch filename warnings, refusing `--fix`), `clean`, `bench`, `profile`, `--version`/`-V`, `--json` on `check`/`lint`, terminal colors (`--color=auto|always|never`, `NO_COLOR`), secondary declaration excerpts, streaming `test` output on both streams (plus `blood failure:` and `dbg()` remapping), and unambiguous private-record pattern pointing. Blood 0.0.20+ provides byte ranges for expression lints, symbol names for whole-definition findings, and file/line locations for dead-code findings.
* **Formatter & converter**: `fmt --stdin`, `--diff`, and `--check --diff`; `convert --stdin` for full files, declarations and expressions; `convert --package [DIR]` with automatic `batches` updates under `--replace`; per-namespace imports, conservative shortening of repeated `std` calls, and multiple independent top-level refusals per file.
* **LSP & editor support**: `blood show` as the primary external hover source (with blood-ml-formatted signatures and `member_docs`, keeping `blood lsp` only for unresolved fallbacks); project-only lint diagnostics, unused imports and related declaration locations; outlines, workspace symbols, references, highlights, folding, signature help, scoped completion, conservative local rename, quick fixes, incremental workspace translation cache, and workspace/member dependency lock mirroring. Individual test runs in Zed, VS Code and Neovim; generated-Blood and conversion commands in VS Code and Neovim; Helix setup; tree-sitter corpus tests; and GitHub Actions CI/release workflows (macOS ARM64, Linux ARM64/x86-64, VSIX).
* **Language & emitter lifts**: trait default `where` helpers (using a fresh `?Discard + Trait` type parameter); receiver-typed read-only method tracking for `where` helpers; borrowed/moved tuple and named-record patterns in lambdas (`\((a, b)) -> ..`, `\(Line { sku, price }) -> ..`); same-wrapper nonbinding newtype alternatives and single-evaluation payload extraction from calls in `is`; leading `case` inside `${..}` interpolation; qualified field/variant/member definitions and explicit record field links; parallel multi-package workspace parsing and emitting (`std.tasks.par_map_dynamic`, `Set`-backed `Names`, deterministic pre-lifted `where`-helper naming, and unsynced atomic generated-file writes); and seeded lexer/parser/formatter property tests. Fetched-dependency newtype discovery remains deferred.

### v0.0.11 — Diagnostics and compiler selection

* **Built** on stock Blood. Record errors identify missing, extra and duplicate fields. Linear records explain where they can be built or taken apart. Method lookup, set iteration and trait bounds have separate advice. The parser suggests existing spellings for negated pattern tests and range guards.
* The CLI and language server use the executable selected by `BLOOD`. The [cookbook](docs/cookbook.md) has [tested examples](examples/forms/src/cookbook.mbl).
* Native [range patterns](https://github.com/anomalyco/blood/issues/4194) and [borrowed set iteration](https://github.com/anomalyco/blood/issues/4196) are requested upstream. Use guards and `.items_view()` in the meantime.

### v1 — Native frontend (fork)

Dropped; see §2.

No new syntax. The same `.mbl` files compile directly, next to `.blood` files, with native error underlines, editor support and an ML printer for `blood show`.

### v2 — Proofs (fork)

```haskell
pub type Digit = u64 where self < 10

pub def last_digit(n : u64) -> u64
  ensures result < 10 =
  n % 10

-- Refused today; accepted once callers can rely on `ensures`
pub def check_digit(n : u64) -> Digit =
  last_digit(n)

-- `proved`: a contract the checker can't prove is an error, not a runtime check
pub proved def midpoint(lo, hi : u64) -> u64
  requires lo <= hi
  ensures  lo <= result and result <= hi =
  lo + (hi - lo) / 2
```

Lean extraction happens at this stage too. It is a command, not syntax.

### v3 — Associated types (fork)

```haskell
pub trait Iter
  type Item
  def next(mut it : Self) -> Option (view Item)

pub def count(mut it : a) -> u64
  given Iter a =
  ...
```

### v4 — Stored closures and effect rows (fork)

```haskell
pub record Button
  pub label    : str
  pub on_click : () -> ()

pub def compose(move f : a -> b needs r fails e, move g : b -> c needs r fails e)
  -> (a -> c needs r fails e) =
  \x -> g(f(x)?)?
```

### v5 — Undecided (fork)

```haskell
pub data Expr a where
  Number : i64 -> Expr i64
  Same   : (Expr i64, Expr i64) -> Expr bool
  If     : (Expr bool, Expr a, Expr a) -> Expr a

pub def dot(xs, ys : Array f32 n) -> f32 = ...

theorem clamp_stays_inside(x, lo, hi : u64)
  requires lo <= hi
  ensures  lo <= clamp(x, lo, hi) and clamp(x, lo, hi) <= hi
  by ...
```

---

## 5. Types & Verification Roadmap (fork)

### Where Blood stands today

| Feature | Today |
|---|---|
| Range refinements | Proven statically, including through guards and simple arithmetic (`if n < 50 { want(n + 10) }`). **[tested]** |
| Relational facts | Not used for refinements: `n < m && m <= 100` does not prove `n <= 100`. **[tested]** |
| `requires` | Refused if provably false, otherwise checked at runtime. **[tested]** |
| `ensures` | Checked at runtime; callers can't rely on it. **[tested]** |
| Effect polymorphism | Works for callbacks passed directly to a call. **[tested]** |
| Stored capturing closures | Refused (Rule 15, unbuilt). **[tested]** |
| Associated types, GATs, const generics, GADTs, guaranteed tail calls | Missing |

### Order of work
1. **Let callers rely on `ensures`, and add relational facts.** Best return for the effort. The first half is asked for upstream in [anomalyco/blood#583](https://github.com/anomalyco/blood/issues/583), so wait for an answer before building it in the fork.
2. **`proved` mode.** The checker already answers Proven, Violated or Unknown for call preconditions. Make Unknown an error where asked.
3. **Lean 4 extraction for a pure subset.** First target: the 97-line trusted core of `compiler/prove/witness.blood`, which has no allocation or recursion. Not TLS or crypto.
4. **Associated types**, for iterators that lend `view T` without cloning.
5. **Stored closures and effect rows, together.** Rows only matter once closures can be stored. Upstream has a design for Rule 15, so ask before building.
6. **Then decide** on GADTs, sized arrays and in-language proofs.

### Traps
* **`witness.blood` is not a small Lean kernel.** It replays difference-bound chains, and is off by default. Proof terms would need a new trusted kernel.
* **Lean proofs depend on the ownership checker.** Aeneas-style translation assumes borrow checking is sound, and Blood's isn't fully sound yet.
* **Refinements and `compiler/prove` run at different stages.** The prover works on lowered code, so its facts don't reach type errors for free.
* **Upstream bans SMT in the prover.** Prefer written annotations over Liquid-style inference.
* **`Vec a (m + n)` is a dependent type, not const generics**, and `push` breaks it. Write `ensures result.len() == xs.len() + ys.len()`. Keep size indices for fixed-size arrays and matrices.
* **GADTs with hidden types** (`Fst : Expr (a, b) -> Expr a`) conflict with compiling each type separately, and Blood has no runtime trait objects yet.
* **`musttail` is low value.** Named loops cover most of the need.

### Non-goals
Laziness, higher-kinded `Monad` stacks and overloaded arithmetic. `needs`/`fails` already cover the main use for monads. Full dependent types stay out unless everything above proves out.

---

## 6. v0.0.1 Scope

**In**
* `module`; `import` with explicit names
* `type ... where`, `record`, `data`, `deriving`, `linear`
* `const`, and `while` for loops that change state in place
* `def` with `given`, `allows`, `needs`, `fails`, `requires`, `ensures`
* `case`, `if`, `let`, `for`, named `loop`, inline lambdas
* `|>`, `?`, `??`, `mut`, `move`, `defer`, `try`/`catch`, `provide`, `test`
* String interpolation and doc comments
* `blood-ml check`, `test` and `run`, writing to a generated folder
* Remapped errors, with custom wording for the five most common, starting with `moved_read_param`

**v0.0.2**: traits, impls, services, layers, `where` helpers, `newtype` and concurrency are built. What comes next is in §4.

**Not in the transpiler**: `open` (needs export lists), `newtype` method forwarding (needs types), and everything from v1 onward in §4.

**Build order**: span map and error remapping first, then lexer and layout, parser, emitter, commands.

**Done when** — all met on stock 0.0.19
* Every emitted example passes stock `blood check`: `examples/check.sh`.
* A suite of deliberate mistakes points at the right `.mbl` line: `src/remap_tests.mbl`, `src/translate_tests.mbl`.
* One real program of about 300 lines is written in it: `examples/ledger`.

**How errors come back**: `src/report.mbl` reads them out of what `blood check` printed, and the span map gives the piece of source that starts there. **[tested]**

---

## 7. Repos & Workflow

* **`arazorda/blood-ml`** (this repo): transpiler, commands, grammar and examples, targeting stock `blood`. Written in blood-ml.
* **`~/Development/blood`** (`origin`: `arazorda/blood`, `upstream`: `anomalyco/blood`): the compiler fork for Option A, type-system work and prover/Lean experiments.
  * Import each upstream release as a snapshot and keep fork changes modular.
  * Report bugs and ideas as **Issues** on `anomalyco/blood`; land compiler work on `arazorda/blood`.
