#!/usr/bin/env python3
"""Build a pratham.env explainer Reel from a reel spec.

    python3 pipeline/make_reel.py reels/<date>/reel.json [--stills]

Writes reel.mp4 and cover.jpg next to reel.json. See README.md for the spec.
"""
import glob, json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE = os.path.join(ROOT, "engine")
SCENES = {"counter", "reaction", "graph", "servers", "wave", "list", "gate", "flow", "compare", "terminal", "bigtext", "end"}
SPEAKER, TEMPO, GAP, LEAD, TAIL = "Rohit", 1.18, 0.10, 0.25, 1.2

# Voice: Gemini TTS when GEMINI_API_KEY is set (the real key is injected by the environment's network
# secret for generativelanguage.googleapis.com, so run with GEMINI_API_KEY=proxyinjected). If the key is
# missing or Gemini fails, the whole Reel falls back to Indic Parler-TTS so the daily build never stops.
GEMINI_MODEL = os.environ.get("GEMINI_TTS_MODEL", "gemini-3.8-flash-tts")
GEMINI_VOICE = os.environ.get("GEMINI_TTS_VOICE", "Puck")   # upbeat male; alternatives: Achird, Zubenelgenubi, Sadachbia
GEMINI_STYLE = ("a young Indian software engineer chatting with a friend over chai: casual, warm, quick and natural, "
                "a little amused, Indian English accent on tech words, never like a news anchor or an announcer")
GEMINI_TEMPO = 1.0  # no speed-up: stretching the voice is what made it sound robotic

def sh(*a, **k): return subprocess.run(list(a), check=True, **k)
def dur(p): return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]))


# --- AI-slop lint (rules and sources in NO_SLOP.md) ---
SLOP_RULES = [
    r"\bdelv(e|es|ing)\b", r"\btapestry\b", r"\btestament\b", r"\brealm\b", r"\bparadigm\b",
    r"\bsynergy\b", r"\bleverag(e|es|ing)\b", r"\butili[sz]e", r"\brobust\b", r"\bseamless",
    r"\bstreamline", r"\bharness", r"\bgame[- ]?changer", r"\bunlock", r"\bunleash", r"\belevate",
    r"\bpivotal\b", r"\bcrucial\b", r"\bfundamentally\b", r"worth noting", r"dive (in|deep|into)",
    r"let'?s (break (it|this) down|unpack|explore)", r"here'?s the (thing|kicker)",
    r"here'?s where it gets", r"\bthe truth is\b", r"nobody (tells|talks)", r"what nobody",
    r"imagine a world", r"think of it as", r"at the end of the day", r"in conclusion",
    r"in today'?s world", r"fast[- ]paced", r"buckle up", r"let that sink in", r"mind[- ]?blowing",
    r"wait till the end", r"did you know", r"you won'?t believe",
    r"sawaal ye hai", r"asli kahani", r"sach ye hai ki", r"koi nahi batata", r"hosh ud", r"end tak dekh",
    r"sabse important lesson", r"moral of the story", r"\u2014", r"--", r"\u2192",
]
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")

def slop_errors(reel, reel_path=None):
    errs = []
    texts = [("line %d" % i, l.get("cap", "")) for i, l in enumerate(reel.get("lines", []))]
    texts.append(("caption", reel.get("caption", "")))
    texts += [("cover." + k, str(v)) for k, v in reel.get("cover", {}).items() if k in ("top", "big", "bottom")]
    texts.append(("title", reel.get("title", "")))
    for where, t in texts:
        for pat in SLOP_RULES:
            m = re.search(pat, t, re.I)
            if m: errs.append(f"{where}: AI-slop pattern {m.group(0)!r} (see NO_SLOP.md)")
    if len(EMOJI.findall(reel.get("caption", ""))) > 2:
        errs.append("caption: more than 2 emojis (see NO_SLOP.md)")
    selfq = sum(len(re.findall(r"(?:^|[.!]\s)[^?.!]{1,25}\?\s+\S", l.get("cap", ""))) for l in reel.get("lines", []))
    if selfq > 1: errs.append(f"{selfq} self-answered questions ('X? Y.'); at most 1 (see NO_SLOP.md)")
    # no 5-word phrase reused from earlier reels
    if reel_path:
        here = os.path.abspath(os.path.dirname(reel_path))
        def grams(r):
            g = set()
            for l in r.get("lines", []):
                w = re.findall(r"[\w']+", l.get("cap", "").lower())
                g |= {" ".join(w[i:i+5]) for i in range(len(w) - 4)}
            return g
        mine = grams(reel)
        for other in glob.glob(os.path.join(ROOT, "reels", "*", "reel.json")):
            if os.path.abspath(os.path.dirname(other)) == here: continue
            try: shared = mine & grams(json.load(open(other)))
            except Exception: continue
            if shared: errs.append(f"reuses phrase {sorted(shared)[0]!r} from {os.path.basename(os.path.dirname(other))}; write it fresh")
    return errs

