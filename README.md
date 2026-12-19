# pratham-reels

Daily explainer Reels for **@pratham.env**: one real developer case study a day
(how real companies handle load, scale and outages), in Hinglish, about 60 seconds.

```
pipeline/setup.sh                      # install deps (torch, parler-tts) once per machine
python3 pipeline/make_reel.py reels/<date>-<slug>/reel.json --stills   # quick visual check, no voice
python3 pipeline/make_reel.py reels/<date>-<slug>/reel.json            # full build -> reel.mp4 + cover.jpg
```

**Voice.** Pratham's own voice, cloned with AI4Bharat IndicF5 (MIT, open weights, runs inside the
build in `.venv-clone`, made by `pipeline/setup.sh`). His reference clip is NOT in this public repo:
it lives in a private Hugging Face dataset on his own account named `reel-voice` (any audio file,
8-12 s, plus an optional `transcript.txt`; without one, the build assumes he read the line in
`CLONE_REF_TEXT`). The build finds it through the environment's Hugging Face token
(`HF_TOKEN=hf_proxyinjected`). Natural speed, natural pauses. If the clip, the model, its terms or
the venv are missing, the whole Reel falls back to Gemini TTS (only if `GEMINI_API_KEY` is set) and
then to Indic Parler-TTS (speaker "Rohit", sped up 1.18x, pauses capped at 0.14 s). The log and
`build/timeline.json` (`voice_engine`) say which voice was used. `VOICE_CLONE=0` turns the clone off.

**Music and sound effects.** A track from `engine/music/` loops under the voice and ducks about
12 dB while he talks (`REEL_MUSIC_GAIN`, default 0.16). Real tracks dropped in that folder are used
first, rotated by date; otherwise the generated `lofi-default.wav` plays. Sound effects: a whoosh into
every line, pops as list rows and compare cards appear, ticks on flow nodes, a ding on the end card.
`pipeline/make_sounds.py` regenerates the default beat and the pop, tick and ding. See
`engine/music/README.md` for which tracks are safe to add.

The daily procedure is in [RUNBOOK.md](RUNBOOK.md). Posted topics are in `history.json`.

The separate daily LinkedIn text post lives in [linkedin/](linkedin/README.md) (setup: [linkedin/SETUP.md](linkedin/SETUP.md)).

## reel.json

```jsonc
{
  "date": "2026-12-16",
  "tag": "DEV CASE STUDY",                 // small pill at the top
  "title": "Hotstar × 25.3M viewers",      // header on every frame, keep under ~26 chars
  "handle": "@pratham.env",
  "cover": { "top": "2.5 crore log, ek saath", "big": "Hotstar kaise bacha?", "bottom": "Dev case study 👇",
             "color": "yellow", "visual": "graph" },   // visual: graph | server
  "lines": [                                // 9-12 lines, one scene each, ~60 s total
    { "scene": "counter", "params": { ... },
      "tts": "ट्वेंटी नाइनटीन. इंडिया वर्सेस न्यूज़ीलैंड...",   // what the voice says: PURE Devanagari
      "cap": "2019. India vs New Zealand, ..." }          // on-screen caption: Roman Hinglish
  ],
  "caption": "Instagram caption, hook first line, CTA at the end",
  "hook_review": { "original": "...", "failed": [], "alternatives": ["...", "...", "..."],
                   "chosen": "<exactly lines[0].cap>", "tension": "<words in first 5>", "verdict": "kept", "why": "..." },  // RUNBOOK 3a; required
  "hashtags": ["#SystemDesign", "..."],
  "sources": ["https://primary-source"]
}
```

**tts rules (the pipeline rejects violations):** Devanagari only. Spell every English word
phonetically (ऑटोस्केलिंग, सर्वर्स, लोड बैलेंसर, डेटाबेस, कैश). Spell numbers as words
(ट्वेंटी-फ़ाइव मिलियन, ढाई करोड़). No digits, no Latin letters. Avoid "..." more than once per line.
`cap` is the same sentence in Roman Hinglish (digits fine).

## Scenes and params

Colors: blue, cyan, orange, red, green, yellow, purple, ink.

| scene | what it shows | params |
|---|---|---|
| `counter` | number counting up, in a phone | `to`, `from`, `format` (indian/plain/compact), `prefix`, `suffix`, `badge` ("● LIVE"), `badgeColor`, `sub`, `label`, `device` ("none" for no phone), `color` |
| `reaction` | server or database with a speech bubble | `object` (server/db), `symbol` ("?", "!", "💀"), `bubbleColor`, `label`, `down` (bool) |
| `graph` | line graph, can be split over several lines | `points` [[x,y],...], `upto` [fromIdx,toIdx] (part to draw in this line), `unit` ("M"), `ymax`, `ylabel`, `color`, `shake`, `tag`, `tagColor`, `tagAt` (0-1), `labels` [{i, text, big, below, color}], `note` |
| `servers` | rack of servers | `count` 1-4, `state` ok/booting/warming/hot/down, `downIndex`, `badge`, `label`, `users` (waiting/leaving/happy), `usersNote` |
| `wave` | traffic tsunami rising | `word`, `sub`, `color` |
| `list` | receipt/checklist | `title`, `rows` [[left, right, "bad"/"good"]] (max 7), `stamp`, `stampColor` |
| `gate` | users blocked, then let in | `mode` (auto/blocked/open), `blocked`, `open` |
| `flow` | architecture diagram, top to bottom | `nodes` (max 5, string or {name, sub}), `highlight` idx, `highlightColor`, `broken` idx, `label` |
| `compare` | before vs after cards | `left`/`right` {title, value, sub, color}, `arrow` (bool), `label` |
| `terminal` | typed terminal output | `title`, `lines` (prefix "$" cyan, "!" red, "+" green; max 11) |
| `bigtext` | a big statement | `top`, `big`, `bottom`, `color`, `pill`, `pillColor` |
| `end` | closing CTA | `top`, `big`, `bottom`, `color`, `pill` |

To reuse one graph across lines, give every line the same `points` and move `upto` forward
(e.g. [0,4] then [4,6] then [6,9]).
