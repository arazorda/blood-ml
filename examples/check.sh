#!/bin/sh
# Builds mlblood and tests every example with it.
set -e
cd "$(dirname "$0")/.."
blood build -o mlblood
tool="$PWD/mlblood"
for example in examples/*/; do
    echo "$example"
    (cd "$example" && "$tool" test)
done
