# No AI slop: writing and voice rules for pratham.env

Every script, caption and cover is checked against this file before building.
`pipeline/make_reel.py` rejects the hard-banned patterns automatically (see `SLOP_RULES` there);
the rest is your own review in RUNBOOK step 3b.

Sources (Dec 2026): Wikipedia "Signs of AI writing" (WikiProject AI Cleanup, via TechCrunch,
Nov 2025), the "AI Writing Tropes to Avoid" gist (gist.github.com/ossa-ma/f3baa9d25154c33095e22272c631f5a1),
Grammarly's common AI words list, Anaconda's "Deslopping AI prose", and creator write-ups on
AI-sounding scripts and voiceovers (Opus Pro, DEV Community, AOL/"AI accent").
These are practitioner heuristics, not science. The point is not to dodge detectors; it is
that viewers scroll away from anything that sounds templated.

## 1. Words and phrases: never use (hard-banned, the build fails)

English: delve, tapestry, testament, landscape (figurative), realm, paradigm, synergy, ecosystem
(figurative), leverage (verb), utilize, robust, seamless, streamline, harness, game changer /
game-changer, unlock, unleash, elevate, navigate (figurative), pivotal, crucial, fundamentally,
"it's worth noting", "let's dive in" / "dive deep", "let's break it down", "let's unpack",
"here's the thing", "here's the kicker", "here's where it gets interesting", "the truth is",
"what nobody tells you", "nobody talks about", "imagine a world", "think of it as",
"at the end of the day", "in conclusion", "in today's world", "fast-paced", "buckle up",
"let that sink in", "mind-blowing", "wait till the end", "did you know", "you won't believe".

Hinglish equivalents (same templates in Hindi clothing): "sawaal ye hai", "asli kahani ye hai",
"sach ye hai ki", "koi nahi batata", "ye jaan ke hosh ud jayenge", "end tak dekhna".

Formatting: no em dashes (—) or double hyphens in `cap`, `caption` or cover; no Unicode arrows (→)
in captions; at most 2 emojis in the caption, none in the middle of a sentence.

## 2. Structures: avoid (review; at most the limit shown)

- **"Not X, it's Y" / "X nahi, Y hai" negative contrast**: 0 in the caption, at most 1 in the script.
- **"Not X. Not Y. Just Z." / three-fragment openers** ("Ek match. 2.5 crore log. Ek app."): 0.
- **Self-answered question** ("The result? Disaster." / "Aur twist? ..."): at most 1 per Reel.
- **Rule of three everywhere**: lists of exactly three in more than one line. Use two, or four, or the real number.
- **Signposted lessons**: "sabse important lesson", "the lesson here is", "moral of the story". Just say the thing.
- **Fake significance tails**: "...jo dikhata hai ki engineering kitni important hai". Cut the tail.
- **Stakes inflation**: "ye sab badal dega", "internet hil gaya". Use the real, measured effect.
- **Vague attributions**: "experts kehte hain", "reports ke hisaab se". Name the company/source or drop it.
- **Fractal summary**: the last line repeating the first line's point. End on the CTA, not a recap.
- **Repeating our own jokes**: no 5+ word phrase reused from an earlier Reel (the build checks
  history). Example lines in RUNBOOK are illustrations of the *tone*, never text to copy.

## 2b. Personal details (hard rule)

Only his first name "Pratham", his city and the handle pratham.env may appear. Nothing else
personal: no surname, no "fresher" label, employer, college, address, phone, email, family,
salary/money, health, or other facts from his life. Full rule in RUNBOOK step 2b; the build
checks the obvious cases (`privacy_errors` in make_reel.py).

## 3. What to do instead

- Follow VOICE.md (one everyday story, "tum" as the hero, Lekin / Toh / Yeh hai chain, short
  spoken lines). Where an example below differs, VOICE.md wins.
- Write the way Pratham talks to a dev friend: specific nouns, real numbers, a concrete moment
  ("Dhoni batting pe aaya aur number 25 million cross"). One clear idea per line.
- Specific beats clever. A real detail from the source (a date, a team name, a config value,
  an error message) is worth more than any punchline.
- Vary sentence length; one short line after two longer ones, not every line a fragment.
- Humour comes from the situation (irony in the real story), not from stock bits.
- Read every `cap` aloud. If you would not say it in a voice note, rewrite it.
- Hooks: the first 5 words (what a viewer sees and hears in second one) carry the problem, the
  surprise or the tension. Never open with a greeting, a self-introduction, the account, a date,
  background or a question to the viewer. Not a promise ("is video mein..."). Target: under 30%
  of viewers skipping in the first 3 seconds (the first three Reels lost 67%, 42% and 50%).
  Those first words also need something the viewer already knows (WhatsApp, UPI, a big number,
  "tumhara") and a stake for them; an unfamiliar product name or company rivalry alone fails.
  Every hook goes through the hook review in RUNBOOK step 3a (3 alternatives, best one wins).
- CTAs: a specific question about the viewer's own work ("tumhare app mein rate limit hai?"),
  different every day.

## 4. Voice (TTS) rules

AI voiceovers get spotted by: the same energy on every line, no pauses where a person would
breathe, mispronounced English, unnatural emphasis, and identical rhythm across videos.

- Keep the pipeline settings (Rohit voice, pauses capped at 0.14 s, atempo 1.18); do not speed up further.
- In `tts`, use commas and full stops to place natural pauses; break lines over ~22 words.
- Spell English words the way an Indian dev says them, in Devanagari (README tts rules).
- Avoid lines that are only a fragment of 1-3 words in `tts`; Parler reads them flat.
  Merge them into the next sentence.
- You cannot listen in a headless session, so check `build/timeline.json` instead: a line longer
  than 9 s or shorter than 1 s usually sounds rushed or flat; rewrite it.

## 5. Visuals

- Every scene must show the idea of its line (graph for numbers, terminal for a bug, flow for
  architecture). No decorative bigtext just to fill time; at most 3 bigtext scenes per Reel.
- No AI-generated photos of people, logos or fake screenshots. Only the engine's own scenes.
  `window` mockups show generic UI (file lists, a simple app, a terminal); never a real company's
  logo, page or app screen recreated to look real.
