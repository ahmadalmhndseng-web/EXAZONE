"""Third-party models: pinned by checksum, downloaded on first use, never committed."""
import tarfile
import urllib.request

from . import paths
from .errors import StudioError
from .jsonio import file_sha256

_GH = "https://github.com"
_ASR = f"{_GH}/k2-fsa/sherpa-onnx/releases/download/asr-models"
_OMNI = "sherpa-onnx-omnilingual-asr-1600-languages-300M-ctc-v2-int8-2026-02-05"

REGISTRY = {  # "later": not part of the set-up, brought when the style that needs it is first used
    "rvm_mobilenetv3": {
        "url": f"{_GH}/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_mobilenetv3_fp32.onnx",
        "sha256": "88d4531297118f595bf2fd60f6f566aec2e559393802d1f436c380f0cbbd2828",
        "file": "rvm_mobilenetv3_fp32.onnx", "license": "GPL-3.0", "use": "person matting"},
    "rvm_resnet50": {
        "url": f"{_GH}/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_resnet50_fp32.onnx",
        "sha256": "25db300fcb6ee27f941a1b52c97856e8d1f13c7f35817f81a612f89af0e8a85c",
        "file": "rvm_resnet50_fp32.onnx", "license": "GPL-3.0", "use": "fine person matting, for a person who stands on a new background"},
    "blazeface": {
        "url": "https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/latest/blaze_face_short_range.tflite",
        "sha256": "b4578f35940bf5a1a655214a1cce5cab13eba73c1297cd78e1a04c2380b0152f",
        "file": "blaze_face_short_range.tflite", "license": "Apache-2.0", "use": "face detection"},
    "silero_vad": {
        "url": f"{_ASR}/silero_vad.onnx",
        "sha256": "9e2449e1087496d8d4caba907f23e0bd3f78d91fa552479bb9c23ac09cbb1fd6",
        "file": "silero_vad.onnx", "license": "MIT", "use": "speech detection"},
    "whisper-small": {
        "url": f"{_ASR}/sherpa-onnx-whisper-small.tar.bz2",
        "sha256": "486a46afbb7ba798507190ffe02fea2dd726049af212e774537efac6afb210a6",
        "dir": "sherpa-onnx-whisper-small", "license": "MIT", "use": "transcription (default)",
        "keep": ("small-encoder.int8.onnx", "small-decoder.int8.onnx", "small-tokens.txt")},
    "whisper-base": {
        "url": f"{_ASR}/sherpa-onnx-whisper-base.tar.bz2",
        "sha256": "911b2083efd7c0dca2ac3b358b75222660dc09fb716d64fbfc417ba6c99ff3de",
        "dir": "sherpa-onnx-whisper-base", "license": "MIT", "use": "transcription (faster, weaker Arabic)",
        "keep": ("base-encoder.int8.onnx", "base-decoder.int8.onnx", "base-tokens.txt")},
    "omnilingual-ctc": {
        "url": f"{_ASR}/{_OMNI}.tar.bz2",
        "sha256": "951b32409aade32bd525310bb39e9666773ba3fc611a39e817f620936d76c631",
        "dir": _OMNI, "license": "Apache-2.0", "use": "word timing",
        "keep": ("model.int8.onnx", "tokens.txt", "LICENSE")},
    "birefnet_lite": {
        "url": f"{_GH}/danielgatis/rembg/releases/download/v0.0.0/BiRefNet-general-bb_swin_v1_tiny-epoch_232.onnx",
        "sha256": "5600024376f572a557870a5eb0afb1e5961636bef4e1e22132025467d0f03333",
        "file": "birefnet_lite.onnx", "license": "MIT", "use": "cutting an object out of a photo (style 29)", "later": True},
    "midas_small": {
        "url": f"{_GH}/isl-org/MiDaS/releases/download/v2_1/model-small.onnx",
        "sha256": "2d8c6cb8f415229daf1eb041024208e2608c9f98e17c81cc7c6ecb449c56fd58",
        "file": "midas_small.onnx", "license": "MIT", "use": "the depth of an object in a photo (style 29)", "later": True},
}


def location(name):
    m = REGISTRY[name]
    return paths.MODELS / (m.get("file") or m["dir"])


def is_installed(name):
    m, p = REGISTRY[name], location(name)
    return all((p / k).is_file() for k in m["keep"]) if "dir" in m else p.is_file()


def get(name):
    """Return the local path of a model, downloading and verifying it if needed."""
    if name not in REGISTRY:
        raise StudioError(f"Unknown model '{name}'. Known: {', '.join(REGISTRY)}")
    if is_installed(name):
        return location(name)
    m = REGISTRY[name]
    paths.MODELS.mkdir(parents=True, exist_ok=True)
    tmp = paths.MODELS / f".{name}.part"
    try:
        with urllib.request.urlopen(m["url"], timeout=60) as r, open(tmp, "wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
        actual = file_sha256(tmp)
        if actual != m["sha256"]:
            raise StudioError(f"Model {name} failed its checksum: expected {m['sha256']}, got {actual}. Not installed.")
        if "dir" in m:
            with tarfile.open(tmp) as t:
                for member in t:
                    leaf = member.name.rsplit("/", 1)[-1]
                    if member.isfile() and leaf in m["keep"]:
                        out = location(name) / leaf
                        out.parent.mkdir(exist_ok=True)
                        with t.extractfile(member) as src, open(out, "wb") as dst:
                            while chunk := src.read(1 << 20):
                                dst.write(chunk)
        else:
            tmp.replace(location(name))
    except OSError as e:
        raise StudioError(f"Could not download model {name} from {m['url']}: {e}") from e
    finally:
        tmp.unlink(missing_ok=True)
    return location(name)
