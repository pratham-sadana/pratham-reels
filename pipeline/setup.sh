#!/usr/bin/env bash
# Installs what make_reel.py needs. Safe to re-run.
set -e
python3 -c "import torch, parler_tts, soundfile" 2>/dev/null && { echo "deps ok"; exit 0; }
pip install -q torch soundfile
pip install -q "git+https://github.com/huggingface/parler-tts.git"
pip install -q -U "protobuf>=5.28"
python3 -c "import torch, parler_tts, soundfile; print('deps ok')"
