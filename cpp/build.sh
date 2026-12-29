#!/bin/bash
# Build the C++23 extension next to app.py (run with PYTHON=/path/to/python if needed)
set -e
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
SUFFIX=$($PY -c "import sysconfig; print(sysconfig.get_config_var('EXT_SUFFIX'))")
INC=$($PY -m pybind11 --includes)
g++ -O3 -shared -std=c++23 -fPIC $INC textkit.cpp -o "../textkit${SUFFIX}" \
  || g++ -O3 -shared -std=c++2b -fPIC $INC textkit.cpp -o "../textkit${SUFFIX}"
