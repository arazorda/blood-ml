This is a Blood package (`package.blood` + `.blood` files).
Run `blood guide` for syntax/laws, `blood guide std` for typed stdlib signatures, and `blood guide list` for all topics.
Run `blood check` and `blood test` after edits (both auto-sync disk).

## What this is for

blood-ml exists to make Blood **as readable as it can be**. The model is Haskell, whose syntax the author loves: when two designs are equally clear, take the one closer to Haskell. Every choice is also held to these:

* **Hard to get wrong.** The aim is that incorrect code can't be written. Refuse what is ambiguous or likely a mistake, with an error that says what to write instead. Never let code compile to something other than what it looks like.
* **As fast as Blood.** Generated code costs what hand-written Blood would. Never add a clone, an allocation or a runtime check that the source doesn't show.
* **Expressive.** What people often need to say should be short and direct, and what Blood can say should be sayable here.

When these pull against each other, say so and ask. Judge a syntax change by reading real programs in it, such as `examples/today`, not single lines.

## Before you start

* Read [FUTURE.md](FUTURE.md) for the syntax, what is built, what comes next, and why.
* Read [LIMITS.md](LIMITS.md) before writing `.mbl` code or changing the translation.

## Write down every hiccup

When something trips you up (a refusal you didn't expect, a misleading error, a missing feature, a workaround, a tool that misbehaves), add it to `LIMITS.md` in the same change:

1. Reproduce it with the smallest example that shows it. Don't write down guesses.
2. Put it under Blood, blood-ml or `ui`, as what happens and what to do instead.
3. If the cause is blood-ml, fix it when the fix is small. Otherwise list it.
4. Delete an entry once it no longer holds.

Keep `FUTURE.md` true as well: when something is built or a plan changes, update its status there.

## Finish with

```sh
blood check && blood test && blood lint
examples/check.sh
```
