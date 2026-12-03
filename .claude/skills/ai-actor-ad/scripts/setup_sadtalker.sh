#!/usr/bin/env bash
# Installs SadTalker (Apache-2.0) for CPU lip-sync of a still photo. Tested fixes baked in:
#  - download.pytorch.org is blocked -> torch 2.0.1 from PyPI (CUDA wheel runs fine on CPU)
#  - librosa 0.9 needs pkg_resources -> setuptools<70
#  - imageio 2.19 recursion bug on mimsave -> imageio 2.31.6 + imageio-ffmpeg 0.4.9
#  - basicsr needs --no-build-isolation
set -euo pipefail
T=${1:-/home/user/tools}; mkdir -p "$T"; cd "$T"
[ -d SadTalker ] || git clone -q --depth 1 https://github.com/OpenTalker/SadTalker.git
cd SadTalker; mkdir -p checkpoints gfpgan/weights
R=https://github.com/OpenTalker/SadTalker/releases/download/v0.0.2-rc
for f in mapping_00109-model.pth.tar mapping_00229-model.pth.tar SadTalker_V0.0.2_256.safetensors; do [ -s checkpoints/$f ] || curl -sSL --retry 3 -o checkpoints/$f $R/$f; done
G=gfpgan/weights
[ -s $G/alignment_WFLW_4HG.pth ]      || curl -sSL -o $G/alignment_WFLW_4HG.pth https://github.com/xinntao/facexlib/releases/download/v0.1.0/alignment_WFLW_4HG.pth
[ -s $G/detection_Resnet50_Final.pth ] || curl -sSL -o $G/detection_Resnet50_Final.pth https://github.com/xinntao/facexlib/releases/download/v0.1.0/detection_Resnet50_Final.pth
[ -s $G/GFPGANv1.4.pth ]              || curl -sSL -o $G/GFPGANv1.4.pth https://github.com/TencentARC/GFPGAN/releases/download/v1.3.0/GFPGANv1.4.pth
[ -s $G/parsing_parsenet.pth ]        || curl -sSL -o $G/parsing_parsenet.pth https://github.com/xinntao/facexlib/releases/download/v0.2.2/parsing_parsenet.pth
[ -d .venv ] || uv venv -q -p python3.11 .venv
. .venv/bin/activate
uv pip install -q torch==2.0.1 torchvision==0.15.2 "setuptools<70" wheel
uv pip install -q numpy==1.23.4 face_alignment==1.3.5 imageio==2.31.6 imageio-ffmpeg==0.4.9 librosa==0.9.2 numba resampy==0.3.1 pydub==0.25.1 scipy==1.10.1 kornia==0.6.8 tqdm yacs==0.1.8 pyyaml joblib==1.1.0 scikit-image==0.19.3 facexlib==0.3.0 gfpgan av safetensors
uv pip install -q --no-build-isolation basicsr==1.4.2
python -c "import torch,basicsr,gfpgan,face_alignment;print('SadTalker ready')" 2>&1 | tail -1
