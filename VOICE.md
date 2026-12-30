# Script voice for pratham.env (from Pratham's reference Reel, 22 Dec 2026)

Pratham sent a reference Reel and asked that every future Reel sounds like it. Its script was read
from the on-screen captions (the audio was not heard), so these rules cover the words, rhythm and
structure, not the voice's tone. Where the creator-dna skill or older RUNBOOK lines differ, this
file wins for pratham.env scripts.

## What the reference does

It explains system design (server, database, indexing, vertical and horizontal scaling, load
balancer, read replicas, queue) through one running story: you open a Maggi stall and it grows.
(The Maggi stall is the reference's own example; our Reels never reuse it, see rule 1.)

- **Hook:** "Tum duniya ki best Maggi banate ho," — the viewer is the hero of an everyday Indian
  scene in the first five words. No intro, no jargon, no question. The tech word arrives only on
  line 3: "aur yeh hua ek server."
- **Engine:** problem → fix → name, again and again, each fix causing the next problem:
  "Lekin tumhe yaad nahi kisne kya order kiya tha." / "Toh tum har order ko database mein likhte
  ho." / "Lekin Rahul ko dhoondhne ke liye har page palatna padega." / "Toh tum aage ek list
  lagate ho..." / "Yeh hui indexing."
- **Naming:** the concept is shown in the story first and named last, in a 3-4 word line:
  "Yeh hai vertical scaling." "Yeh hai load balancer." "Yeh hai queue."
- **Escalation:** the numbers grow with the story: pachaas log → do ghante wait → lakhon orders.
- **Sentences:** short and spoken, 4-10 words per caption, one clause each, often continued with
  "aur" across two captions. About 25 sentences in 80 seconds.
- **Hinglish:** Hindi grammar in Roman script, everyday words, English only for the tech terms
  and a few common words (shop, customer, cost, easy, busy). "tum", never "aap". No "bhai", no
  slang, no hype words, no jokes bolted on; the lightness comes from the story ("Meri usual
  wali.", fictional customers Rahul, Meena, Arjun).
- **Ending:** a two-line big picture that ties it together ("Har fix ki ek cost hai, wo hua system
  design. Aur har step ki ek team hai, wo hua business."), then a short open question that loops
  back to the start ("Toh yeh sab aakhir karna kyun tha? Kyunki...").

## Rules for every pratham.env script

1. **One story, start to finish, in a fresh everyday Indian scene.** Pratham's rule (22 Dec):
   never reuse the reference's Maggi example; use everyday Indian references of the same kind,
   like a chai tapri, a coffee stall, a nariyal pani wala, a lassi or jalebi stall, a pani puri
   thela, a dabba service, a kirana shop, a railway ticket counter, a society watchman's register
   or an auto stand. Pick one that maps onto the topic, keep it for the whole Reel, and do not
   reuse a scene from the last 7 Reels (history.json `story`). For a real-company case study, open on the
   viewer in that company's shoes ("Tum WhatsApp ke engineer ho, aur...") and keep the real facts.
2. **Hook = a moment Indians have lived, with the problem already in line 1** (changed 31 Dec,
   see "What the numbers say" below). Two shapes work:
   - the viewer stuck in an everyday frustration: "Tum railway counter pe ho, sab ek hi sawaal
     puchte hain." (Discord Reel, 47.1%)
   - a famous moment plus one real number: "2.5 crore log live, aur Hotstar girne wala tha."
     (Hotstar, 40.8%)
   Never open on a role-play premise with nothing wrong yet ("Tum ek chai tapri chalate ho, aur
   har cup fresh banate ho.", "Tum gully cricket captain ho..."), a date, a company history or a
   definition. The reference voice carries on from line 2.
3. **Lekin / Toh / Yeh hai.** Drive the middle with the chain: "Lekin ..." (the new problem),
   "Toh tum ..." (the fix, as the viewer's own action), "Yeh hai <term>." (the name, short line).
   Each fix should create the next problem. Use the chain at least three times.
4. **Name it last.** Show the idea in the story before naming the technical term. One term per
   beat. Never define a term with another term the viewer hasn't met.
5. **Short spoken lines.** 4-12 words per caption, one clause. Two captions can share a sentence
   with "aur" or a comma. No line reads like a written sentence.
6. **Grow the numbers.** Let the scale grow beat by beat, using only real numbers from the sources
   for real companies; inside a pure analogy, keep numbers plainly illustrative ("pachaas log").
7. **Plain Hinglish.** "tum"; Hindi grammar; English only for tech terms and common words. No
   "bhai", "dosto", hype ("insane", "crazy") or forced jokes. No fourth-wall aside that leaves
   the story.
8. **Ending.** One or two lines that say what the whole story was ("Har fix ki ek cost hai...")
   in the Reel's own words, then one short line that loops back to the opening scene or asks the
   viewer a question about their own work. Never end on a cliffhanger that the Reel doesn't pay
   off, and never invent a "Part 2" that isn't planned.
9. **Facts and privacy rules stay.** Real-company numbers and claims come from sources (RUNBOOK
   step 2). Fictional customers get common first names only. Pratham's own details never appear
   (RUNBOOK step 2b); the story's "tum" is the viewer, not Pratham.

## What the numbers say (Metricool, read 29 Dec, 3-second skip rate)

- Opened on a moment Indians know plus a number: Hotstar 2019 semi-final, 40.8%; WhatsApp,
  20 lakh connections, 49.0%.
- Opened on "Tum ek ___ chalate ho" (reference voice): chai tapri 58.4%, kirana UPI 62.9%,
  sabzi N+1 63.5%, dabba Cloudflare 63.3%. Average watch 6.5 to 8 s.
- Caveats: these four went out on one day (28 Dec) with an Ollama Reel (71.2%), the numbers were
  under a day old, and each Reel had about 100 to 160 viewers. The pattern is still consistent:
  the scene opener hides what the Reel is about and has nothing at stake in second one.
- Posted alone (read 31 Dec): gully cricket "Tum ... captain ho, practice mein khud player hatate
  ho" 60.2%; railway counter "Tum railway counter pe ho, sab ek hi sawaal puchte hain" 47.1%,
  9.6 s watched, 153 views. Same "Tum" voice, but the railway line puts the viewer in a queue
  every Indian has stood in and states the problem (the same question again and again) at once.

## Before and after (the 22 Dec WhatsApp Reel's opening)

Before:
- "Tumhara *WhatsApp*, *ek server*, 20 lakh connections ek saath."
- "2012 mein unke blog ne bataya: *2 million* se zyada connections, ek machine pe."
- "Aur humare side projects thode se traffic pe hi *haanf* jaate hain."

After (same facts, reference voice, chai tapri scene):
- "Tum ek *chai tapri* chalate ho, aur saare orders ek hi aadmi leta hai."
- "Tumhara *WhatsApp* bhi aisa hi tha: saare messages ek hi server pe."
- "Ek din *20 lakh* log ek saath online aa jaate hain."
- "Lekin 2012 mein *WhatsApp* ka ek server yahi sambhal raha tha."
- "Toh unhone naya server nahi liya. Pehle dekha, code *kahan* atak raha hai."
- "Saare processes ek hi *lock* ke liye line mein khade the."
- "Yeh hai *contention*."
