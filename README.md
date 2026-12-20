# Instagram Comment Reply Tool

**[한국어 설명서 →](README.ko.md)** · **[Case study: how I built it with Claude Code →](docs/case-study.md)**

A small tool that runs on your own computer. It shows the comments on your Instagram posts that
**you haven't answered yet**, and sends a **private reply (DM)** and a **public reply** only to the
people **you pick**, with the text **you write**.

There is no automatic sending. Every send goes through: list → you tick people → review screen → Send.

> Built by a creator for a real problem: a Reel got 50+ "Where is this?" comments in one day.
> First day of use: 22 DMs + 22 replies to 21 people, 0 failures, answer rate up to 66%.
> See the [case study](docs/case-study.md) and the [latest usage results](docs/results.md).

## Features

| Feature | What it does |
|---|---|
| Unanswered comments only | Hides comments you already replied to (also in the app), your own comments, and ones you answered with this tool |
| Pick and send | Tick people → write DM and reply text → review → send |
| Private reply (DM) | Instagram's official Private Replies (comment must be under 7 days old, one DM per comment) |
| Public reply | Replies under the comment. `{username}` becomes each person's username |
| Safe order | DM first, then reply only if the DM worked (so "I sent you a DM" is never false) |
| Hide from list | Tick comments you don't need to answer (spam, chit-chat) → hide them from the list. Instagram isn't changed; undo any time |
| Templates | Save messages you use often |
| Results | Total DMs/replies/people/failures, by day, and **per post**: answer rate, handled by tool, still unanswered, median response time |
| Safety | Dry run by default, max 30 people per run, 3 seconds between sends, never sends twice to the same comment |
| Languages | English and Korean screens (`UI_LANGUAGE=en` or `ko`) |

## Requirements

- macOS (Linux works too; on Windows run `python app.py` yourself)
- Python 3.9+
- An Instagram **professional account** (Creator or Business)
- A free Meta developer app (steps below)

## Quick start (demo data, no token needed)

1. Download this repository (green **Code** button → **Download ZIP**) and unzip it.
2. Double-click **`start.command`**.
   - If macOS warns about an unidentified developer: right-click → **Open**.
     Or in Terminal: `xattr -dr com.apple.quarantine <folder>`
   - First run installs packages (1–2 minutes).
3. Your browser opens `http://localhost:5050` with a **Demo data** badge.

Change `UI_LANGUAGE=en` / `ko` in `.env` and restart to switch languages.

## Connect your Instagram account

New Meta apps (as of December 2026) must use **Business Login (unified login)**. The old
"Instagram Login" setup is no longer offered for new apps.

1. Go to <https://developers.facebook.com>, register as a developer, and **Create app**.
   - Use case: **Manage messaging & content on Instagram**.
2. Use cases → Instagram API → **Permissions and features**: add
   `instagram_business_basic`, `instagram_business_manage_comments`, `instagram_business_manage_messages`.
3. App roles → Roles → **Add people** → **Instagram Tester** → your Instagram account.
   Accept the invite at <https://www.instagram.com/accounts/manage_access/> → *Tester invites*.
4. Use cases → Instagram API → **API setup with Unified login**:
   - Connect (or create) a **business portfolio**. Verification can wait.
   - Step 1: **Create configuration** from the template.
   - Step 2: **Add account** → **Generate token** → *Continue with Instagram*.
     You can leave *Ad accounts* empty.
5. Open `.env` in a text editor and fill in:
   ```
   INSTAGRAM_ACCESS_TOKEN=<your token, starts with EAA>
   INSTAGRAM_GRAPH_HOST=graph.facebook.com
   INSTAGRAM_USER_ID=<the number shown next to your account in step 2>
   ```
   **Never paste your token into a chat or commit it.** `.env` is in `.gitignore`.
6. Restart (`start.command`). The demo badge disappears and your real posts appear.

This token does not expire. If it ever leaks, revoke it and generate a new one.
(If you have an older Instagram Login token starting with `IGAA`, set
`INSTAGRAM_GRAPH_HOST=graph.instagram.com` and leave `INSTAGRAM_USER_ID` empty.
`refresh_token.py` extends that kind of token.)

## First real send

1. Keep `DRY_RUN=true` and check that the comment list looks right. Nothing is sent.
2. Set `DRY_RUN=false`, restart. The badge turns red: **LIVE**.
3. Send to **one** test comment first (a friend's or your second account). Check Instagram.
4. Then send in small batches (about 10).

Tips: tick each person only once, skip emoji-only comments if your DM is an answer to a question,
and use `{username}` so messages are not all identical.

## Instagram rules this tool follows

- A private reply is possible only within **7 days** of the comment, and only **once per comment**.
- Public replies work only on top-level comments.
- Automated, unsolicited messaging can get an account limited. This tool keeps a human in the loop,
  caps each run, and waits between sends. You are responsible for how you use it and for following
  [Meta's Platform Terms](https://developers.facebook.com/terms/).

## Settings (`.env`)

| Key | Meaning |
|---|---|
| `INSTAGRAM_ACCESS_TOKEN` | Your token. Empty = demo data |
| `INSTAGRAM_GRAPH_HOST` | `graph.facebook.com` (EAA token) or `graph.instagram.com` (IGAA token) |
| `INSTAGRAM_USER_ID` | Your Instagram professional account ID (needed for graph.facebook.com) |
| `UI_LANGUAGE` | `en` or `ko` |
| `TIMEZONE` | e.g. `Asia/Seoul`. Empty = your computer's time zone |
| `DRY_RUN` | `true` = send nothing, `false` = really send |
| `MAX_PER_RUN` / `SEND_DELAY_SEC` | Max people per run / seconds between sends |
| `PORT` | Local port (default 5050) |

## Files

```
start.command        double-click to run (시작하기.command does the same)
app.py               screens and send flow (Flask)
instagram_api.py     Meta Graph API client + demo data
store.py             send log, results, templates
i18n.py              English / Korean screen text
templates/           HTML screens
data/templates.example.json   example message templates
data/hidden.json     comments you hid (not committed)
data/sent_log.json   your send log (created on first send, not committed)
docs/                case study
```

API endpoints used (Meta Graph API v23.0):
`GET /{ig-user-id}/media`, `GET /{media-id}/comments`, `POST /{ig-comment-id}/replies`,
`POST /{ig-user-id}/messages` with `recipient.comment_id`
([Private Replies docs](https://developers.facebook.com/docs/instagram-platform/private-replies)).

## Built with Claude Code

Most of the setup, debugging, and features were done together with [Claude Code](https://claude.com/claude-code).
`CLAUDE.md` holds the rules Claude Code follows in this folder (no auto-send, dry run by default, tokens only in `.env`).

## License

[MIT](LICENSE)
