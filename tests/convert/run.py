#!/usr/bin/env python3
"""Does Blood still mean the same after `blood-ml convert`?

Tests Blood packages, converts every file, and runs the same tests on what blood-ml makes of the result.
Each test has to end as it did. Nothing in the packages themselves is touched: it works on copies.

    tests/convert/run.py                  the packages in tests/convert/cases, in a few seconds
    tests/convert/run.py ~/code/blood     every package of Blood itself, in about 15 minutes

For the second, get the source of the Blood you have, and the C libraries that some packages use:

    git clone --depth 1 --branch v0.0.22 https://github.com/anomalyco/blood
    tests/convert/libs.sh
    brew install libngtcp2

`--linux` then also tests, in Docker, the packages with code of their own for Linux. `--quick` only
converts and checks, without running tests. `blood.patch` mends tests of v0.0.20+ that can't pass on a
Mac, all of them fixed or reported since; `run.py` applies it to its copies. A file that starts with `// refused: WHY` must
be refused for that reason. `known.txt` has the files and tests that can't work, and why.
"""
import argparse
import collections
import concurrent.futures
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
LIBS = os.path.join(WORK, "libs")
MANIFESTS = ("package.blood", "workspace.blood")
# Beside `pkg`, what its tests read of the rest of Blood.
BESIDE = ("std", "tools/ui-preview/build.sh")
IMAGE = "blood-ml-linux"
FOR_LINUX = 'is @target(os = "linux")'
# Those with tests of their own for Linux, and what they need.
LINUX = ("pkg/watch", "pkg/walk", "pkg/pty", "pkg/terminal", "pkg/vt")
LINUX_NEEDS = ("pkg/verify", "pkg/ansi", "pkg/ui/tokens")


def run(cwd, *words, **more):
    env = {**os.environ, **more}
    env["LIBRARY_PATH"] = ":".join(p for p in (LIBS, env.get("LIBRARY_PATH")) if p)
    r = subprocess.run(words, cwd=cwd, capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL, env=env)
    return r.returncode, r.stdout, r.stderr


def in_linux(folder, *words):
    # `--init`, since some tests wait for processes that nobody else would clean up after.
    return run(folder, "docker", "run", "--rm", "--init", "-v", f"{folder}:/w", "-w", "/w", IMAGE, *words)


def known():
    """What `known.txt` lists: files that aren't converted, tests that end differently, and tests that
    fail in Blood itself."""
    out = {"file": set(), "test": set(), "blood": set()}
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
        if folder == root:
            below[:] = [d for d in below if d not in ("std", "tools")]
        out += [os.path.relpath(os.path.join(folder, f), root) for f in files if f.endswith(".blood") and f not in MANIFESTS]
    return sorted(out)


def fresh(source, to):
    """Copies `source` to `to`, where only Blood's own cache of earlier runs is kept."""
    os.makedirs(to, exist_ok=True)
    for name in os.listdir(to):
        path = os.path.join(to, name)
        if name != ".blood":
            shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
    skip = shutil.ignore_patterns(".blood", "node_modules")
    shutil.copytree(source, to, ignore=skip, dirs_exist_ok=True)


def results(folder, inside=run, targets=()):
    """How each test under `folder` ended, by its name."""
    code, out, err = inside(folder, "blood", "test", "--json", *targets)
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


def compare(before, after, listed, inside=run, targets=()):
    """Runs the tests of both, and returns those that only fail after converting, and why. A test that
    fails in both shows nothing, so each of those has to be in known.txt."""
    ours = listed["test"]
    with concurrent.futures.ThreadPoolExecutor(1 if inside is in_linux else 2) as both:
        old, new = both.map(lambda folder: results(folder, inside, targets), (before, after))
    lost = sorted(set(old) - set(new))
    broke = {n: why for n, why in failing(new).items() if n in old and n not in failing(old)}
    # A test that fails now and then isn't our doing, so each gets another try, on its own, in both.
    for name in list(broke):
        if name in ours:
            del broke[name]
            continue
        again = [failing_alone(folder, name, inside) for folder in (before, after)]
        if again[0] or not again[1]:
            print(f"  `{name}` doesn't always pass before converting either", flush=True)
            del broke[name]
    fixed = [] if inside is in_linux else sorted(ours & set(new) - set(failing(new)))
    if fixed:
        print(f"  these pass now, so they can go from known.txt: {fixed}")
    print(f"  {sum(map(len, old.values()))} tests: {len(failing(old))} fail before, {len(failing(new))} after", flush=True)
    elsewhere = {n for n, why in failing(old).items() if FOR_LINUX in str(why)}
    if elsewhere:
        print(f"  {len(elsewhere)} of them are only for Linux, where `--linux` runs them", flush=True)
    blind = {n: why for n, why in failing(old).items() if n not in listed["blood"] | elsewhere}
    return (
        [f"the test `{n}` is gone" for n in lost]
        + [f"the test `{n}` fails after converting:\n{str(why)[:600]}" for n, why in broke.items()]
        + [f"the test `{n}` fails before converting too, so it shows nothing:\n{str(why)[:300]}" for n, why in blind.items()]
    )


