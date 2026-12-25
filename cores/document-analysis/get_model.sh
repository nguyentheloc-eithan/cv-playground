#!/bin/bash
# Download the optional language model that names the columns of unusual tables. About 5.7 GB. Safe to run again.
# Runs on Macs with Apple silicon. Elsewhere: put a llama.cpp "llama-server" at models/llama/llama-server yourself.
set -eu
cd "$(dirname "$0")"
mkdir -p models/llama
LLAMA=b13710
LLAMA_URL="https://github.com/ggml-org/llama.cpp/releases/download/$LLAMA/llama-$LLAMA-bin-macos-arm64.tar.gz"
LLAMA_SHA=b7230e12bf630c17c6a152aed77c5c9f9e2e154203013c0e54d5c1be7febb55d
MODEL=Qwen3.5-9B-Q4_K_M.gguf
MODEL_URL="https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/resolve/main/$MODEL"
MODEL_SHA=03b74727a860a56338e042c4420bb3f04b2fec5734175f4cb9fa853daf52b7e8

# get URL FILE SHA256: continues a broken download, and keeps a file only if it is exactly the one that was tested.
get() {
  [ -f "$2" ] && return
  curl -fL -C - --retry 3 -o "$2.part" "$1"
  if [ "$(shasum -a 256 "$2.part" | cut -d' ' -f1)" != "$3" ]; then
    rm "$2.part"; echo "$(basename "$2") is not the file that was tested, so it was removed. Run this again."; exit 1
  fi
  mv "$2.part" "$2"
}

if [ ! -x models/llama/llama-server ]; then
  [ "$(uname -sm)" = "Darwin arm64" ] || { echo "The ready-made llama.cpp here is for Apple silicon. See the note at the top of this script."; exit 1; }
  get "$LLAMA_URL" models/llama.tar.gz "$LLAMA_SHA"
  tar xzf models/llama.tar.gz -C models/llama --strip-components 1
  rm models/llama.tar.gz
fi
get "$MODEL_URL" "models/$MODEL" "$MODEL_SHA"
echo "Model ready. apps/device-hub/run.sh starts it by itself."
