# Instagram comment reply + DM tool — a human-in-the-loop tool built with Claude Code

**[한국어 →](case-study.ko.md)** · **[Tool README →](../README.md)**

> Written: 2026-12-20
> Author: a YouTube / Instagram travel creator (account kept private)
> Tools: Claude Code (Code tab in the Claude desktop app), Python, Flask, Meta Instagram API

---

## 1. Summary

A Reel got dozens of "Where is this?" comments. Answering each with a DM plus a reply by hand was replaced with
a four-step flow (**list → tick → review → send**) in a local tool built together with Claude Code.
Connected to the real account, on day one it sent **22 DMs and 22 replies to 21 people (0 failures)**
and raised the post's answer rate to **66%**.

---

## 2. The problem

- A Reel introducing a travel spot got 50+ comments in a day, mostly "Where is this?" or "I'm curious".
- For each one I had to (1) DM the place details and (2) reply "I sent you a DM" under the comment, by hand.
- It was easy to lose track of who had been answered, and I kept copy-pasting the same text.

## 3. What I built

**A local web tool** (runs only on my laptop at `http://localhost:5050`)

| Feature | Description |
|---|---|
| Unanswered comments only | Hides comments I already replied to, my own comments, and ones answered with the tool |
| Pick and send | Tick people → write DM and reply → review → send |
| Private reply (DM) | Instagram's official Private Replies (comment under 7 days old, one per comment) |
| Public reply | `{username}` is replaced with each person's username |
| Safe order | DM first, reply only if the DM succeeded (so "I sent you a DM" is never false) |
| Hide from list | Leave comments that need no answer out of the list and the numbers (Instagram unchanged) |
| Templates | Saved messages (e.g. "Location question", "Full video") |
| Send log | Never sends twice to the same comment |
| Totals | DMs, replies, people answered, failures, and sends by day on the home screen |
| Results by post | Comments, answer rate, share handled by the tool, still unanswered, median response time — from live Instagram data |
| Safety | Dry run by default, max 30 people per run, 3 s between sends, demo data when there's no token |
| Languages | English / Korean screens (`UI_LANGUAGE` in `.env`) |

**Deliberately left out: fully automatic sending.**
Nothing goes out unless a person picks it and confirms it. This lowers the risk of being flagged as spam
and lets a human skip cases like emoji-only comments or people already messaged by hand.
So this is **human-in-the-loop semi-automation**, not full automation.

## 4. Tech stack

```
├── start.command        double-click to run (creates venv, installs, opens browser)
├── app.py               screens and send flow (Flask)
├── i18n.py              screen text (Korean / English)
├── instagram_api.py     Meta Graph API client + demo data
├── store.py             send log, results, templates
├── templates/           HTML screens (list, review, result, results by post)
├── data/templates.example.json  example messages
└── .env                 token and settings (never committed)
```

- Python 3, Flask, requests, python-dotenv
- Meta Graph API (`graph.facebook.com`, v23.0)
  - Posts: `GET /{ig-user-id}/media`
  - Comments with replies: `GET /{media-id}/comments` (paginated)
  - Private reply: `POST /{ig-user-id}/messages` with `recipient.comment_id`
  - Public reply: `POST /{ig-comment-id}/replies`
- Auth: Meta Business Login (unified login) system user token, no expiry
- Security: token only in `.env`; `.gitignore` keeps `.env` and the send log (which holds commenters' usernames) out of git

## 5. How the work was split with Claude Code

| Step | What I did | What Claude Code did |
|---|---|---|
| 1. Install | Provided the zip, asked to run it | Unzipped, removed the download quarantine flag, read all code before running (local only? no auto-send?), checked the screen in a browser |
| 2. Meta developer setup | Logged in; approved each important step (terms, creating the app) | Drove the in-app browser: developer registration → app → 3 permissions → Instagram tester → business portfolio → login configuration |
| 3. Token | Logged in to Instagram, copied the token into `.env` | Did not type passwords or tokens; handed those steps to me |
| 4. Diagnosis | — | Wrote a test script that never prints the token, found the cause |
| 5. Code fix | Approved the change | Checked Meta's official docs, rewrote the API client, updated settings and docs, verified with real data |
| 6. Live send | Turned off dry run, sent 1 test, then the rest | Confirmed DM + reply success from the send log |
| 7. Feature check | Asked whether comments can be liked | Researched the docs: not possible with this login type; listed what it would take |
| 8. Measuring | Asked for totals, per-post numbers, "meaningful numbers" | Added totals, by-day stats, per-post answer rate and response time |
| 9. Open-sourcing | Asked to let others download it, with English | Removed account-specific values, added English/Korean screens and READMEs, MIT license, public repo |
| 11. Hide | Wanted to remove some comments from the list | Added hide / show again; hidden comments are left out of the answer rate |
| 10. Ongoing results | Asked to keep the account anonymous but keep the numbers updated | Anonymized the case study, added `update_results.py` that writes anonymous totals |

## 6. Problems and fixes

**1) Meta policy change: the old setup was gone**
- The first version targeted "Instagram Login" (`graph.instagram.com`).
- New Meta apps can't use it anymore; only **unified login** is offered, which first needs a business portfolio
  and a login configuration.
