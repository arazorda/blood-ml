#!/bin/sh
# Builds blood-ml, tests every example with it, and checks that each is formatted.
set -e
cd "$(dirname "$0")/.."
blood build -o blood-ml
tool="$PWD/blood-ml"
for example in examples/*/; do
    echo "$example"
    (cd "$example" && { [ ! -f package.lock ] || blood pkg fetch; } && "$tool" test && "$tool" fmt --check)
done
