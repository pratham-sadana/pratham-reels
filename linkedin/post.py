#!/usr/bin/env python3
"""Post today's queued LinkedIn post to Pratham's own profile (LinkedIn Posts API).

Standard library only. Run by .github/workflows/linkedin-daily.yml.

  python3 linkedin/post.py                 # post today's file (date in Asia/Kolkata)
  python3 linkedin/post.py --date 2026-12-18
  python3 linkedin/post.py --dry-run       # check the file and print the request, post nothing

Reads linkedin/queue/<YYYY-MM-DD>.md (the whole file is the post text, plain text).
On success the file moves to linkedin/posted/<date>.md and a line is added to
linkedin/history.json. Skips (exit 0) when nothing is queued or the date is already posted.
Fails (exit 1) on an expired or invalid token so the GitHub run turns red and GitHub emails him.

Env:
  LINKEDIN_ACCESS_TOKEN  required (GitHub secret). Scopes: openid, profile, w_member_social.
  LINKEDIN_PERSON_URN    optional, e.g. urn:li:person:abc123. If unset, read from /v2/userinfo.
  LINKEDIN_VERSION       optional, YYYYMM. Default below.
  LINKEDIN_TOKEN_DATE    optional, YYYY-MM-DD the token was made; warns when it nears 60 days.
"""
import argparse, datetime as dt, json, os, re, sys, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
QUEUE, POSTED, HISTORY = ROOT / "queue", ROOT / "posted", ROOT / "history.json"
API = "https://api.linkedin.com"
DEFAULT_VERSION = "202611"   # LinkedIn keeps each monthly version for about a year; bump when it is retired.
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
MAX_CHARS = 3000             # LinkedIn's limit for post text

# Never post contact details. (The Reels privacy rule in RUNBOOK.md 2b is stricter; see linkedin/README.md.)
PRIVACY_RULES = [
    (r"[\w.+-]+@[\w-]+\.[\w.]+", "an email address"),
    (r"(?:\+91[\s-]?)?\b[6-9]\d{9}\b", "a phone number"),
]
RESERVED = set("\\|{}@[]()<>#*_~")   # LinkedIn "little text" reserved characters


def notice(level, msg):
    """Print a GitHub Actions annotation (shows on the run page) and a plain line."""
    print(f"::{level}::{msg}" if os.environ.get("GITHUB_ACTIONS") else f"{level.upper()}: {msg}")


def fail(msg):
    notice("error", msg)
    sys.exit(1)


def to_little_text(text):
    """Escape reserved characters; turn #Word into a real LinkedIn hashtag."""
    out, i = [], 0
    while i < len(text):
        m = re.match(r"#(\w+)", text[i:])
        if m and (i == 0 or not text[i - 1].isalnum()):
            tag = "".join("\\" + c if c in RESERVED else c for c in m.group(1))
            out.append("{hashtag|\\#|" + tag + "}")
            i += len(m.group(0))
            continue
        c = text[i]
        out.append("\\" + c if c in RESERVED else c)
        i += 1
    return "".join(out)


def check_text(text):
    errs = []
    if not text.strip():
        errs.append("the post is empty")
    if len(text) > MAX_CHARS:
        errs.append(f"the post is {len(text)} characters; LinkedIn allows {MAX_CHARS}")
    for pat, what in PRIVACY_RULES:
        if re.search(pat, text):
            errs.append(f"the post contains {what}; personal contact details never go in a post")
    return errs