# --- Privacy lint (see RUNBOOK step 2b) ---
PRIVACY_RULES = [
    # First name "Pratham" and his city are allowed (his choice, 17 Dec 2026); surname is not.
    r"\bsadana\b", r"\bfresher\b|\u092b\u093c?\u094d\u0930\u0947\u0936\u0930",
    r"[\w.+-]+@[\w-]+\.[\w.]+", r"(?:\+91[\s-]?)?\b[6-9]\d{9}\b",
    r"\b(salary|ctc|lpa|in-hand)\b",
    r"\b(meri|mera|mere|my)\s+(company|office|job|college|salary|manager|boss|team lead|mummy|papa|family|ghar|gf|bf|wife|husband|beti|beta)\b",
    r"\bmaine\s+(sach mein\s+)?(try|use)\s+ki", r"\bi (tried|use|used)\b",
]

def privacy_errors(reel):
    errs, texts = [], []
    for i, l in enumerate(reel.get("lines", [])):
        texts += [(f"line {i} cap", l.get("cap", "")), (f"line {i} tts", l.get("tts", "")),
                  (f"line {i} visuals", json.dumps(l.get("params", {}), ensure_ascii=False))]
    texts += [("caption", reel.get("caption", "")), ("title", reel.get("title", "")),
              ("tag", reel.get("tag", "")), ("hashtags", " ".join(reel.get("hashtags", []))),
              ("cover", json.dumps(reel.get("cover", {}), ensure_ascii=False)),
              ("first comment", reel.get("first_comment", "")),
              ("hook_review", json.dumps(reel.get("hook_review", {}), ensure_ascii=False))]
    for where, t in texts:
        for pat in PRIVACY_RULES:
            m = re.search(pat, t, re.I)
            if m: errs.append(f"{where}: personal detail {m.group(0)!r}; Pratham's personal details never go in a Reel")
    return errs

# --- Hook review and cover (see RUNBOOK steps 3a and 4) ---
# Data (Metricool, Dec 2026): the intro Reel opened on a self-intro and lost 68% of viewers in
# the first 3 s; Hotstar opened on "2019. India vs New Zealand, semi-final." (setup, no tension)
# and lost 42%. Target: under 30%. So the problem, surprise or tension must be on screen and
# being spoken inside the first second.
HOOK_MAX_WORDS = 12       # line 0 must be fully spoken in under ~3.5 s
HOOK_FIRST_WORDS = 5      # captions show 5 words at a time: these are the first-second words
HOOK_MAX_SECONDS = 3.8    # line 0 duration in the voiced timeline
COVER_BIG_WORDS = (2, 6)  # cover "big" line: a 2-6 word hook
HOOK_BAD_OPENERS = re.compile(
    r"\s*(hi|hello|hey|hii+|namaste|namaskar|doston|dosto|guys|friends|welcome|"
    r"main\b|mai\b|mera naam|i am\b|i'?m\b|this is\b|ye (account|channel|page|video)|is (video|reel)|"
    r"in this (video|reel)|aaj (hum|main|ke|ka|ki)\b|today\b|so\b|toh\b|chalo|suno|dekho|"
    r"kya (aap|tum|aapko|tumhe)|kabhi\b|socho|imagine|har (developer|dev)\b|bahut (devs|developers)\b|"
    r"(19|20)\d\d\s*[.,])", re.I)
HOOK_SCENES_BANNED = {"bigtext", "end"}

