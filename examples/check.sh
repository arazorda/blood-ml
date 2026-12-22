#!/bin/sh
# Builds blood-ml and tests every example with it.
set -e
cd "$(dirname "$0")/.."
blood build -o blood-ml
tool="$PWD/blood-ml"
for example in examples/*/; do
    echo "$example"
    (cd "$example" && { [ ! -f package.lock ] || blood pkg fetch; } && "$tool" test)
done
