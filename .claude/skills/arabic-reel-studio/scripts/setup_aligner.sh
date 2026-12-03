#!/usr/bin/env bash
# Builds deskpai/ctc_forced_aligner (onnxruntime, no torch) into $1 (default ./tools).
# pip install of this package fails (setuptools install_layout bug) -> compile the C++ op directly.
# Review the downloaded source before running it the first time (user approved this tool once).
set -e
T=${1:-tools}; mkdir -p "$T"; D=$(mktemp -d)
pip download ctc-forced-aligner==1.0.2 --no-deps -d "$D" -q
tar xzf "$D"/ctc_forced_aligner-1.0.2.tar.gz -C "$D"
rm -rf "$T/ctc_forced_aligner"; cp -r "$D/ctc_forced_aligner-1.0.2/ctc_forced_aligner" "$T/"
SUF=$(python3 -c "import sysconfig;print(sysconfig.get_config_var('EXT_SUFFIX'))")
g++ -O3 -std=c++17 -shared -fPIC "$T/ctc_forced_aligner/main.cpp" -o "$T/ctc_forced_aligner/align_ops$SUF"
pip install -q librosa unidecode onnxruntime
echo "aligner ready in $T (model downloads from huggingface.co on first run)"
