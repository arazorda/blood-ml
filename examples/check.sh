#!/bin/sh
# Builds blood-ml, checks that it still makes itself, tests every example with it, checks that all of it is
# formatted, and that converted Blood means the same.
set -e
cd "$(dirname "$0")/.."
blood build -o blood-ml
tool="$PWD/blood-ml"
made() { cat src/generated/*.blood | cksum; }
before=$(made)
"$tool" check
if [ "$before" != "$(made)" ]; then
    echo "src/generated was behind src/*.mbl. It is up to date now: run this again to build with it."
    exit 1
fi
"$tool" fmt --check
for example in examples/*/; do
    echo "$example"
    (cd "$example" && { [ ! -f package.lock ] || blood pkg fetch; } && "$tool" test && "$tool" fmt --check)
done
tests/convert/run.py
