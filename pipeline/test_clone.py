#!/usr/bin/env python3
"""One-off check of Pratham's cloned voice, run where the Reel build runs (needs Hugging Face access).

    pipeline/setup.sh && HF_TOKEN=hf_proxyinjected python3 pipeline/test_clone.py

Speaks one test line in the cloned voice and writes voice-test/clone-test.mp3 (about 8-10 s).
Prints CLONE OK or CLONE FAILED with the reason. Never prints a token or the username.
"""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_reel as m

LINE = "भाई, आज एक इंटरेस्टिंग चीज़ देखते हैं. एक ऐप पे एक साथ लाखों लोग आ गए, और सर्वर ने हाथ खड़े कर दिए."
out = tempfile.mkdtemp()
if not os.path.exists(m.CLONE_VENV_PY): sys.exit("CLONE FAILED: .venv-clone missing (pipeline/setup.sh could not install IndicF5)")
ref = m.clone_reference(out)
if not ref: sys.exit("CLONE FAILED: reference clip not found (private dataset reel-voice, IndicF5 terms, or token)")
try: m.voice_clone({"lines": [{"tts": LINE}]}, out, *ref)
except m.VoiceUnavailable as e: sys.exit(f"CLONE FAILED: {e}")
os.makedirs(os.path.join(m.ROOT, "voice-test"), exist_ok=True)
dst = os.path.join(m.ROOT, "voice-test", "clone-test.mp3")
m.sh("ffmpeg", "-y", "-v", "error", "-i", f"{out}/raw_00.wav", "-af", "loudnorm=I=-16:TP=-1.5", "-ar", "44100", "-b:a", "160k", dst)
print(f"CLONE OK: {dst} ({m.dur(dst):.1f}s)")
