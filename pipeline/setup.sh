#!/usr/bin/env bash
# Installs what make_reel.py needs. Safe to re-run.
set -e
cd "$(dirname "$0")/.."
if ! python3 -c "import torch, parler_tts, soundfile; assert hasattr(torch.jit, 'script')" 2>/dev/null; then
  # torch 2.16 ships a torch.jit without script(), which breaks parler_tts's dac import; pin to 2.6.0
  pip install -q "torch==2.6.0" "torchaudio==2.6.0" soundfile
  pip install -q "git+https://github.com/huggingface/parler-tts.git"
  pip install -q -U "protobuf>=5.28"
fi
python3 -c "import torch, parler_tts, soundfile; print('deps ok')"

# Pratham's own voice (IndicF5) gets its own virtualenv, sharing the system torch, so its
# dependencies can never break the Parler fallback. Any failure here only means no cloned voice.
if [ "${VOICE_CLONE:-1}" != "0" ]; then
  if [ -x .venv-clone/bin/python ] && .venv-clone/bin/python -c "import f5_tts, vocos, torchaudio" 2>/dev/null; then
    echo "clone deps ok"
  else
    (
      set -e
      python3 -m venv --system-site-packages .venv-clone
      TV=$(python3 -c "import torch; print(torch.__version__.split('+')[0])")
      # IndicF5 pins numpy<=1.26.4, which has no build for this Python, so install it without its pins
      .venv-clone/bin/pip install -q --no-deps "git+https://github.com/ai4bharat/IndicF5.git"
      .venv-clone/bin/pip install -q "torchaudio==$TV" torchcodec accelerate cached_path click datasets ema_pytorch \
        hydra-core jieba librosa matplotlib pydub pypinyin safetensors tomli torchdiffeq tqdm \
        transformers_stream_generator vocos wandb "x_transformers>=1.31.14" huggingface_hub
      .venv-clone/bin/python -c "import f5_tts, vocos, torchaudio; print('clone deps ok')"
    ) || { echo "voice clone setup failed: Reels will use the fallback voice"; rm -rf .venv-clone; }
  fi
fi