def hook_errors(reel):
    errs, hr = [], reel.get("hook_review")
    lines = reel.get("lines", [])
    first = lines[0].get("cap", "").strip() if lines else ""
    if not isinstance(hr, dict):
        return ["missing 'hook_review' (RUNBOOK step 3a): review the hook before building"]
    alts = hr.get("alternatives", [])
    if not (isinstance(alts, list) and len(alts) >= 3 and all(isinstance(a, str) and a.strip() for a in alts)):
        errs.append("hook_review.alternatives: write at least 3 alternative hooks")
    if hr.get("verdict") not in ("kept", "rewritten"):
        errs.append("hook_review.verdict must be 'kept' or 'rewritten'")
    if not str(hr.get("why", "")).strip():
        errs.append("hook_review.why: say in one line why the chosen hook beat the others")
    if str(hr.get("chosen", "")).strip() != first:
        errs.append("hook_review.chosen must be exactly line 0's cap (the hook that ships)")
    if len(first.split()) > HOOK_MAX_WORDS:
        errs.append(f"line 0 (hook) has {len(first.split())} words; keep it to {HOOK_MAX_WORDS} or fewer")
    if lines and HOOK_BAD_OPENERS.match(first):
        errs.append("line 0 (hook) opens with a greeting, intro, setup or audience question "
                    f"({HOOK_BAD_OPENERS.match(first).group(0).strip()!r}); open on the problem, surprise or tension")
    # the tension word(s) must be in the first on-screen chunk
    tension = str(hr.get("tension", "")).strip()
    head = " ".join(first.split()[:HOOK_FIRST_WORDS]).lower()
    if not tension:
        errs.append("hook_review.tension: name the word(s) that carry the problem, surprise or tension")
    elif tension.lower() not in head:
        errs.append(f"hook_review.tension {tension!r} is not in line 0's first {HOOK_FIRST_WORDS} words "
                    f"({head!r}); move it to the front so it lands in the first second")
    if lines and lines[0].get("scene") in HOOK_SCENES_BANNED:
        errs.append(f"line 0 uses scene {lines[0].get('scene')!r}; open on a scene that shows the problem (counter, graph, terminal, servers, reaction...)")
    if lines and lines[0].get("scene") == "counter":
        pr = lines[0].get("params", {})
        try:
            if float(pr.get("from", 0)) < 0.8 * float(pr.get("to", 0)):
                errs.append("line 0 counter starts too low; set params.from to at least 80% of 'to' so the big number is on screen at once")
        except (TypeError, ValueError): pass
    return errs

def hook_timing_errors(tl):
    ls = tl.get("lines", [])
    if ls and ls[0].get("dur", 0) > HOOK_MAX_SECONDS:
        return [f"line 0 (hook) takes {ls[0]['dur']:.1f}s to say; keep it under {HOOK_MAX_SECONDS}s (shorten it, RUNBOOK 3a)"]
    return []

def cover_errors(reel):
    errs, cv = [], reel.get("cover", {})
    for k in ("top", "big", "bottom"):
        if not isinstance(cv.get(k), str) or not cv.get(k).strip():
            errs.append(f"cover.{k} is empty; every Reel needs a full cover")
    n = len(str(cv.get("big", "")).split())
    if cv.get("big") and not COVER_BIG_WORDS[0] <= n <= COVER_BIG_WORDS[1]:
        errs.append(f"cover.big has {n} words; use {COVER_BIG_WORDS[0]}-{COVER_BIG_WORDS[1]}")
    return errs

def check_cover_file(p):
    """No cover, no Reel: the file must exist, be a 1080x1920 JPEG and not be blank."""
    if not os.path.exists(p): sys.exit(f"cover check failed: {p} was not written")
    if os.path.getsize(p) < 20000: sys.exit(f"cover check failed: {p} is only {os.path.getsize(p)} bytes (blank?)")
    wh = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                  "stream=codec_name,width,height", "-of", "csv=p=0", p]).decode().strip()
    if wh != "mjpeg,1080,1920": sys.exit(f"cover check failed: {p} is {wh!r}, expected mjpeg,1080,1920")

