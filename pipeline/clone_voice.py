#!/usr/bin/env python3
"""Speak each Reel line in Pratham's own voice with AI4Bharat IndicF5 (MIT, open weights).

Runs inside .venv-clone (made by pipeline/setup.sh) so IndicF5's dependencies can't break the
Parler fallback. Called by make_reel.py:

    .venv-clone/bin/python pipeline/clone_voice.py <ref.wav> <ref_text.txt> <lines.json> <out_dir>

lines.json is a list of Devanagari strings; writes out_dir/raw_00.wav, raw_01.wav, ... (24 kHz mono).
"""
import json, sys, time
import numpy as np, soundfile as sf
from transformers import AutoModel

ref, ref_text_file, lines_file, out = sys.argv[1:5]
ref_text = open(ref_text_file, encoding="utf-8").read().strip()
lines = json.load(open(lines_file, encoding="utf-8"))
model = AutoModel.from_pretrained("ai4bharat/IndicF5", trust_remote_code=True)
for i, text in enumerate(lines):
    t0 = time.time()
    audio = model(text, ref_audio_path=ref, ref_text=ref_text)
    audio = np.asarray(audio)
    if audio.dtype == np.int16: audio = audio.astype(np.float32) / 32768.0
    sf.write(f"{out}/raw_{i:02d}.wav", np.array(audio, dtype=np.float32).squeeze(), samplerate=24000)
    print(f"  clone {i:2d} ({time.time()-t0:.0f}s)", flush=True)
