#!/usr/bin/env bash
# System programs the studio needs on Ubuntu or Debian, WSL included. Run once, as root:   sudo bash prepare-linux.sh
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Run it with sudo." >&2; exit 1; }
command -v apt-get >/dev/null || { echo "This is for Ubuntu and Debian. Elsewhere: FFmpeg, libEGL, libGL, Python 3.12 with venv, Node 20." >&2; exit 1; }
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq || echo "note: not every package list could be brought up to date"
apt-get install -y -qq ffmpeg libegl1 libgl1 python3-venv curl ca-certificates xz-utils >/dev/null
to="${NODE_PREFIX:-/usr/local}"
if [ -n "${NODE_PREFIX:-}" ] || ! node -e 'process.exit(+process.versions.node.split(".")[0] < 20)' 2>/dev/null; then   # Ubuntu's own Node is too old
  case "$(uname -m)" in x86_64) cpu=x64 ;; aarch64) cpu=arm64 ;; *) echo "No Node for $(uname -m)" >&2; exit 1 ;; esac
  tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT; cd "$tmp"; from=https://nodejs.org/dist/latest-v22.x
  curl -fsSLO "$from/SHASUMS256.txt"
  file="$(grep -o "node-v[0-9.]*-linux-$cpu.tar.xz" SHASUMS256.txt | head -1)"
  curl -fsSLO "$from/$file"; grep " $file\$" SHASUMS256.txt | sha256sum -c --quiet
  mkdir -p "$to"; tar -xJf "$file" -C "$to" --strip-components=1 --exclude='*.md' --exclude=LICENSE
fi
PATH="$to/bin:$PATH"
npx -y playwright@1.63.0 install-deps chromium >/dev/null || echo "note: some libraries of the browser are missing; styles 26, 29 and 30 may not draw"
echo "System is ready: $(ffmpeg -version | head -1 | cut -d' ' -f1-3), Node $(node -v), $(python3 --version)"