def validate(reel, reel_path=None):
    errs = []
    for k in ("title", "lines", "caption", "cover"):
        if k not in reel: errs.append(f"missing '{k}'")
    tags = reel.get("hashtags", [])
    if not 3 <= len(tags) <= 5 or not all(re.fullmatch(r"#\w+", t) for t in tags):
        errs.append(f"hashtags must be 3-5 entries like '#SystemDesign', got {tags!r}")
    for i, l in enumerate(reel.get("lines", [])):
        if l.get("scene") not in SCENES: errs.append(f"line {i}: unknown scene {l.get('scene')!r}")
        if re.search(r"[A-Za-z]", l.get("tts", "")): errs.append(f"line {i}: tts must be pure Devanagari (English words spelled phonetically), found Latin letters: {l['tts']!r}")
        if re.search(r"[0-9]", l.get("tts", "")): errs.append(f"line {i}: tts must spell numbers as words, found digits")
        if not l.get("cap"): errs.append(f"line {i}: missing cap")
    errs += slop_errors(reel, reel_path)
    errs += privacy_errors(reel)
    errs += hook_errors(reel)
    errs += cover_errors(reel)
    if errs: sys.exit("reel.json invalid:\n  " + "\n  ".join(errs))

class VoiceUnavailable(Exception): pass

# Pratham's own voice (IndicF5 voice cloning). His reference clip lives in a PRIVATE Hugging Face
# dataset on his own account, named reel-voice, never in this public repo. The build finds it with the
# Hugging Face token the environment injects (HF_TOKEN=hf_proxyinjected). If the dataset, the clip,
# the model or its terms are missing, the Reel falls back to the next voice.
CLONE_DATASET = os.environ.get("VOICE_CLONE_DATASET", "reel-voice")
CLONE_VENV_PY = os.path.join(ROOT, ".venv-clone", "bin", "python")
CLONE_REF_TEXT = ("व्हाट्सऐप का एक सर्वर, गिटलैब का खाली बैकअप, हॉटस्टार पे ढाई करोड़ लोग. कहानी छोटी होगी, लेसन बड़ा होगा. "
                  "अगर तुम भी डेवलपर हो, तो फ़ॉलो कर लो, रोज़ एक नई कहानी मिलेगी. और हाँ, ये रील मैंने शूट नहीं की.")
AUDIO_EXT = (".m4a", ".mp3", ".wav", ".aac", ".ogg", ".opus", ".flac", ".caf", ".mp4", ".mov")

def clone_reference(out):
    """Fetch his clip (and transcript.txt if he added one) from <his HF user>/reel-voice. None if unavailable."""
    if os.environ.get("VOICE_CLONE", "1") == "0" or not os.path.exists(CLONE_VENV_PY): return None
    try:
        from huggingface_hub import HfApi, hf_hub_download
        tok = os.environ.get("HF_TOKEN") or None
        api = HfApi(token=tok); repo = f"{api.whoami()['name']}/{CLONE_DATASET}"
        files = api.list_repo_files(repo, repo_type="dataset")
        clip = next((f for f in sorted(files) if f.lower().endswith(AUDIO_EXT)), None)
        if not clip: print("  voice clone: no audio file in the reel-voice dataset", flush=True); return None
        src = hf_hub_download(repo, clip, repo_type="dataset", token=tok)
        text = CLONE_REF_TEXT
        if "transcript.txt" in files:
            text = open(hf_hub_download(repo, "transcript.txt", repo_type="dataset", token=tok), encoding="utf-8").read().strip() or text
        ref = f"{out}/clone_ref.wav"
        sh("ffmpeg", "-y", "-v", "error", "-i", src, "-ac", "1", "-ar", "24000", "-af",
           "highpass=f=70,silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
           "silenceremove=start_periods=1:start_threshold=-45dB,areverse,loudnorm=I=-20", ref)
        if dur(ref) > 15: print(f"  voice clone: clip is {dur(ref):.0f}s, 8-12s works best", flush=True)
        return ref, text
    except Exception as e:
        print(f"  voice clone unavailable ({type(e).__name__}: {str(e)[:200]})", flush=True); return None

def voice_clone(reel, out, ref, text):
    tf, lf = f"{out}/clone_ref.txt", f"{out}/clone_lines.json"
    open(tf, "w", encoding="utf-8").write(text)
    json.dump([l["tts"] for l in reel["lines"]], open(lf, "w", encoding="utf-8"), ensure_ascii=False)
    try: sh(CLONE_VENV_PY, os.path.join(ROOT, "pipeline", "clone_voice.py"), ref, tf, lf, out)
    except subprocess.CalledProcessError as e: raise VoiceUnavailable(f"IndicF5 failed (exit {e.returncode})")
    if not all(os.path.exists(f"{out}/raw_{i:02d}.wav") for i in range(len(reel["lines"]))):
        raise VoiceUnavailable("IndicF5 wrote too few lines")
    return 1.0, ("silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                 "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                 "silenceremove=stop_periods=-1:stop_duration=0.35:stop_threshold=-45dB:stop_silence=0.3")

