# Everyday blood-ml

[Run the examples and their tests](../examples/forms/src/cookbook.mbl) with `blood-ml test` from `examples/forms`.

## Return early

Use `??` to choose what happens when an `Option` is empty. A fallback value continues the calculation. A `return` leaves the function.

```haskell
def next_page(page : Option u64) -> u64 =
  let n = page ?? return 1
  n + 1
```

Here `.None` gives 1. Writing `page ?? 1` would add one to the fallback and give 2.

Indent several steps under `??` when you need to do something before returning.

```haskell
def read_count(count : Option u64, mut missed : u64) -> u64 =
  let n = count ??
    missed += 1
    return 0
  n
```

Use `let … else` to take a value apart. The `else` branch must leave, so the names are available on the next line.

```haskell
def price(result : Result u64 str) -> u64 =
  let .Ok(n) = result else return 0
  n
```

The same works with `let .Some(n) = page else return 1`. Use `case` if you need the error, or `?` to pass on `.None` or `.Err` when the function returns the corresponding type.

## Change one field

```haskell
record Item
  name : str
  qty  : u64

def restock(move old : Item, n : u64) -> Item =
  Item { qty = n, ..old }
```

Put `..old` last. It supplies the fields you left out. Here the new item takes ownership of `old.name`. To keep the original, call `restock(old.clone(), 3)` and pay for the copy explicitly.

## Test a pattern or a range

Negate the whole test with `not (page is .Some(_))`. To match a range, bind the value and put a condition after it.

```haskell
import forms.tokens (TAB)

const SPACE : u8 = ' '

def classify(b : u8) -> str =
  case b of
    TAB | SPACE -> "space"
    x if x >= '0' and x <= '9' -> "digit"
    _ -> "other"
```

Here `TAB` is declared as `pub const TAB : u8 = '\t'` in `forms.tokens`. A constant in a pattern needs a single integer, boolean or character literal. For a computed constant or a newtype value, use a guard such as `x if x == KEY -> true`.

Use `<` for an exclusive upper bound and `<=` to include it. Keep a final branch for the remaining values. Blood doesn't use guards to prove that a `case` covers everything.

## Write literal text across lines

```haskell
let text = r#"pattern = "\d+"
value = "${name}""#
```

The first character is `p`. The newline, quotes, backslash and `${name}` are literal. If the text contains `"#`, use `r##"... "##` with two hashes at each end. Raw strings keep indentation too. Use `"""` when you want interpolation and indentation removed up to the closing delimiter's column.

## Pick the smaller or larger number

```haskell
import std.num (min, max)

def page_size(n : u64) -> u64 = max(1u64, min(n, 100u64))
```

These functions work for any type with `Ord`. They take ownership of their arguments. Integers are `Copy`.

## Borrow the elements of a set

```haskell
def total(names : Set str) -> u64 =
  let size = 0u64
  for name in names.items_view()
    size += name.len()
  size
```

`items_view()` lends a slice. You can also use it in a comprehension such as `[name.len() for name in names.items_view()]`. Use `items()` when you want a separate vector of cloned elements.

## Turn a byte buffer into text

```haskell
import std.bytes (Bytes)

def finish(move buf : Bytes) -> str
  fails Malformed =
  Bytes.into_str(move buf)?
```

| What you need | What to write |
|---|---|
| Read the bytes while keeping the buffer | `buf.view_of()` borrows a `[u8]`. |
| Check UTF-8 without allocating text | `std.bytes.validate_utf8(buf)?` |
| Keep both the buffer and an owned string | `buf.to_str()?` validates and copies. |
| Finish with the buffer and own its text | `Bytes.into_str(move buf)?` validates and transfers storage without copying. |

The consuming call takes the buffer even if validation fails. Blood 0.0.22 has no public conversion from borrowed bytes to a borrowed `view str`.
