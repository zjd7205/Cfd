#!/usr/bin/env bash
# Compile offline and check the actual SASS targets, including the OCCA flag path.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
nvcc=${CUDACXX:-nvcc}
targets=$("$nvcc" --list-gpu-code)
models=("$@")
if (( $# == 0 )); then models=(V100 A100 A30 P100); fi

for gpu in "${models[@]}"; do
    case "${gpu^^}" in
        V100) sm=70 ;;
        A100|A30) sm=80 ;;
        P100) sm=60 ;;
        *) echo "Unsupported profile: $gpu" >&2; exit 2 ;;
    esac
    if ! grep -Fxq "sm_$sm" <<<"$targets"; then
        echo "$nvcc lacks sm_$sm for $gpu. Use a compatible toolkit or select another profile." >&2
        exit 2
    fi
    build="$tmp/$gpu"
    cmake -S "$src" -B "$build" -DJUCHIYUN_GPU="$gpu"
    cmake --build "$build"
    for file in probe.o jit-flags.cubin; do
        sass=$(cuobjdump --dump-sass "$build/$file")
        grep -Eq "code for sm_${sm}([[:space:]]|$)" <<<"$sass" || { echo "$gpu $file: wrong target" >&2; exit 1; }
        grep -Eq 'DFMA|DMUL|DADD' <<<"$sass" || { echo "$gpu $file: no FP64 arithmetic" >&2; exit 1; }
    done
    echo "PASS $gpu sm_$sm (CMake + nvcc with OCCA flags, FP64)"
done
