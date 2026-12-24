# Limits and caveats

Everything that has tripped us up, and what to do instead. Add to this list whenever something new does (see [AGENTS.md](AGENTS.md)).

Every entry was seen with stock `blood 0.0.22` on macOS. When Blood moves on, try them again and delete what no longer holds.

## Blood's limits

These hold in hand-written `.blood` files too.

### Values and types

| What happens | Do this |
|---|---|
| Plain parameters are borrows, so `def id(x : a) -> a = x` is refused. | `move x : a` to take it over, `mut x : a` to change it, or return `x.clone()`. |
| `Option.map` gives its input away, but `Vec.map` only lends it. A lambda has to match. | `o.map(\(move x) -> x + 1)`, but `xs.map(\x -> x + 1)`. |
| `type Row = u64` is refused: a `type` needs a rule. | `newtype Row = u64`. |
| A `type` over `str` or `Vec` can't use their methods: `title.len()` fails with "no method `.len`". Slicing, indexing and `for` are refused too. One over a number can use its methods. Asked for in [anomalyco/blood#512](https://github.com/anomalyco/blood/issues/512). | Pass it to a function that takes a `str` or `Vec`. |
| Rules aren't worked out across names: `n < m and m <= 100` doesn't prove `n <= 100`. | Check `n <= 100` itself. |
| A broken `requires` is only refused early when the argument is written out, as in `big(3)`. `let n = 3`, then `big(n)`, and `if n < 10 then big(n)` pass the check and stop the program when they run, though a `type` with the same rule is refused in that `if`. | Put the rule in a `type`: `type Big = u64 where self >= 10`. |
| `ensures` is checked while running, and callers can't rely on it. Asked for in [anomalyco/blood#583](https://github.com/anomalyco/blood/issues/583). | Give the result a refined type. |
| `deriving Clone` is refused, because everything that isn't linear can already be cloned. | Leave it out. |
| Another module can't write `Tasks {}` when any field is private, even if every field has a default. | Offer a `Tasks.new()`. |
| Only the defining module can build or take apart a `linear record`, even when every field is `pub`. [Blood #2748](https://github.com/anomalyco/blood/issues/2748#issuecomment-8039182532) covers the diagnostic. | Define a public constructor and a function that consumes the record in that module. |
| `for x in names` on a `Set str` fails with `trait_impl`. Requested in [Blood #4196](https://github.com/anomalyco/blood/issues/4196). | Borrow the elements with `for x in names.items_view()`. |
| Blood has no range patterns in `case` or `is`. Requested in [Blood #4194](https://github.com/anomalyco/blood/issues/4194). | Use a guard such as `x if x >= '0' and x <= '9' -> ..`. Use `<` for an exclusive upper bound. |
| A constant pattern must name a single integer, boolean or character literal. `const COUNT : u64 = 2u64 * 128u64` and newtype constants fail with `unsupported_pattern`. [Blood #2798](https://github.com/anomalyco/blood/issues/2798) covers computed integers. | Use `x if x == COUNT -> ..`. |
| `Bytes.to_str` copies. There is no public borrowed UTF-8 string view yet. Tracked in [Blood #464](https://github.com/anomalyco/blood/issues/464). | Read bytes with `buf.view_of()`, or transfer the buffer with `Bytes.into_str(move buf)?`. |
| Some numbers need a type: `let n = 0` is fine if later lines settle it, but not on its own. | `let n : u64 = 0`. |
| `Overflow` isn't in scope everywhere, though `Malformed` is. | Write `std.Overflow`. |
| Blood gives up on about 190 things in each other: "nesting exceeds maximum resolve depth". A sum of 191 numbers is that deep, and so are 189 `else if`s. blood-ml itself stops at 1,000. | Use a `case`, a list with a `fold`, or a few `let`s. |
| A module's name can't hold a hyphen, though a package's can. | `module my_app` in the package `my-app`. |
| Names from `is` end with their line: `let ok = o is .Some(n)`, then `n`, is refused. Those in the `if` of a `case` branch don't reach its body either. | Use `case`, or use `n` in the same condition. |
| Passing `view Vec a` or `view std.bytes.Bytes` to a generic expecting `[a]` is refused (`expected [T0], found view std.Vec<..>`). | Pass `.view_of()`, or call a method directly. |
| Calling a function that returns a `view str` directly on `x ?? ""`, `if`, `case` or another such call is refused ("a view into this value outlives the copy of it made here"). | Name it with `let` first, or take the part inside each branch. |
| Passing a `view str` slice (inline or in a `let`) to a function taking `str` that has any `s.clone()` return path is refused with `view_escapes`, even with `-> str from nothing`. Tracked in [anomalyco/blood#1610](https://github.com/anomalyco/blood/issues/1610) ([anomalyco/blood#363](https://github.com/anomalyco/blood/issues/363)'s fix was reverted before 0.0.21). | Take `view str` on the callee, avoid `s.clone()`, or pass `(text, start, end)`. |
| An unannotated `let` with an `if` mixing `[item]` and `Vec a` fails in both branch orders (`expected [T; 1], found Vec<T>` and vice versa). Reported as [anomalyco/blood#2928](https://github.com/anomalyco/blood/issues/2928). | Annotate the binding: `let base : Vec a = if .. then [item] else xs.clone()`. |
| In a `case` over an owned or linear value (`case move r of`), a literal subpattern or guard in a sibling arm (such as `.Err { e = .Bad { code = 1u32 } }`) forces the whole scrutinee into borrow mode, rejecting moving out of another arm with `view_escapes`. Tracked as [anomalyco/blood#1428](https://github.com/anomalyco/blood/issues/1428). | Bind the field as a variable (`.Err { e = .Bad { code } }`) and check `code == 1u32` inside the arm body. |

### Functions

| What happens | Do this |
|---|---|
| There is no currying: `add(1)` is an error. | `\x -> add(1, x)`. |
| A lambda can only be kept, in a name or a record, where its type is a `fn`, and then it can't use the names around it. | Pass it straight to a call, or hand it what it needs as an input. |
| A function kept in a record or a list can't be called there: `rule.holds(3)` looks for a method, and `(rule.holds)(3)` and `rules[0](3)` are refused too. | `let holds = rule.holds`, then `holds(3)`. |
| After an argument with a name, only one function can follow, and nothing else. | Put the others before the named ones. |
| A callback's type can't say `needs`. | Pass a lambda; it may use the services around it when the function it goes to is `@inline`, as `ui.app.run` is. |
| There is one variable for errors, so `fails e` and `fails d` can't meet in one signature, and `e` can't also be a type there. | Use one letter for errors only. |
| Across files, a private method may look like a missing method or a missing trait implementation. Even `i.read()` with a private `Item.read` can give just `type_mismatch`. See [Blood #1890](https://github.com/anomalyco/blood/issues/1890). | Check the spelling and make sure both the method and its type are `pub`. |
| A lambda can't take a pair apart with `\(a, b) -> ..`: that has two inputs. | Write `\((a, b)) -> ..` for a borrowed pair, `\(Line { sku, price }) -> ..` for a named record, or `move` explicitly: `\(move (a, b)) -> ..` (or `\v -> v.0`). |
| `[x for x in move xs]` is refused: a list made with `for` only lends its items. | `x.clone()`, or a `for` that pushes. |
| A `catch` arm can't start with a dot. | `LineError.TooShort -> ..`, not `.TooShort -> ..`. |
| A one-word test title clashes with a function of the same name. | Use two words or more. |

### Traits, services and layers

| What happens | Do this |
|---|---|
| Traits can't require other traits, hold constants, or say `needs`. | Ask for both traits where they are used; use a `service` for effects. |
| A trait's function can't have type variables of its own. | Put the variable on the trait: `trait Into a`. |
| A function in a trait or service can't pass on a callback's errors with `fails e`. | Name the errors, or write a plain `def`. |
| A function in an `impl` can't ask more of the `impl`'s type variables. | Move the `given` up, under the `impl` line. |
| A layer's state can only be a plain value or one call to a `def`. Even `k + 1` is refused, and so is a service call. | Put the work in a `def` and call that. |
| A layer's values can't have defaults, and its state needs written types. | Make a second layer; write `let count : u64 = ..`. |
| A `bundle` can't hold layers that take values. | Name those in `provide`. |
| The `..` of a layer doesn't pass on the service's `priv` functions: "layer is missing required op". | Write those out: `def zone() -> str = Clock.zone()`. |

### Concurrency

| What happens | Do this |
|---|---|
| Every `fork` has to be joined on every path, and a `?` is a way out. | Join them all first: `let p = x.join()`, `let q = y.join()`, then `p? + q?`. |
| A `try` that keeps a failure can only keep one type of them: `parse_u64(s)?` has two. | Add a `catch`, or give them one `data` type. |
| A `fork` can fail with only one type of error. `fork parse_u64(s)?` has two. | Catch inside it, or wrap both in one `data` type. |

### FFI

| What happens | Do this |
|---|---|
| An `@indirect` op in an `extern service` refuses `std.ffi.CFn<fn(...) -> ...>` (and `std.ffi.Ptr<T>`) during lowering with `[lower] unsupported effects`. Reported as [anomalyco/blood#567](https://github.com/anomalyco/blood/issues/567). | Pass the function pointer as a raw `u64` (e.g. `fp.raw()`). |
| When `[lower] unsupported effects` fires after an `if ... { return ... }`, the error points at an unrelated earlier expression instead of the failing call. Reported as [anomalyco/blood#568](https://github.com/anomalyco/blood/issues/568). | Check the `extern service` calls later in the function. |

### Packages and `tui`

| What happens | Do this |
|---|---|
| In two full runs of `tests/convert/run.py` on macOS, Blood 0.0.22's `terminal.r11 completed rollback` test failed in the original workspace before conversion. | From each of `tests/convert/.work/blood/{before,after}`, run `BLOOD_NO_VERDICT_CACHE=1 blood test -k 'r11 completed rollback'`. It passed on its own in both copies. |
| `entry: "my_app.main"` in `package.blood` looks for `main` in `module my_app`; writing `module my_app.main` defines `my_app.main.main` and refuses `provide std.sys.Host` as a non-root. Related: [anomalyco/blood#2412](https://github.com/anomalyco/blood/issues/2412). | Use `module my_app` with `pub def main()`, or set `entry: "my_app.main.main"`. |
| Without explicit `batches` in `package.blood`, files named `*_spec.blood`, `*_test.blood`, `*_tests.blood`, `tests.blood`, or under a `tests/` directory go in Blood's implicit test batch, which `blood check` and `blood test` include but `blood build` skips. | Rename non-test modules (such as `dict_spec.mbl`) or declare explicit `batches` in `package.blood`. `blood-ml check`, `lint` and `lsp` warn when such a `.mbl` file defines `pub` items and has no `test` blocks. |
| Under `blood build --pgo generate=<DIR>`, calling `std.sys.Process.exit` or `std.os.exit` exits via `_exit` without running LLVM's `atexit` profile flush, so no `.profraw` file is written. Reported as [anomalyco/blood#3822](https://github.com/anomalyco/blood/issues/3822). | Return `u8` normally from `main`, or run the instrumented binary with `LLVM_PROFILE_FILE="<dir>/run-%c-%p.profraw"` (LLVM continuous sync). |
| In `workspace.blood`, listing two `Grant`s for the same transitive package along different `via` paths (as two `blood pkg add` runs print) fails `blood pkg lock` with `'grants' names '<pkg>' twice`. Reported as [anomalyco/blood#2926](https://github.com/anomalyco/blood/issues/2926). | Keep a single `Grant` for that package; it covers every transitive path. |
| Calling `tui.run` fails `blood check` with `cannot provide std.os.Libc: package does not declare capability .Ffi`, even when `Dep { name: "tui", allow_ffi: true }` is set. Reported as [anomalyco/blood#2927](https://github.com/anomalyco/blood/issues/2927). | Add `ffi: Ffi {}` to the app's `package.blood`. |
| `tui.run` hardcodes fds `0` and `1` while `tui.run_with_host` is `priv` and `std.os.Libc` has no `dup2`, so piped-stdin TUI apps can't pass a `/dev/tty` host. Reported as [anomalyco/blood#2929](https://github.com/anomalyco/blood/issues/2929). | On POSIX, drain stdin, close fd `0`, and `Libc.open("/dev/tty", 2, 0)` before `tui.run`, or drive `tui.Runtime` manually. |

## blood-ml's limits

### Syntax

| What happens | Do this |
|---|---|
| `f(a, b)` has no space. `f a` works for one simple argument only. | Use brackets when in doubt. `f()` hands over nothing, and `f(())` or `.Ok ()` the value `()`. |
| After lines such as `needs` and `fails`, the body must start in their column, and the `=` can't have a line of its own. | End the last of them with it: `fails SoldOut =`. |
| A lambda after a call takes everything to its right, so a `?` or `\|>` on its line is inside it. | Put the lambda in the brackets, `f(xs, \x -> ..)?`, or start the next line with `\|>`. |
| A line can't start with `.`, because `.Some(x)` is also a value. | End the line above with the dot, or name the step with `let`. |
| A `\|>` that starts a line takes everything above it in that value, so under `if a then b else c` it pipes either result. On the same line it takes only `c`. Further in than the `if`, it is refused, since it looks like the second and would be the first. | Start it in the column of the `if`. Under a `let`, indent it, or it would pipe the `let` itself. |
| A named loop's call must be the last thing a step does: `1 + go(i)` is refused. | Carry the work in the loop's values. |
| A `where` helper sees its function's parameters, not its `let`s. It may change the `mut` and `move` ones, but not give them away. Methods whose receivers are known to borrow on the parameter's user type (or common read-only `std` methods) count as reads; unknown or chained methods still count as changes, so that helper can't run inside `all` or `fork`. Helpers can't have helpers of their own. | Pass the value in. |
| Newtypes are only built and matched like functions when they come from `.mbl` files of the same package or workspace (not fetched dependencies). | Elsewhere: `OrderId { raw = 5 }`. |
| `xs.map(OrderId)` only works where the input is lent and is a simple value. | `\(move x) -> OrderId(move x)`, or `\x -> OrderId(x.clone())`. |
| `id is OrderId(n)` is refused because it always matches; `is (A(1) \| B(2))` or binding alternatives across newtypes are refused too, and `is` can't name a part of a tuple. | `.raw` or `case`; nonbinding alternatives of the same newtype (`is (OrderId(1) \| OrderId(2))`) and extracting from a call (`f() is Limit(.Some(n))`) work. |
| `all`, `race`, `race_ok`, `scope`, `fork`, `with_timeout` and `quote` are keywords, though Blood lets you use them as names. | Rename on import: `import a.b (all as every)`. After a dot they are fine: `xs.all(f)`, `P { scope = s }`. |
| Types for a call go after the whole name: `Option.None @u64`, not `Option @u64.None`. | Blood takes them in either place. |
| Several steps can't stand inside a line, as in Blood's `f({ let a = 1; a })`. | Name the value with `let`. |
| A type variable with a longer name has to be declared, or it counts as a type that doesn't exist. | `forall elem` under the signature or the `impl` line. In `record Pair left right` the head declares them. |
| There are no proofs, and no `dyn` types or numbers as type variables. | See [FUTURE.md](FUTURE.md). |
| A `quote` builds with a `std.meta.Builder`, which has to be called `b`. | Take `mut b : Builder`, or start with `let b = std.meta.builder(s)`. |
| A `quote` can't call a `where` helper. | Make the helper a `def` of its own. |
| The code in a `quote` runs somewhere else, so it can't see the names of the code round it. | `$k` puts the value of `k` in. |
| `-5i64.abs()` is refused, because Blood takes it for `(-5i64).abs()` and `-x.abs()` for `-(x.abs())`. | Say which with brackets. |
| A `where` helper without inputs can't be kept by its name: `let f : fn () -> u64 = zero` is refused, since `zero` looks like its result. | `\() -> zero()`. |
| Multiline forms other than a leading `case` (such as an `if` with steps or a block) can't go in a string's `${..}`. | Name the value with `let` first. |
| A `quote` can't hold a lambda, a `$` in a string, a list with `for` or a pattern that takes something apart (`.Some(x)`), nor call a method on a value, and every name in it needs a type: `let n : u64 = 0`, `for i : u64 in xs`. | Put that code in a `def`, and call it in the `quote`. For a method, name the type: `Vec.len(xs)`. |
| Names given to arguments aren't those of a function's parameters. `f(1, width = 2)` is short for `f(1, .{ width = 2 })`: together they fill in one record. | Take the options as a record with defaults. |
| A parameter or `let` can't be called like the first part of an import's path where that import is used: with `import tasks.store (save)`, `save(tasks)` is refused. Blood has no way to say `tasks.store.save` past a local `tasks`. | Give the local another name. |
| `from nothing` says that a result borrows nothing, so with it no parameter can be called `nothing`. | Give it another name. |
| `do` is only for steps where one value goes, as in `f(do ..)`, or for a scope of its own. After `=`, `then` and `->` it is refused. | Leave it out there. |

### Errors

* Only the commonest refusals are reworded. The rest keep Blood's wording without its hint. If Blood leaves out a trait's name, blood-ml avoids guessing which bound to add. See [Blood #1203](https://github.com/anomalyco/blood/issues/1203).
* One unknown name hides every other error. Fix it and check again.
* Taking apart a linear record or one with private fields points at the pattern when there is only one candidate in the function. Otherwise Blood identifies only the `def`.

### Tools

* A `where` helper's name in the Blood gets a `_` at its end when anything in the package already has it, as in `cost_tax_`. Nothing in a `.mbl` file can call it by that name.
* A source folder outside its package, through a link or a `..`, is refused before anything is written, as Blood refuses it too. So is a link in the generated folder. Put the folder itself there.
* `blood-ml fmt` doesn't break or join lines, so a long line stays long.
* `blood-ml fmt` won't touch a file with a mistake in it. Neither will formatting on save.
* `blood-ml lint` reports local findings against `.mbl` and hand-written `.blood` sources (and refuses `--fix`, which would edit generated files). Plain `blood lint` also reports generated files and downloaded packages.
* `blood-ml test` streams both stdout and stderr through blood-ml to remap locations live; lines longer than 64 KiB pass through without location rewriting.
* Under `blood-ml run`, a program's errors pass through blood-ml, which puts `.mbl` lines in its crashes, failures and `dbg()` output. So the program sees no terminal there and may leave out colours or progress bars. Its input and output are untouched. To give it all three, run `blood-ml check`, then `blood run`.
* On Linux ARM64 with an 8 MiB stack, `blood test --exact -k "what is nested too deeply is refused, not crashed on"` hits a stack overflow; run `ulimit -s 65536` first (CI does this on Linux).
* A package with dependencies needs `blood pkg lock` once before `blood-ml check` works.

### `blood-ml convert`

* Independent top-level refusals are reported together, though any refusal still leaves the whole file alone (and lexical errors stop earlier). Fix them in the Blood, or move that definition to a file of its own.
* In a type others can't see, fields lose their `pub`, which makes no difference.
* Names that are keywords in blood-ml get a `_`. A `def` or a type of its own with such a name is refused, so rename it first. In a trait, service or layer any word can name a function.
* A file under `generated/` or in a hidden folder is left alone, because a `.mbl` file there would never be read.
* A definition that asks something of its type variable, as in `T.zero()`, is refused when the module has something else called `T`, or the definition names a value that. Give one of them another name first.
* It reads older Blood too, such as `|x| x + 1` closures, but a file needs a `namespace`; use `blood-ml convert --stdin` for namespace-free declarations and expressions.
* A `match` or a block inside a string is refused. Give it a name in the Blood first.
* When `package.blood` lists its files in `batches`, `blood-ml convert --package --replace` updates explicit paths automatically (and refuses before writing if a pattern would silently claim moved files). For single-file `convert`, update `batches` by hand so Blood finds the files under `generated/`.
* A program that reads its own `.blood` source while it runs looks for it where it was. 14 tests of Blood's `ui` do, and fail after `--replace`. Point them at `generated`.

### In the editor

* Explicit record fields (`Line { sku = .. }`) and `std`/dependency imports and symbols have hover (via `blood show`), and explicit fields have go to definition. Inferred receiver fields and methods still depend on `blood lsp`; on an untyped local, hover shows the line that names it rather than an inferred type.
* Completion is scoped and syntax-driven (locals, parameters, `where` helpers, imports, workspace definitions, explicit record fields, service operations, variants, attributes and `deriving` traits), without type inference on arbitrary receivers. `blood map 'std.sys.Fs.*' --all --sig --json` omits service operations, so completion fetches those with `blood show --sig --json`.
* Local rename covers unambiguous parameters, simple `let` bindings and `where` helpers, and refuses shorthands, shadowing, and top-level or cross-language names. References cover linked `.mbl` occurrences.
* Lint diagnostics run after a clean check. `blood lint --json` can return `span: null` for whole-definition findings, which blood-ml matches by fully qualified definition name.
* Zed and Neovim individual test runs require titles without escapes; Zed matches an exact test title across the package, so give tests in different modules distinct titles to run them separately.
* The first fallback question to `blood lsp` after an edit can take two seconds in a bigger package, because `blood lsp` checks everything afresh. Most editor queries and all errors don't wait for it.
* `blood lsp` can take 600 MB for a project that uses `ui`. It only starts on an unresolved fallback question, and stops after five minutes without one.
* After a mistake in a function, the lines below it in the same block aren't checked until it is fixed.
* Each project's copy under `~/.cache/blood-ml` takes as much room as its `.blood` folder. It is safe to delete.

## Windows (`ui`)

* `ui` needs `allow_ffi` and a callback allowed in `package.blood`; copy [examples/today/package.blood](examples/today/package.blood). On macOS it needs the Xcode command line tools.
* The size given to `ui.app.run` is a request, and a tiling window manager ignores it. Centre a column with `max_w`.
* `ui.kit.segments_of` needs a width in points; it can't fill its row.
* `ui.kit` controls take their arguments in different orders. Look each one up with `blood map 'ui.kit.*' --docs`, in a package that depends on `ui`.
