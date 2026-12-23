This is a Blood package written in blood-ml: `src/*.mbl` is the source, and `src/generated/*.blood` is what blood-ml makes of it. Both are committed, so that plain `blood` can build it. Never edit the generated files.
Run `blood guide` for syntax/laws, `blood guide std` for typed stdlib signatures, and `blood guide list` for all topics.
After an edit, run `./blood-ml check` (which translates and checks), `blood build -o blood-ml`, and `blood test`. A syntax change takes two rounds: build a blood-ml that knows it first, then use it in `src`. Keep the last `blood-ml` that worked, in case the new one can't read its own source.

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

## Report Blood's own bugs

When a hiccup turns out to be a bug in Blood itself, open an issue on [anomalyco/blood](https://github.com/anomalyco/blood/issues), following their guidelines. Only when all of this holds:

1. **It is theirs.** It shows in a small, plain `.blood` program, with no blood-ml involved, on the newest release.
2. **They would want it.** It is a real defect or a gap in what Blood sets out to do. Something their guides (`blood guide traps`) describe as intended or not built yet is not a bug.
3. **It is new.** Search open and closed issues first. If it is there, add what is missing in a comment, or leave it.
4. **It is worth their time.** Leave out nits, and one issue holds one problem.

Read their README and `.github/ISSUE_TEMPLATE` again each time, since the rules may change, and look at a few recent issues for the tone. Today that means:

* Use the matching template (`bug_report.md`, `compiler_bug.md` or `feature_request.md`), and fill in every heading.
* Start the title with the area, such as `[compiler]` or `[std]`.
* Give the exact program, command and output, the Blood version and the system. Run it once more just before filing.
* They take **no outside pull requests**. A fix can go in the issue as a patch.
* Report security problems privately, as `.github/SECURITY.md` says, never in an issue.
* Leave private paths, names and project details out.

Then link the issue from the entry in `LIMITS.md`, and tell the author it was filed.

Keep `FUTURE.md` true as well: when something is built or a plan changes, update its status there.

## Editors

A new word in the syntax also goes in:

* `editors/tree-sitter/grammar.js`, for Zed and Neovim. Run `tree-sitter generate` there, check that every example still parses, push, and put the new commit in `editors/zed/extension.toml`.
* `editors/vscode/syntaxes/mbl.tmLanguage.json`, for VS Code.
* The indent rules, if a block can follow it: Zed's `config.toml`, VS Code's `language-configuration.json` and `opens` in `editors/nvim/lua/blood-ml.lua`.

The `highlights.scm` files of `zed`, `nvim` and `tree-sitter` say the same thing, with some of Neovim's names being its own.

## Finish with

```sh
examples/check.sh && blood test && blood lint
```

After a change to `convert`, and before every tag, also convert Blood's own packages and run their tests, which takes about 15 minutes. `tests/convert/run.py --help` says what to install for it first:

```sh
tests/convert/run.py ~/path/to/blood --linux
```

When `convert` got something wrong, add the smallest Blood that shows it to `tests/convert/cases`: to `refused` when it can't be right, and otherwise with a test that fails if the meaning changes.
