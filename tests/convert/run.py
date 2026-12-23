#!/usr/bin/env python3
"""Does Blood still mean the same after `blood-ml convert`?

Tests Blood packages, converts every file, and runs the same tests on what blood-ml makes of the result.
Each test has to end as it did. Nothing in the packages themselves is touched: it works on copies.

    tests/convert/run.py                  the packages in tests/convert/cases, in a few seconds
    tests/convert/run.py ~/code/blood     every package of Blood itself, in about half an hour

For the second, get the source of the Blood you have:

    git clone --depth 1 --branch v0.0.19 https://github.com/anomalyco/blood

`--quick` only converts and checks, without running tests. A file that starts with `// refused: WHY` must
be refused for that reason. `known.txt` has the files and tests that can't work, and why.
"""
import argparse
import collections
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(os.path.dirname(HERE))
WORK = os.path.join(HERE, ".work")
TOOL = os.path.join(TOP, "blood-ml")
MANIFESTS = ("package.blood", "workspace.blood")


def run(cwd, *words):
    r = subprocess.run(words, cwd=cwd, capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL)
    return r.returncode, r.stdout, r.stderr


def known():
    """What `known.txt` lists: files that aren't converted, and tests that end differently."""
    out = {"file": set(), "test": set()}
    for line in open(os.path.join(HERE, "known.txt")):
        line = line.strip()
        if line and not line.startswith("#"):
            kind, name = line.split(" ", 1)
            out[kind].add(name)
    return out


def sources(root):
    """The `.blood` files under `root` that somebody wrote, by their path from there."""
    out = []
    for folder, below, files in os.walk(root):
        below[:] = sorted(d for d in below if not d.startswith(".") and d != "generated")
        out += [os.path.relpath(os.path.join(folder, f), root) for f in files if f.endswith(".blood") and f not in MANIFESTS]
    return sorted(out)


def fresh(source, to):
    """Copies `source` to `to`, where only Blood's own cache of earlier runs is kept."""
    os.makedirs(to, exist_ok=True)
    for name in os.listdir(to):
        path = os.path.join(to, name)
        if name != ".blood":
            shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
    skip = shutil.ignore_patterns(".blood", "node_modules", "generated")
    shutil.copytree(source, to, ignore=skip, dirs_exist_ok=True)


def results(folder):
    """How each test under `folder` ended, by its name."""
    code, out, err = run(folder, "blood", "test", "--json")
    try:
        report = json.loads(out.strip().split("\n")[-1])
    except (ValueError, IndexError):
        sys.exit(f"`blood test` said nothing usable in {folder}:\n{(out + err)[-3000:]}")
    ends = collections.defaultdict(list)
    for t in report["choices"]:
        seen = t["observation"] or {}
        passed = not t["refusal"] and seen.get("stop") == "Complete"
        ends[t["name"]].append((passed, t["refusal"] or seen.get("detail", "")))
    if not ends:
        sys.exit(f"no tests ran in {folder}:\n{(out + err)[-3000:]}")
    return ends


def failing(ends):
    return {name: next(why for ok, why in all_ if not ok) for name, all_ in ends.items() if not all(ok for ok, _ in all_)}


def follow(root, left):
    """Points each manifest's `batches` at the generated files; `left` are those that weren't converted."""
    for folder, below, files in os.walk(root):
        below[:] = [d for d in below if not d.startswith(".")]
        if "package.blood" not in files:
            continue
        home = os.path.relpath(folder, root)

        def moved(m):
            path = m.group(1)
            if not path.startswith(home + "/") or "**" in path or path in left:
                return m.group(0)
            stay = "".join(f', "{f}"' for f in sorted(left) if fnmatch.fnmatch(f, path))
            return f'"{home}/generated/{path[len(home) + 1:]}"{stay}'

        manifest = os.path.join(folder, "package.blood")
        text = open(manifest).read()
        now = re.sub(r'"([^"\n]*/[^"\n]*\.blood)"', moved, text)
        if now != text:
            open(manifest, "w").write(now)


def notes(text, mark):
    """How often each comment is in `text`. Its strings don't count."""
    shape = re.compile(
        r'"""(?:.|\n)*?"""|r(#+)"(?:.|\n)*?"\1|r"[^"]*"|"(?:\\.|[^"\\])*"|\'(?:\\.[^\']*|[^\'\\])\'|' + mark + r"[^\n]*")
    found = (m.group() for m in shape.finditer(text))
    words = (" ".join(x.lstrip(mark[0] + "!").split()) for x in found if x.startswith(mark))
    return collections.Counter(w for w in words if w)