def call(method, path, token, version, body=None):
    req = urllib.request.Request(API + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("X-Restli-Protocol-Version", "2.0.0")
    req.add_header("Linkedin-Version", version)
    if body is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, dict(r.headers), r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode(errors="replace")


def explain(status, body, what):
    if status == 401:
        fail(f"{what}: LinkedIn says the access token is expired or invalid (401). "
             "Make a new token and update the LINKEDIN_ACCESS_TOKEN secret (linkedin/SETUP.md, step 4).")
    if status == 403:
        fail(f"{what}: LinkedIn refused (403). The token is probably missing a scope "
             f"(needs openid, profile, w_member_social). Details: {body[:300]}")
    if status == 426 or (status == 400 and "version" in body.lower()):
        fail(f"{what}: LinkedIn rejected the API version {status}. Set a newer LINKEDIN_VERSION. {body[:300]}")
    fail(f"{what}: LinkedIn answered {status}: {body[:500]}")


def person_urn(token, version):
    urn = os.environ.get("LINKEDIN_PERSON_URN", "").strip()
    if urn:
        if not urn.startswith("urn:li:person:"):
            fail("LINKEDIN_PERSON_URN must look like urn:li:person:<id>")
        return urn
    status, _, body = call("GET", "/v2/userinfo", token, version)
    if status != 200:
        explain(status, body, "Reading your LinkedIn id")
    sub = json.loads(body).get("sub")
    if not sub:
        fail("LinkedIn's userinfo answer had no member id ('sub').")
    return f"urn:li:person:{sub}"


def token_age_warning():
    made = os.environ.get("LINKEDIN_TOKEN_DATE", "").strip()
    if not made:
        return
    try:
        age = (dt.datetime.now(IST).date() - dt.date.fromisoformat(made)).days
    except ValueError:
        notice("warning", f"LINKEDIN_TOKEN_DATE {made!r} is not YYYY-MM-DD")
        return
    if age >= 53:
        notice("warning", f"The LinkedIn token is {age} days old and stops working at 60. "
                          "Renew it soon (linkedin/SETUP.md, step 4).")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="YYYY-MM-DD (default: today in Asia/Kolkata)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    date = a.date or dt.datetime.now(IST).date().isoformat()
    src, dst = QUEUE / f"{date}.md", POSTED / f"{date}.md"

    if dst.exists():
        print(f"Already posted for {date}; nothing to do.")
        return
    if not src.exists():
        notice("warning", f"No LinkedIn post queued for {date} (linkedin/queue/{date}.md); skipping today.")
        return

    text = src.read_text(encoding="utf-8").strip()
    errs = check_text(text)
    if errs:
        fail(f"linkedin/queue/{date}.md was not posted: " + "; ".join(errs))

    body = {
        "author": None,
        "commentary": to_little_text(text),
        "visibility": "PUBLIC",
        "distribution": {"feedDistribution": "MAIN_FEED", "targetEntities": [],
                         "thirdPartyDistributionChannels": []},
        "lifecycleState": "PUBLISHED",
        "isReshareDisabledByAuthor": False,
    }
    if a.dry_run:
        body["author"] = os.environ.get("LINKEDIN_PERSON_URN") or "urn:li:person:<from userinfo>"
        print("DRY RUN, nothing posted. Request body:")
        print(json.dumps(body, ensure_ascii=False, indent=2))
        return

    token = os.environ.get("LINKEDIN_ACCESS_TOKEN", "").strip()
    if not token:
        fail("LINKEDIN_ACCESS_TOKEN is not set. Add it as a GitHub secret (linkedin/SETUP.md, step 5).")
    version = os.environ.get("LINKEDIN_VERSION", "").strip() or DEFAULT_VERSION
    token_age_warning()

    body["author"] = person_urn(token, version)
    status, headers, resp = call("POST", "/rest/posts", token, version, body)
    if status != 201:
        explain(status, resp, "Posting to LinkedIn")
    post_id = next((v for k, v in headers.items() if k.lower() == "x-restli-id"), "")

    POSTED.mkdir(exist_ok=True)
    src.rename(dst)
    hist = json.loads(HISTORY.read_text()) if HISTORY.exists() else []
    hist.append({"date": date, "post_id": post_id, "first_line": text.splitlines()[0][:120]})
    HISTORY.write_text(json.dumps(hist, ensure_ascii=False, indent=4) + "\n")
    print(f"Posted {date} to LinkedIn: {post_id}")


if __name__ == "__main__":
    main()
