#!/usr/bin/env bash
set -euo pipefail
# Acquisition is a separately authorized preparation step:
# python Prepare-Pinned-Source.py; python ../../continuation/portability/bootstrap_runtime.py
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
POC="$(cd "$HERE/../.." && pwd)"
SOURCE="$HERE/source/landrumc16-College-Football-Analytics-793f150"
export PYTHONHOME="$POC/continuation/portability/python311"
export LD_LIBRARY_PATH="$PYTHONHOME/lib"
export PYTHONHASHSEED=0
export PYTHONDONTWRITEBYTECODE=1
"$PYTHONHOME/bin/python3.11" "$HERE/run.py" --source "$SOURCE" --out "$HERE/reproduced-results"
"$PYTHONHOME/bin/python3.11" "$HERE/compare_public.py" --results "$HERE/reproduced-results" --out "$HERE/reproduced-public-comparison.json"