def convert(before, after, expected):
    """Converts everything in `after`, and returns what is wrong with the result."""
    wrong, plain, refused = [], [], {}
    for f in sources(after):
        first = open(os.path.join(after, f)).readline()
        if first.startswith("// refused: "):
            refused[f] = first[len("// refused: "):].strip()
        else:
            plain.append(f)
    for f, why in refused.items():
        code, out, err = run(after, TOOL, "convert", "--replace", f)
        if code == 0 or f"error: {why}\n" not in err:
            wrong.append(f"{f} should be refused, because {why}, but: {(out + err).strip()[:400] or 'it was converted'}")
        elif not os.path.exists(os.path.join(after, f)):
            wrong.append(f"{f} was refused, and deleted all the same")
    _, _, err = run(after, TOOL, "convert", "--replace", *plain)
    left = {f for f in plain if os.path.exists(os.path.join(after, f))}
    for f in sorted(left - expected):
        wrong.append(f"{f} wasn't converted")
    if left - expected:
        wrong.append(err[:2000])
    for f in sorted(set(plain) - left):
        old, new = open(os.path.join(before, f)).read(), open(os.path.join(after, f[:-6] + ".mbl")).read()
        for note in notes(old, "//") - notes(new, "--"):
            # A `//` in the hole of a string looks like a comment to `notes`, but it is still there after.
            if not re.search("//[/! ]*" + re.escape(note), " ".join(new.split())):
                wrong.append(f"{f} lost the comment `{note[:100]}`")
    follow(after, left | set(refused))
    code, out, err = run(after, TOOL, "check")
    if code != 0:
        wrong.append("the result doesn't pass `blood-ml check`:\n" + (out + err)[:3000])
    code, out, err = run(after, TOOL, "fmt", "--check")
    if code != 0:
        wrong.append("`blood-ml fmt` would change the result:\n" + (out + err)[:1000])
    print(f"  {len(plain) - len(left)} files converted, {len(refused)} refused as they should be, {len(left)} left", flush=True)
    return wrong


def compare(before, after, ours):
    """Runs the tests of both, and returns those that only fail after converting, and why."""
    old, new = results(before), results(after)
    lost = sorted(set(old) - set(new))
    broke = {n: why for n, why in failing(new).items() if n in old and n not in failing(old)}
    # A test that fails now and then isn't our doing, so each gets another try, on its own, in both.
    for name in list(broke):
        if name in ours:
            del broke[name]
            continue
        again = [failing_alone(folder, name) for folder in (before, after)]
        if again[0] or not again[1]:
            print(f"  `{name}` doesn't always pass before converting either", flush=True)
            del broke[name]
    fixed = sorted(ours & set(new) - set(failing(new)))
    if fixed:
        print(f"  these pass now, so they can go from known.txt: {fixed}")
    print(f"  {sum(map(len, old.values()))} tests: {len(failing(old))} fail before, {len(failing(new))} after", flush=True)
    return [f"the test `{n}` is gone" for n in lost] + [f"the test `{n}` fails after converting:\n{why[:600]}" for n, why in broke.items()]


def failing_alone(folder, name):
    env = {**os.environ, "BLOOD_NO_VERDICT_CACHE": "1"}
    r = subprocess.run(["blood", "test", "--exact", name], cwd=folder, capture_output=True, stdin=subprocess.DEVNULL, env=env)
    return r.returncode != 0


def trial(name, source, quick, workspace=False):
    """Converts one folder of packages, and says whether it came through."""
    began = time.time()
    print(name, flush=True)
    before, after = (os.path.join(WORK, name, side) for side in ("before", "after"))
    for to in (before, after):
        if workspace:
            os.makedirs(to, exist_ok=True)
            fresh(os.path.join(source, "pkg"), os.path.join(to, "pkg"))
            open(os.path.join(to, "workspace.blood"), "w").write('Workspace { members: ["pkg/**"] }\n')
        else:
            fresh(source, to)
    listed = known()
    wrong = convert(before, after, listed["file"])
    if not quick and not any("doesn't pass" in w for w in wrong):
        wrong += compare(before, after, listed["test"])
    for w in wrong:
        print("  ! " + w.replace("\n", "\n    "))
    print(f"  {'failed' if wrong else 'ok'}, in {time.time() - began:.0f}s; both sides are in {os.path.relpath(os.path.join(WORK, name))}", flush=True)
    return not wrong


def main():
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("blood", nargs="?", help="a checkout of Blood, to convert its own packages")
    args.add_argument("--quick", action="store_true", help="only convert and check")
    args = args.parse_args()
    if not os.path.exists(TOOL):
        sys.exit("build blood-ml first: blood build -o blood-ml")
    if args.blood:
        if not os.path.isdir(os.path.join(args.blood, "pkg")):
            sys.exit(f"{args.blood} isn't a checkout of Blood: it has no pkg folder")
        sys.exit(not trial("blood", os.path.abspath(args.blood), args.quick, workspace=True))
    cases = os.path.join(HERE, "cases")
    # A list, so that every one of them runs.
    sys.exit(not all([trial(name, os.path.join(cases, name), args.quick) for name in sorted(os.listdir(cases))]))


main()