def failing_alone(folder, name, inside=run):
    code, out, err = inside(folder, "env", "BLOOD_NO_VERDICT_CACHE=1", "blood", "test", "--exact", "-k", name)
    if not re.search(r"\bpicked=[1-9]", out + err):
        sys.exit(f"couldn't run `{name}` on its own in {folder}:\n{(out + err)[-1000:]}")
    return code != 0


def on_linux(before, after, listed):
    """Tests the packages with code for Linux there, in copies of their own."""
    code, out, err = run(HERE, "docker", "build", "-q", "-t", IMAGE, "-f", "linux.Dockerfile", ".")
    if code != 0:
        return ["the image for Linux can't be built:\n" + err[-1500:]]
    sides = []
    for source in (before, after):
        to = os.path.join(WORK, "linux", os.path.basename(source))
        fresh(source, to)
        members = ", ".join(f'"{p}"' for p in LINUX + LINUX_NEEDS)
        open(os.path.join(to, "workspace.blood"), "w").write(f"Workspace {{ members: [{members}] }}\n")
        sides.append(to)
    print("  on Linux:", flush=True)
    return compare(*sides, listed, in_linux, LINUX)


def mend(to):
    """Applies `blood.patch`, which a newer Blood may have parts of."""
    patch = os.path.join(HERE, "blood.patch")
    code, out, err = run(to, "patch", "-p1", "-N", "-t", "-s", "-V", "none", "-r", os.devnull, "-i", patch)
    if code != 0:
        print("  part of blood.patch isn't needed here, or doesn't fit", flush=True)


def trial(name, source, quick, linux=False, workspace=False):
    """Converts one folder of packages, and says whether it came through."""
    began = time.time()
    print(name, flush=True)
    before, after = (os.path.join(WORK, name, side) for side in ("before", "after"))
    for to in (before, after):
        if workspace:
            os.makedirs(to, exist_ok=True)
            fresh(os.path.join(source, "pkg"), os.path.join(to, "pkg"))
            for path in BESIDE:
                there = os.path.join(source, path)
                if os.path.isdir(there):
                    fresh(there, os.path.join(to, path))
                    # With it, Blood would take this for the `std` to use.
                    os.remove(os.path.join(to, path, "package.blood"))
                else:
                    os.makedirs(os.path.dirname(os.path.join(to, path)), exist_ok=True)
                    shutil.copy2(there, os.path.join(to, path))
            mend(to)
            open(os.path.join(to, "workspace.blood"), "w").write('Workspace { members: ["pkg/**"] }\n')
        else:
            fresh(source, to)
    listed = known()
    wrong = convert(before, after, listed["file"])
    if not quick and not any("doesn't pass" in w for w in wrong):
        wrong += compare(before, after, listed)
        if linux:
            wrong += on_linux(before, after, listed)
    for w in wrong:
        print("  ! " + w.replace("\n", "\n    "))
    print(f"  {'failed' if wrong else 'ok'}, in {time.time() - began:.0f}s; both sides are in {os.path.relpath(os.path.join(WORK, name))}", flush=True)
    return not wrong


def main():
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("blood", nargs="?", help="a checkout of Blood, to convert its own packages")
    args.add_argument("--quick", action="store_true", help="only convert and check")
    args.add_argument("--linux", action="store_true", help="also test the code for Linux, in Docker")
    args = args.parse_args()
    if not os.path.exists(TOOL):
        sys.exit("build blood-ml first: blood build -o blood-ml")
    if args.blood:
        if not os.path.isdir(os.path.join(args.blood, "pkg")):
            sys.exit(f"{args.blood} isn't a checkout of Blood: it has no pkg folder")
        sys.exit(not trial("blood", os.path.abspath(args.blood), args.quick, args.linux, workspace=True))
    cases = os.path.join(HERE, "cases")
    # A list, so that every one of them runs.
    sys.exit(not all([trial(name, os.path.join(cases, name), args.quick) for name in sorted(os.listdir(cases))]))


if __name__ == "__main__":
    main()
