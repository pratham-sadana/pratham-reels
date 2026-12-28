#!/usr/bin/env python3
"""Build a pratham.env explainer Reel from a reel spec.

    python3 pipeline/make_reel.py reels/<date>/reel.json [--stills]

Writes reel.mp4 and cover.jpg next to reel.json. See README.md for the spec.
"""
import glob, json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE = os.path.join(ROOT, "engine")
SCENES = {"counter", "reaction", "graph", "servers", "wave", "list", "gate", "flow", "compare", "terminal", "bigtext", "end", "window", "timeline", "laptop", "stack", "avatars", "floor"}
SCENES_3D = {"laptop", "stack", "avatars", "floor"}
SPEAKER, TEMPO, GAP, LEAD, TAIL = "Rohit", 1.18, 0.10, 0.25, 1.2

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
    r"sabse important lesson", r"moral of the story", r"\blesson ye hai\b", r"\bbhai\b", r"\u2014", r"--", r"\u2192",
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
    r"(19|20)\d\d\s*[.,]|tum\b)", re.I)  # "tum ..." scene openers lost 58-64% (29 Dec)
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
    if str(hr.get("chosen", "")).strip().replace("*", "") != first.replace("*", ""):
        errs.append("hook_review.chosen must be exactly line 0's cap (the hook that ships)")
    if len(first.split()) > HOOK_MAX_WORDS:
        errs.append(f"line 0 (hook) has {len(first.split())} words; keep it to {HOOK_MAX_WORDS} or fewer")
    if lines and HOOK_BAD_OPENERS.match(first):
        errs.append("line 0 (hook) opens with a greeting, intro, setup or audience question "
                    f"({HOOK_BAD_OPENERS.match(first).group(0).strip()!r}); open on the problem, surprise or tension")
    # the tension word(s) must be in the first on-screen chunk
    tension = str(hr.get("tension", "")).strip()
    head = " ".join(first.replace("*", "").split()[:HOOK_FIRST_WORDS]).lower()
    if not tension:
        errs.append("hook_review.tension: name the word(s) that carry the problem, surprise or tension")
    elif tension.lower() not in head:
        errs.append(f"hook_review.tension {tension!r} is not in line 0's first {HOOK_FIRST_WORDS} words "
                    f"({head!r}); move it to the front so it lands in the first second")
    # a casual scroller must recognise something in those first words (Muse Reel, Dec 19: 50% skip
    # on "Rival AI bots WhatsApp se bahar, Meta ka Muse andar": two unfamiliar nouns, no stake)
    familiar = str(hr.get("familiar", "")).strip()
    if not familiar:
        errs.append("hook_review.familiar: name the word(s) in the first 5 that a casual Indian scroller already knows (an app they use, a famous brand, a big number, 'tum/tumhara', a common bug)")
    elif familiar.lower() not in head:
        errs.append(f"hook_review.familiar {familiar!r} is not in line 0's first {HOOK_FIRST_WORDS} words ({head!r}); lead with something they already know")
    if not str(hr.get("stake", "")).strip():
        errs.append("hook_review.stake: say in one line what the viewer gains, loses or fears from this hook")
    if lines and style_of(reel) == "lime" and not re.search(r"\d", first):
        errs.append("line 0 (hook) needs one real number (VOICE.md rule 2: a known moment plus a number)")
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

def style_of(reel):
    return reel.get("style") or ("lime" if str(reel.get("date", "")) >= "2026-12-22" else "classic")

def lime_errors(reel):
    """Lime style (RUNBOOK 'Visual style'): short lines, one or two *key words* per line, varied scenes."""
    if style_of(reel) != "lime": return []
    errs, lines = [], reel.get("lines", [])
    if lines and "*" not in " ".join(lines[0].get("cap", "").split()[:HOOK_FIRST_WORDS]):
        errs.append("line 0: mark the hook's key word with *asterisks* inside the first 5 words (it shows in lime)")
    for i, l in enumerate(lines):
        cap = l.get("cap", "")
        if cap.count("*") % 2: errs.append(f"line {i}: unbalanced * in cap")
        if len(re.findall(r"\*[^*]+\*", cap)) > 2: errs.append(f"line {i}: at most 2 *key words* per line")
        if len(cap.replace("*", "").split()) > 14: errs.append(f"line {i}: {len(cap.split())} words; keep lines to 14 words so the picture changes every 3-4 s")
        if i >= 2 and lines[i-1].get("scene") == l.get("scene") == lines[i-2].get("scene"):
            errs.append(f"line {i}: third '{l.get('scene')}' in a row; change the picture")
    if lines and not any(l.get("scene") in SCENES_3D for l in lines[:2]):
        errs.append("lines 0-1: open on a 3D scene (laptop, stack, avatars or floor); Pratham wants the 3D shot as the visual hook")
    if sum(l.get("scene") in SCENES_3D for l in lines) < 3:
        errs.append("use at least 3 3D scenes (laptop, stack, avatars, floor) across the Reel")
    for i, l in enumerate(lines):
        if l.get("scene") == "avatars" and any(k in json.dumps(l.get("params", {})) for k in ("http", ".jpg", ".png", "photo")):
            errs.append(f"line {i}: avatars are generated; never use photos or image links")
    # VOICE.md rule 1 (Pratham, 22 Dec): a fresh everyday Indian scene, never the reference's Maggi
    story = str(reel.get("story", "")).strip().lower()
    if not story:
        errs.append("missing 'story': name the everyday Indian scene the script uses (VOICE.md rule 1)")
    if "maggi" in story or any(re.search(r"\bmaggi\b", l.get("cap", ""), re.I) for l in lines):
        errs.append("Maggi is the reference Reel's own example; pick another everyday scene (VOICE.md rule 1)")
    try:
        hist = json.load(open(os.path.join(ROOT, "history.json")))
        recent = [str(e.get("story", "")).strip().lower() for e in hist if e.get("date") != reel.get("date")][-7:]
        if story and story in recent: errs.append(f"story {story!r} was used in the last 7 Reels; pick a fresh scene")
    except Exception: pass
    if not 12 <= len(lines) <= 18: errs.append(f"{len(lines)} lines; the lime style uses 12-18 short lines")
    return errs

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
    errs += lime_errors(reel)
    if errs: sys.exit("reel.json invalid:\n  " + "\n  ".join(errs))

