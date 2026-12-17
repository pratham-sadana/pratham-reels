# LinkedIn auto-posting: one-time setup (about 15 minutes)

Free. Posts go to **your own profile** through LinkedIn's official API. You do every step
here yourself; nobody else ever sees your token. Steps 1-3 are easiest on a laptop.

## 1. A LinkedIn Page (only if you don't have one)

LinkedIn only lets you create a developer app that is linked to a LinkedIn Page
([LinkedIn quick start](https://learn.microsoft.com/en-us/linkedin/marketing/quick-start)).
The app still posts to **your personal profile**, not the Page. If you already admin a Page,
use it. If not, make a simple free one from LinkedIn's "For Business" menu (Create a Company Page),
for example named after your brand.

## 2. Create the developer app

1. Open the LinkedIn Developer Portal (linkedin.com/developers) and choose **Create app**.
2. Give it a name (e.g. "pratham daily posts"), pick your LinkedIn Page, add a logo, and accept
   LinkedIn's API terms. (Those terms are yours to accept.)
3. If the app's Settings tab asks you to verify it with the Page, follow that link while signed in
   as the Page admin.

## 3. Add the two products

In the app's **Products** tab, request access to:
- **Share on LinkedIn** (gives `w_member_social`, the permission to post as you)
- **Sign In with LinkedIn using OpenID Connect** (gives `openid` and `profile`, so the script can find your member id)

Both are self-serve; they usually show as added within a minute.

## 4. Make an access token (repeat every 60 days)

LinkedIn tokens last 60 days and normal apps don't get refresh tokens
([LinkedIn docs](https://learn.microsoft.com/en-us/linkedin/shared/authentication/authorization-code-flow)).

1. Open the [OAuth Token Generator](https://www.linkedin.com/developers/tools/oauth/token-generator).
2. Pick your app, tick **openid**, **profile** and **w_member_social**, and request the token.
3. Allow the app when LinkedIn asks, then press **Copy token**. Don't paste it anywhere except step 5.

## 5. Put the token in GitHub

On github.com (works in a phone browser): repo **pratham-reels** → **Settings** →
**Secrets and variables** → **Actions**.

- **Secrets** tab → **New repository secret**: name `LINKEDIN_ACCESS_TOKEN`, value = the token.
- **Variables** tab → **New repository variable**: name `LINKEDIN_TOKEN_DATE`, value = today's date
  as `YYYY-MM-DD`. From day 53 the daily run shows a warning so you remember to renew.

When you renew, update both: paste the new token over the old secret and change the date.

## 6. Test without posting

Repo → **Actions** → **LinkedIn daily post** → **Run workflow**, tick **dry_run**, run it.
A green run means GitHub can read the queue. (A dry run never calls LinkedIn.)

## How you'll know something broke

- **Token expired or wrong:** the run fails with a red X saying so, and GitHub emails you.
  Do steps 4 and 5 again, then re-run the failed run the same day (it posts that day's post).
- **Nothing queued for the day:** the run stays green with a warning and posts nothing.
- **API version retired** (LinkedIn keeps each monthly version for about a year): the run fails
  saying so. Add a repository variable `LINKEDIN_VERSION` with a newer `YYYYMM` value.

Optional: if you'd rather not let the script look up your member id, add a secret
`LINKEDIN_PERSON_URN` like `urn:li:person:<id>`. You don't need it.
