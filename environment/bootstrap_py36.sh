#!/bin/bash
# Initialize or reuse the shared Python 3.6 CFD postprocessing environment.
# Usage: bash environment/bootstrap_py36.sh ENV_ROOT [REQUIREMENTS_FILE]
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
root=${1:?Specify the verified shared environment root}
requirements=${2:-$here/requirements/cfd_post_py36.txt}
mkdir -p -- "$root"
root=$(cd "$root" && pwd -P)
env_dir="$root/cfd_post_py36"
py="$env_dir/bin/python3"
if [[ -e "$env_dir" || -L "$env_dir" ]]; then
    echo "Existing environment; validate without reinstalling: $env_dir"
    test -x "$py"
else
    test -f "$requirements"
    base_python=${CFD_BASE_PYTHON:-python3}
    "$base_python" -c 'import sys; print(sys.executable, sys.version); assert sys.version_info[:2] == (3,6), "Python 3.6 required"'
    "$base_python" -m venv "$env_dir"
    "$py" -m pip install --only-binary=:all: -r "$requirements"
fi
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 MPLBACKEND=Agg
"$py" -B "$here/verify_py36.py"
"$py" -m pip check
printf 'PASS: %s\n' "$env_dir"
printf 'Activate with: source %q\n' "$env_dir/bin/activate"
