#!/bin/sh
# Builds the C libraries some of Blood's packages are tested with, as their READMEs say, for run.py to
# find. Nothing is installed: they stay in tests/convert/.work/libs.
#
# `quic` and `http.h3` also need libngtcp2 and the OpenSSL it was built with: `brew install libngtcp2`.
set -eu
libs="$(cd "$(dirname "$0")" && pwd)/.work/libs"
mkdir -p "$libs"
cd "$libs"

if [ ! -f libblst.a ]; then
  [ -d blst ] || git clone -q --depth 1 --branch v0.3.17 https://github.com/supranational/blst.git
  (cd blst && ./build.sh >/dev/null)
  cp blst/libblst.a .
fi

if [ ! -f libsecp256k1.a ]; then
  [ -d secp256k1 ] || git clone -q --depth 1 --branch v0.7.1 https://github.com/bitcoin-core/secp256k1.git
  cmake -S secp256k1 -B secp256k1/build -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF \
    -DSECP256K1_ENABLE_MODULE_RECOVERY=ON -DSECP256K1_BUILD_TESTS=OFF -DSECP256K1_BUILD_EXHAUSTIVE_TESTS=OFF \
    -DSECP256K1_BUILD_BENCHMARK=OFF -DSECP256K1_BUILD_EXAMPLES=OFF >/dev/null
  cmake --build secp256k1/build -j >/dev/null
  cp "$(find secp256k1/build -name libsecp256k1.a | head -1)" .
fi
ls -l "$libs"/*.a