def gemini_line(text, raw, key):
    """One line from Gemini TTS into raw (24 kHz mono WAV). Raises VoiceUnavailable on a hard failure."""
    import base64, urllib.request, urllib.error
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    body = {"contents": [{"role": "user", "parts": [{"text": text, "speech_metadata": {"style": GEMINI_STYLE}}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"languageCode": "hi-IN",
                                                  "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": GEMINI_VOICE}}}}}
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    for attempt in range(6):
        req = urllib.request.Request(url, data=data, method="POST",
                                     headers={"Content-Type": "application/json", "x-goog-api-key": key})
        try:
            with urllib.request.urlopen(req, timeout=90) as r: resp = json.load(r)
            part = resp["candidates"][0]["content"]["parts"][0]["inlineData"]
            audio = base64.b64decode(part["data"])
            mime = part.get("mimeType", "")
            if audio[:4] == b"RIFF": open(raw, "wb").write(audio)
            else:  # headerless 16-bit PCM, 24 kHz mono
                sh("ffmpeg", "-y", "-v", "error", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", "pipe:0", raw, input=audio)
            return mime
        except urllib.error.HTTPError as e:
            msg = e.read()[:300].decode("utf-8", "replace")
            if e.code in (429, 500, 502, 503, 504) and attempt < 5:
                m = re.search(r'"retryDelay":\s*"(\d+)', msg); wait = int(m.group(1)) + 1 if m else 15 * (attempt + 1)
                print(f"    gemini {e.code}, retrying in {wait}s", flush=True); time.sleep(wait); continue
            raise VoiceUnavailable(f"HTTP {e.code}: {msg}")
        except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError) as e:
            if attempt < 2: time.sleep(5); continue
            raise VoiceUnavailable(repr(e)[:300])
    raise VoiceUnavailable("too many retries")

def voice_gemini(reel, out, key):
    for i, l in enumerate(reel["lines"]):
        t0 = time.time(); gemini_line(l["tts"], f"{out}/raw_{i:02d}.wav", key)
        print(f"  gemini {i:2d} ({time.time()-t0:.0f}s)", flush=True)
        if i + 1 < len(reel["lines"]): time.sleep(float(os.environ.get("GEMINI_TTS_PAUSE", "6")))  # stay under free-tier per-minute limits
    # keep natural pauses: trim the ends, shorten only pauses longer than 0.35s
    return GEMINI_TEMPO, ("silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                          "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                          "silenceremove=stop_periods=-1:stop_duration=0.35:stop_threshold=-45dB:stop_silence=0.3")

def voice_parler(reel, out):
    import numpy as np, torch, soundfile as sf
    from parler_tts import ParlerTTSForConditionalGeneration
    from transformers import AutoTokenizer
    torch.set_num_threads(os.cpu_count() or 4)
    name = "ai4bharat/indic-parler-tts"
    model = ParlerTTSForConditionalGeneration.from_pretrained(name).eval()
    tok = AutoTokenizer.from_pretrained(name); dtok = AutoTokenizer.from_pretrained(model.config.text_encoder._name_or_path)
    SR = model.config.sampling_rate
    desc = (f"{SPEAKER} speaks in a casual, friendly and expressive conversational tone at a moderately fast pace, "
            "like talking to a friend. The recording is very clear and close-sounding with no background noise.")
    d = dtok(desc, return_tensors="pt")
    for i, l in enumerate(reel["lines"]):
        t0 = time.time(); torch.manual_seed(7 + i)
        p = tok(l["tts"], return_tensors="pt")
        with torch.no_grad():
            a = model.generate(input_ids=d.input_ids, attention_mask=d.attention_mask, prompt_input_ids=p.input_ids, prompt_attention_mask=p.attention_mask)
        a = a.cpu().numpy().squeeze()
        idx = np.where(np.abs(a) > 0.01)[0]
        if len(idx): a = a[max(0, idx[0] - int(.06 * SR)): idx[-1] + int(.06 * SR)]
        sf.write(f"{out}/raw_{i:02d}.wav", a, SR)
        print(f"  parler {i:2d} ({time.time()-t0:.0f}s)", flush=True)
    return TEMPO, ("silenceremove=start_periods=1:start_threshold=-40dB:stop_periods=-1:stop_duration=0.14:"
                   "stop_threshold=-40dB:stop_silence=0.14")

