#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
bash -n install.sh
bash -n src/cloud-sync.sh
python3 tests/test_controller.py
python3 tests/test_installer.py
