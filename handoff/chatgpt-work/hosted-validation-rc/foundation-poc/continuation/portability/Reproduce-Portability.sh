#!/usr/bin/env bash
set -euo pipefail
# Run bootstrap_runtime.py separately only where trusted runtime acquisition is authorized.
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
POC="$(cd "$HERE/../.." && pwd)"
SOURCE="${1:-$POC/upstream}"
export PYTHONHOME="$HERE/python311"
export LD_LIBRARY_PATH="$HERE/python311/lib"
export PYTHONHASHSEED=0
export PYTHONDONTWRITEBYTECODE=1
PY311="$HERE/python311/bin/python3.11"
"$PY311" "$POC/experiments/p4/run.py" --source "$SOURCE" --out "$HERE/reproduction-current"
"$PY311" "$POC/experiments/p4/run.py" --source "$SOURCE" --case pre-championship --out "$HERE/reproduction-prechamp"
"$PY311" "$HERE/runtime_lock.py" "$HERE/Reproduced-Environment-Lock.json"
"$PY311" "$HERE/numerical_probe.py" --source "$SOURCE" --out "$HERE/Reproduced-Sum311.json"