- Fix: create the portfolio → create the configuration → generate the token.

**2) The token was valid but the tool couldn't connect**
- Diagnosis with the new `EAA…` token:
  - `graph.instagram.com`: "Cannot parse access token"
  - `graph.facebook.com`: account, posts and comments all fine
- Cause: the host and call style (`/me` or not) depend on the token type.
- Fix: made the host a setting and used the Instagram account ID instead of `/me`.
  The old style still works by changing one line.

**3) Would DMs work in development mode?**
- The docs didn't make it clear whether private replies work without App Review.
- Fix: sent to one test comment only → DM and reply both succeeded → then sent the rest.

**4) A settings file got overwritten**
- Saving `.env` from an editor that still had the old version open removed two new lines.
- Fix: settings were checked before restarting, the lines were restored, and the token line was left untouched.

## 7. Results

**Day one (2026-12-20, one Reel about a place)**

> The latest totals are kept up to date in [Usage results (results.md)](results.md). Below is the day-one snapshot.

| Metric | Value |
|---|---|
| DMs / replies sent with the tool | **22 / 22** (0 failures) |
| People answered | **21** |
| Comments by other people | 53 |
| Answer rate (answered / comments) | **66%** (35) |
| Share of answers done with the tool | **63%** (22; the other 13 by hand in the app) |
| Still unanswered | 18 |
| Median response time (comment → sent with tool) | **5.0 hours** |

- Before the tool: 13 answered, 40 unanswered → after: 35 answered, 18 unanswered.
- Private-reply DMs work in development mode without App Review.
- Workflow: open DM, paste, go back, reply — per comment — became ticking several people and pressing two buttons.
- Limits: DMs sent by hand in the app aren't detected. Whether DM recipients watched the YouTube video isn't measured.

## 8. Safety and policy

- **No auto-send**: a person ticks and confirms every send.
- **Dry run by default**.
- **Anti-spam**: max 30 per run, 3 s between sends, never twice to one comment.
- **Instagram rules**: DMs only within 7 days and once per comment, shown on screen before sending.
- **Secrets**: token only in `.env`; Claude Code tested the connection without printing it.
- **Privacy**: the send log with commenters' usernames is never committed.
- **Cost**: free (Meta developer account, Graph API, runs locally).

## 9. Lessons

1. **With external APIs, test before trusting the docs.** The same feature has different hosts and token formats
   per login type, and policies change. A small diagnostic script found the cause fast.
2. **Split the work between AI and me.** Claude Code drove screens, read docs and changed code.
   I did or approved logins, terms, token handling and the real Send button.
3. **Start small, then widen.** Demo data → real data in dry run → one live send → batches.
   That avoided irreversible DM mistakes.
4. **Measure what you build.** Send counts alone say little, so the tool shows answer rate, remaining unanswered
   and response time — how much work went away and how much faster it got.
5. **Choose the scope of automation on purpose.** A human final check is better for account safety and reply quality.

## 10. Next

- [ ] Rotate the token periodically (it never expires)
- [ ] Liking comments: the official API is for "Facebook Login + connected Facebook Page" only — revisit if a Page is connected
- [ ] Keep updating the numbers with `update_results.py`
- [ ] Add tracking parameters to the YouTube link in DMs to measure DM → video traffic
- [ ] Keyword filter ("where", "location"), multiple posts at once, unanswered-count alerts