def voice(reel, out):
    key, engine = os.environ.get("GEMINI_API_KEY", "").strip(), None
    ref = clone_reference(out)
    if ref:
        try: tempo, trim = voice_clone(reel, out, *ref); engine = "clone:indicf5"
        except VoiceUnavailable as e: print(f"  cloned voice unavailable ({e}); trying the next voice", flush=True)
    if key and engine is None:
        try: tempo, trim = voice_gemini(reel, out, key); engine = f"gemini:{GEMINI_MODEL}:{GEMINI_VOICE}"
        except VoiceUnavailable as e: print(f"  Gemini voice unavailable ({e}); falling back to Parler for the whole Reel", flush=True)
    if engine is None:
        tempo, trim = voice_parler(reel, out); engine = f"parler:{SPEAKER}"
    t, lines = LEAD, []
    for i, l in enumerate(reel["lines"]):
        raw, fin = f"{out}/raw_{i:02d}.wav", f"{out}/line_{i:02d}.wav"
        af = trim + (f",atempo={tempo}" if abs(tempo - 1) > 1e-3 else "")
        sh("ffmpeg", "-y", "-v", "error", "-i", raw, "-af", af, "-ar", "48000", fin)
        dd = dur(fin); lines.append({**l, "start": round(t, 3), "dur": round(dd, 3)}); t += dd + GAP
        print(f"  voice {i:2d} {l['scene']:9s} {dd:5.2f}s", flush=True)
    print(f"  voice engine: {engine}", flush=True)
    total = round(t + TAIL, 3)
    tl = {"total": total, "lines": lines, "voice_engine": engine}
    json.dump(tl, open(f"{out}/timeline.json", "w"), ensure_ascii=False, indent=1)
    ins, filt = [], []
    for i, l in enumerate(lines):
        ins += ["-i", f"{out}/line_{i:02d}.wav"]; ms = int(l["start"] * 1000)
        filt.append(f"[{i}:a]aresample=48000,adelay={ms}|{ms}[a{i}]")
    filt.append("".join(f"[a{i}]" for i in range(len(lines))) + f"amix=inputs={len(lines)}:normalize=0,apad,atrim=0:{total:.3f}[out]")
    sh("ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", ";".join(filt), "-map", "[out]", "-ac", "2", f"{out}/voice.wav")
    return tl

MUSIC_DIR, SFX_DIR = os.path.join(ENGINE, "music"), os.path.join(ENGINE, "sfx")
MUSIC_GAIN = float(os.environ.get("REEL_MUSIC_GAIN", "0.16"))  # bed level before ducking (about -20 dB under the voice)

def pick_music(seed):
    """A track from engine/music: real tracks (mp3/m4a/wav other than lofi-default) win; rotate by date."""
    found = sorted(f for f in glob.glob(f"{MUSIC_DIR}/*") if f.lower().endswith((".mp3", ".m4a", ".wav")))
    real = [f for f in found if not os.path.basename(f).startswith("lofi-default")]
    pool = real or found
    return pool[sum(map(ord, seed)) % len(pool)] if pool else None

def sfx_events(tl):
    """(file, time, gain): a whoosh into every line after the hook, pops as list rows / flow nodes /
    the right-hand compare card appear (timings match engine.html), and a ding on the end card."""
    ev = []
    for k, l in enumerate(tl["lines"]):
        s, d, sc, p = l["start"], l["dur"], l.get("scene"), l.get("params", {}) or {}
        if k > 0: ev.append(("whoosh", max(0, s - 0.25), 1.0))
        if sc == "list": ev += [("pop", s + 0.6 + i * 0.35, 0.5) for i in range(min(7, len(p.get("rows", []))))]
        elif sc == "flow": ev += [("tick", s + i * 0.25, 0.45) for i in range(min(5, len(p.get("nodes", []))))]
        elif sc == "compare": ev.append(("pop", s + 0.5, 0.55))
        elif sc == "end": ev.append(("ding", s + 0.1, 0.35))
    return [(n, t, g) for n, t, g in ev if t < tl["total"] - 0.3]

