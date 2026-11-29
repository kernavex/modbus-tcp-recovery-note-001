#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
out=${1:?supply a fresh output directory}
mkdir -p "$out"
out=$(realpath "$out")
test ! -e "$out/socket-bytes.txt"
cc -O2 -Wall -shared -fPIC evidence/network-captures/observe.c -ldl -o "$out/observe.so"
KV_SOCKET_TRACE="$out/socket-bytes.txt" LD_PRELOAD="$out/observe.so" python3 experiments/run.py --out "$out/trial" --scenario delayed --lag 1.5 --duration .7 --seed 987 --n 1
rm "$out/observe.so"
test -s "$out/socket-bytes.txt"