def voice(reel, out):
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
    t, lines = LEAD, []
    for i, l in enumerate(reel["lines"]):
        t0 = time.time(); torch.manual_seed(7 + i)
        p = tok(l["tts"], return_tensors="pt")
        with torch.no_grad():
            a = model.generate(input_ids=d.input_ids, attention_mask=d.attention_mask, prompt_input_ids=p.input_ids, prompt_attention_mask=p.attention_mask)
        a = a.cpu().numpy().squeeze()
        idx = np.where(np.abs(a) > 0.01)[0]
        if len(idx): a = a[max(0, idx[0] - int(.06 * SR)): idx[-1] + int(.06 * SR)]
        raw, fin = f"{out}/raw_{i:02d}.wav", f"{out}/line_{i:02d}.wav"
        sf.write(raw, a, SR)
        sh("ffmpeg", "-y", "-v", "error", "-i", raw, "-af",
           "silenceremove=start_periods=1:start_threshold=-40dB:stop_periods=-1:stop_duration=0.14:stop_threshold=-40dB:stop_silence=0.14,"
           f"atempo={TEMPO}", fin)
        dd = dur(fin); lines.append({**l, "start": round(t, 3), "dur": round(dd, 3)}); t += dd + GAP
        print(f"  voice {i:2d} {l['scene']:9s} {dd:5.2f}s ({time.time()-t0:.0f}s)", flush=True)
    total = round(t + TAIL, 3)
    tl = {"total": total, "lines": lines}
    json.dump(tl, open(f"{out}/timeline.json", "w"), ensure_ascii=False, indent=1)
    ins, filt = [], []
    for i, l in enumerate(lines):
        ins += ["-i", f"{out}/line_{i:02d}.wav"]; ms = int(l["start"] * 1000)
        filt.append(f"[{i}:a]aresample=48000,adelay={ms}|{ms}[a{i}]")
    filt.append("".join(f"[a{i}]" for i in range(len(lines))) + f"amix=inputs={len(lines)}:normalize=0,apad,atrim=0:{total:.3f}[out]")
    sh("ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", ";".join(filt), "-map", "[out]", "-ac", "2", f"{out}/voice.wav")
    return tl

def mix(tl, out):
    T = tl["total"]; starts = [l["start"] for l in tl["lines"]][1:]
    pad = ("aevalsrc='0.20*sin(2*PI*110*t)+0.14*sin(2*PI*164.81*t)*(0.6+0.4*sin(2*PI*0.11*t))"
           "+0.12*sin(2*PI*220*t)*(0.6+0.4*sin(2*PI*0.07*t+1))+0.08*sin(2*PI*261.63*t)*(0.5+0.5*sin(2*PI*0.05*t))"
           f"+0.05*sin(2*PI*329.63*t)*(0.5+0.5*sin(2*PI*0.13*t+2))':s=48000:d={T}")
    sh("ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", pad, "-af", f"lowpass=f=900,volume=0.22,afade=t=in:d=1.5,afade=t=out:st={T-2}:d=2", "-ac", "2", f"{out}/pad.wav")
    ins, filt, lab = ["-i", f"{out}/voice.wav", "-i", f"{out}/pad.wav"], [], []
    for i, s in enumerate(starts):
        ins += ["-i", f"{ENGINE}/whoosh.wav"]; ms = int(max(0, s - 0.25) * 1000); filt.append(f"[{i+2}:a]adelay={ms}|{ms}[w{i}]"); lab.append(f"[w{i}]")
    filt.append("[1:a][0:a]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=400[padd]")
    filt.append(f"[0:a][padd]{''.join(lab)}amix=inputs={2+len(lab)}:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[out]")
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
