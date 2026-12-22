# Limits and caveats

Everything that has tripped us up, and what to do instead. Add to this list whenever something new does (see [AGENTS.md](AGENTS.md)).

Every entry was seen with stock `blood 0.0.19` on macOS. When Blood moves on, try them again and delete what no longer holds.

## Blood's limits

These hold in hand-written `.blood` files too.

### Values and types

| What happens | Do this |
|---|---|
| Plain parameters are borrows, so `def id(x : a) -> a = x` is refused. | `move x : a` to take it over, `mut x : a` to change it, or return `x.clone()`. |
| `Option.map` gives its input away, but `Vec.map` only lends it. A lambda has to match. | `o.map(\(move x) -> x + 1)`, but `xs.map(\x -> x + 1)`. |
| `type Row = u64` is refused: a `type` needs a rule. | `newtype Row = u64`. |
| A `case` can't mix plain numbers and values of a refined type: with `Percent` results, `.A -> 0` beside `.B { off } -> off` fails with "should be `u64`, but it is `Percent`". An `if` can. | Write `Percent(0)`. |
| A `type` over `str` has no methods of its own: `title.len()` fails with "no method `.len`". | Pass it to a function that takes a `str`. |
| Rules aren't worked out across names: `n < m and m <= 100` doesn't prove `n <= 100`. | Check `n <= 100` itself. |
| `ensures` is checked while running, and callers can't rely on it. | Give the result a refined type. |
| `deriving Clone` is refused, because everything that isn't linear can already be cloned. | Leave it out. |
| Another module can't write `Tasks {}` when any field is private, even if every field has a default. | Offer a `Tasks.new()`. |
| Some numbers need a type: `let n = 0` is fine if later lines settle it, but not on its own. | `let n : u64 = 0`. |
| `Overflow` isn't in scope everywhere, though `Malformed` is. | Write `std.Overflow`. |
| A module's name can't hold a hyphen, though a package's can. | `module my_app` in the package `my-app`. |
| Names from `is` end with their line: `let ok = o is .Some(n)`, then `n`, is refused. | Use `case`, or use `n` in the same condition. |

### Functions

| What happens | Do this |
|---|---|
| There is no currying: `add(1)` is an error. | `\x -> add(1, x)`. |
| A lambda can't be stored in a name or a record. | Pass it straight to a call. |
| A callback's type can't say `needs`. | Pass a lambda; it may use the services around it when the function it goes to is `@inline`, as `ui.app.run` is. |
| There is one variable for errors, so `fails e` and `fails d` can't meet in one signature, and `e` can't also be a type there. | Use one letter for errors only. |
| A `catch` arm can't start with a dot. | `LineError.TooShort -> ..`, not `.TooShort -> ..`. |
| A one-word test title clashes with a function of the same name. The error only says "first declared at .. duplicate at ..". | Use two words or more. |

### Traits, services and layers

| What happens | Do this |
|---|---|
| Traits can't require other traits, hold constants, or say `needs`. | Ask for both traits where they are used; use a `service` for effects. |
| A trait's function can't have type variables of its own. The error is only `trait_call`. | Put the variable on the trait: `trait Into a`. |
| A function in an `impl` can't ask more of the `impl`'s type variables. | Move the `given` up, under the `impl` line. |
| A layer's state can only be a plain value or one call to a `def`. Even `k + 1` is refused, and so is a service call. | Put the work in a `def` and call that. |
| A layer's values can't have defaults, and its state needs written types. | Make a second layer; write `let count : u64 = ..`. |
| A `bundle` can't hold layers that take values. | Name those in `provide`. |

### Concurrency

| What happens | Do this |
|---|---|
| Every `fork` has to be joined on every path, and a `?` is a way out. | Join them all first: `let p = x.join()`, `let q = y.join()`, then `p? + q?`. |
| A `fork` can fail with only one type of error. `fork parse_u64(s)?` has two. | Catch inside it, or wrap both in one `data` type. |

## blood-ml's limits

### Syntax

| What happens | Do this |
|---|---|
| `f(a, b)` has no space. `f a` works for one simple argument only. | Use brackets when in doubt. |
| After a line such as `needs` or `fails`, the body has no `=` and must start in the same column. | `def f() -> u64 = ..` still needs its `=`, and so does `needs Fs = ..` on the `def`'s own line. |
| A lambda after a call takes everything to its right, so a `?` or `\|>` on its line is inside it. | Put the lambda in the brackets, `f(xs, \x -> ..)?`, or start the next line with `\|>`. |
| A line can't start with `.`, because `.Some(x)` is also a value. | End the line above with the dot, or name the step with `let`. |
| A `\|>` that starts a line takes everything above it in that value, so under `if a then b else c` it pipes either result. On the same line it takes only `c`. | Under a `let`, indent it, or it would pipe the `let` itself. |
| A named loop's call must be the last thing a step does: `1 + go(i)` is refused. | Carry the work in the loop's values. |
| A `where` helper sees its function's parameters, not its `let`s. It may change the `mut` and `move` ones, but not give them away. It can't have helpers, and a trait's functions can't have any. | Pass the value in. |
| Newtypes are only built and matched like functions for those defined in the package's own `.mbl` files. | Elsewhere: `OrderId { raw = 5 }`. |
| `xs.map(OrderId)` only works where the input is lent and is a simple value. | `\(move x) -> OrderId(move x)`, or `\x -> OrderId(x.clone())`. |
| `id is OrderId(n)` is refused because it always matches; `is (OrderId(1) \| OrderId(2))` is refused too. | `.raw` or `case`; `is OrderId(1 \| 2)`. |
| `all`, `race`, `race_ok`, `scope`, `fork` and `with_timeout` are keywords, though Blood lets you use them as names. | Rename on import: `import a.b (all as every)`. After a dot they are fine: `xs.all(f)`, `P { scope = s }`. |
| There is no way to write a type argument in an expression, such as Blood's `Option<u64>.None`. | Write the type on the `let`: `let x : Option u64 = .None`. |
| There are no raw strings (Blood's `r#".."#`). | Escape with `\`. |
| Type variables are single letters. | `a`, not `elem`. |
| There is no `extern`, `quote`, `open` or proof. | Write it in a `.blood` file beside; see [FUTURE.md](FUTURE.md). |

### Errors

* A crash under `blood-ml run` names the generated `.blood` line. `blood-ml test` names the `.mbl` line.
* Only the commonest refusals are reworded. The rest keep Blood's wording without its hint, and a few are bare codes or terse, such as `trait_call` and "priv struct literal".
* One unknown name hides every other error. Fix it and check again.
* "Did you mean" suggestions come from all of `std` and are often far off.

### Tools

* There is no formatter or editor support yet.
* `blood lint` reports on the generated files, and on downloaded packages.
* In a workspace, `blood-ml` translates only the package you are in. Run it once in each member that has `.mbl` files, or Blood finds the others empty.
* A package with dependencies needs `blood pkg lock` once before `blood-ml check` works.

## Windows (`ui`)

* `ui` needs `allow_ffi` and a callback allowed in `package.blood`; copy [examples/today/package.blood](examples/today/package.blood). On macOS it needs the Xcode command line tools.
* The size given to `ui.app.run` is a request, and a tiling window manager ignores it. Centre a column with `max_w`.
* `ui.kit.segments_of` needs a width in points; it can't fill its row.
* `ui.kit` controls take their arguments in different orders. Look each one up with `blood map 'ui.kit.*' --docs`, in a package that depends on `ui`.
