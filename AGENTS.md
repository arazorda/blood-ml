This is a Blood package (`package.blood` + `.blood` files).
Run `blood guide` for syntax/laws, `blood guide std` for typed stdlib signatures, and `blood guide list` for all topics.
Run `blood check` and `blood test` after edits (both auto-sync disk).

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