def mix(tl, out):
    T = tl["total"]
    track = pick_music(os.path.basename(os.path.dirname(out)))
    if track:  # loop the track to length, keep it under the voice, fade in and out
        sh("ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", track, "-t", f"{T:.3f}", "-af",
           f"aresample=48000,highpass=f=60,lowpass=f=12000,volume={MUSIC_GAIN},afade=t=in:d=1.0,afade=t=out:st={max(0, T-2):.3f}:d=2",
           "-ac", "2", f"{out}/pad.wav")
        print(f"  music: {os.path.basename(track)}", flush=True)
    else:  # old synthetic pad, only if engine/music is empty
        pad = ("aevalsrc='0.20*sin(2*PI*110*t)+0.14*sin(2*PI*164.81*t)*(0.6+0.4*sin(2*PI*0.11*t))"
               "+0.12*sin(2*PI*220*t)*(0.6+0.4*sin(2*PI*0.07*t+1))+0.08*sin(2*PI*261.63*t)*(0.5+0.5*sin(2*PI*0.05*t))"
               f"+0.05*sin(2*PI*329.63*t)*(0.5+0.5*sin(2*PI*0.13*t+2))':s=48000:d={T}")
        sh("ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", pad, "-af", f"lowpass=f=900,volume=0.22,afade=t=in:d=1.5,afade=t=out:st={T-2}:d=2", "-ac", "2", f"{out}/pad.wav")
    files = {"whoosh": f"{ENGINE}/whoosh.wav", "pop": f"{SFX_DIR}/pop.wav", "tick": f"{SFX_DIR}/tick.wav", "ding": f"{SFX_DIR}/ding.wav"}
    ev = [(files[n], t, g) for n, t, g in sfx_events(tl) if os.path.exists(files[n])]
    ins, filt, lab = ["-i", f"{out}/voice.wav", "-i", f"{out}/pad.wav"], [], []
    for i, (f, t, g) in enumerate(ev):
        ins += ["-i", f]; ms = int(t * 1000)
        filt.append(f"[{i+2}:a]aresample=48000,aformat=channel_layouts=stereo,volume={g},adelay={ms}|{ms}[s{i}]"); lab.append(f"[s{i}]")
    filt.append("[0:a]asplit=2[v][vkey]")
    # duck the music hard while he talks (about -12 dB), let it come back up in the gaps
    filt.append("[1:a][vkey]sidechaincompress=threshold=0.02:ratio=10:attack=15:release=350:makeup=1[padd]")
    filt.append(f"[v][padd]{''.join(lab)}amix=inputs={2+len(lab)}:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[out]")
    sh("ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", ";".join(filt), "-map", "[out]", "-ar", "48000", f"{out}/mix.wav")
    sh("ffmpeg", "-y", "-v", "error", "-i", f"{out}/video_noaudio.mp4", "-i", f"{out}/mix.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
       "-shortest", "-movflags", "+faststart", f"{out}/reel.mp4")

def main():
    path = os.path.abspath(sys.argv[1]); out = os.path.dirname(path); stills = "--stills" in sys.argv
    reel = json.load(open(path)); validate(reel, path)
    build = os.path.join(out, "build"); os.makedirs(build, exist_ok=True)
    tlp = os.path.join(build, "timeline.json")
    if stills and os.path.exists(tlp): tl = json.load(open(tlp))
    elif stills:  # rough timing without voice, for a quick visual check
        t, lines = LEAD, []
        for l in reel["lines"]:
            dd = max(2.5, len(l["cap"].split()) * 0.32); lines.append({**l, "start": t, "dur": dd}); t += dd + GAP
        tl = {"total": t + TAIL, "lines": lines}; json.dump(tl, open(tlp, "w"), ensure_ascii=False)
    else:
        tl = voice(reel, build)
        te = hook_timing_errors(tl)
        if te: sys.exit("hook too slow:\n  " + "\n  ".join(te) + "\n  delete build/timeline.json after fixing")
    sh("node", f"{ENGINE}/capture.js", path, tlp, build, *(["stills"] if stills else []))
    check_cover_file(f"{build}/cover.jpg")
    if stills: print("stills in", build); return
    mix(tl, build)
    os.replace(f"{build}/reel.mp4", f"{out}/reel.mp4"); os.replace(f"{build}/cover.jpg", f"{out}/cover.jpg")
    check_cover_file(f"{out}/cover.jpg")
    print(f"DONE {out}/reel.mp4 ({dur(out + '/reel.mp4'):.1f}s) + cover.jpg")

if __name__ == "__main__": main()
