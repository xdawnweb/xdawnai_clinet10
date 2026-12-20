#!/bin/bash
# Build the C++ extension next to app.py (run with PYTHON=/path/to/python if needed)
set -e
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
SUFFIX=$($PY -c "import sysconfig; print(sysconfig.get_config_var('EXT_SUFFIX'))")
g++ -O3 -shared -std=c++17 -fPIC $($PY -m pybind11 --includes) textkit.cpp -o "../textkit${SUFFIX}"
