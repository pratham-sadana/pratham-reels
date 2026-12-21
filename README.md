# pratham-reels

Daily explainer Reels for **@pratham.env**: one real developer case study a day
(how real companies handle load, scale and outages), in Hinglish, about 60 seconds.

```
pipeline/setup.sh                      # install deps (torch, parler-tts) once per machine
python3 pipeline/make_reel.py reels/<date>-<slug>/reel.json --stills   # quick visual check, no voice
python3 pipeline/make_reel.py reels/<date>-<slug>/reel.json            # full build -> reel.mp4 + cover.jpg
```

The voice is AI4Bharat Indic Parler-TTS (speaker "Rohit"), sped up 1.18x with pauses
capped at 0.14 s. The model is gated on Hugging Face; the token comes from the cloud
environment's network secret for huggingface.co, so run with `HF_TOKEN=hf_proxyinjected`.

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
  "lines": [                                // lime style: 12-18 short lines, one scene each, ~60 s total
    { "scene": "counter", "params": { ... },
      "tts": "ट्वेंटी नाइनटीन. इंडिया वर्सेस न्यूज़ीलैंड...",   // what the voice says: PURE Devanagari
      "cap": "2019. India vs New Zealand, ..." }          // on-screen caption: Roman Hinglish
  ],
  "caption": "Instagram caption, hook first line, CTA at the end",
  "hook_review": { "original": "...", "failed": [], "alternatives": ["...", "...", "..."],
                   "chosen": "<exactly lines[0].cap>", "tension": "<words in first 5>", "familiar": "<known word in first 5>", "stake": "...", "verdict": "kept", "why": "..." },  // RUNBOOK 3a; required
  "hashtags": ["#SystemDesign", "..."],
  "sources": ["https://primary-source"]
}
```

**tts rules (the pipeline rejects violations):** Devanagari only. Spell every English word
phonetically (ऑटोस्केलिंग, सर्वर्स, लोड बैलेंसर, डेटाबेस, कैश). Spell numbers as words
(ट्वेंटी-फ़ाइव मिलियन, ढाई करोड़). No digits, no Latin letters. Avoid "..." more than once per line.
`cap` is the same sentence in Roman Hinglish (digits fine).

## Visual style

`"style": "lime"` is the default for Reels dated 22 Dec 2026 or later (modelled on a reference Reel
Pratham sent): near-black background, one neon-lime accent, no header, captions at the top that build
word by word (2-4 word phrases), **key words wrapped in `*asterisks*` in `cap` show in lime with an
underline** (1-2 per line, one inside the hook's first 5 words), a slow camera push on every scene
and hard cuts between lines. Favour the 3D scenes (`laptop`, `stack`, `avatars`, `floor`; drawn in 2D canvas perspective, no WebGL or paid tool), then `window`, `timeline` and `terminal`. Open on a 3D scene in line 0 or 1. Older Reels render in
`"classic"` (the original blue look). Preview frames without a browser are not possible in every
session; the daily run checks stills as RUNBOOK step 4 says.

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
| `window` | macOS-style window mockup (generic UI only) | `kind` files/app/terminal/browser, `title`, `rows` (files: [name, right] e.g. a hash; app: [label, done]; max 10), `lines` (terminal; ">" prompt, "!" red, "+" lime), `heading` (app), `badge` (app), `url` (browser), `highlight` idx, `tag` (white label like HEAD), `light` |
| `timeline` | git-style lime line with nodes; the camera glides to the active node | `nodes` [{label, sub, tag, bad}] (max 12), `active` idx, `from` idx, `gap`, `label` |
| `laptop` | 3D laptop on a dark desk, slow camera orbit; the screen shows a window mockup | `screen` (window params), `label` (big text above), `badge` (mono label with lime dot), `badgeSub`, `yaw0`, `yaw1`, `far`, `near`, `open` (lid angle) |
| `stack` | tilted 3D page over a stack of earlier versions, lime commit line running down it | `page` (window params, default browser), `commits` [hash, ...] (max 10), `layers`, `tilt`, `label` |
| `avatars` | burst of generated avatars (never real photos) pouring out under a counter pill | `label` ("Fork"), `from`, `to`, `format`, `n` (10-90), `seed`, `window` (faint window behind) |
| `floor` | retro lime perspective grid rushing toward the camera, big number on it | `big` ("1972"), `top`, `sub`, `speed` |
| `bigtext` | a big statement | `top`, `big`, `bottom`, `color`, `pill`, `pillColor` |
| `end` | closing CTA | `top`, `big`, `bottom`, `color`, `pill` |

To reuse one graph across lines, give every line the same `points` and move `upto` forward
(e.g. [0,4] then [4,6] then [6,9]).
