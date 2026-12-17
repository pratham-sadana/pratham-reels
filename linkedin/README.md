# LinkedIn daily post

One text post a day to Pratham's personal LinkedIn profile, free, through LinkedIn's
Posts API. Separate from the Instagram Reel pipeline; nothing here touches it.

```
linkedin/queue/<YYYY-MM-DD>.md    # tomorrow's (or today's) post, written in advance
linkedin/posted/<YYYY-MM-DD>.md   # moved here after it goes live
linkedin/history.json             # date, LinkedIn post id, first line
linkedin/post.py                  # the poster (Python standard library only)
.github/workflows/linkedin-daily.yml   # runs it at 8:30 AM IST every day
```

One-time setup for Pratham: [SETUP.md](SETUP.md).

## How a day works

1. Something (the daily routine, or Pratham) commits `linkedin/queue/<date>.md` to `main`
   before 8:30 AM IST on that date.
2. The workflow posts it, moves it to `posted/`, adds a line to `history.json` and pushes.
3. No file for today: nothing is posted, the run shows a warning. Already in `posted/`: skipped.

Check a post locally without posting: `python3 linkedin/post.py --date <date> --dry-run`.

## Writing a queue file

- The whole file is the post, as plain text. Blank lines are kept. Up to 3000 characters.
- Write it fresh; don't adapt the day's Reel (Pratham's choice). English.
- Hashtags go at the end like `#SystemDesign`; the script turns them into real LinkedIn hashtags.
  Every other special character ( ) [ ] { } @ * _ ~ < > | is escaped for you, so write normally.
  `@` mentions don't tag anyone.
- Posts go live with no review, under his name. Follow [NO_SLOP.md](../NO_SLOP.md), and follow
  the privacy rule in [RUNBOOK.md](../RUNBOOK.md) step 2b until Pratham sets a separate rule for
  LinkedIn. The script refuses posts with an email address or phone number.
- Facts and numbers need a source, the same as the Reels (RUNBOOK step 2).
