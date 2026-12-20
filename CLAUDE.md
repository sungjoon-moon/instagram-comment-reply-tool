# CLAUDE.md — Instagram Comment Reply Tool

Rules for Claude Code in this folder. / 이 폴더에서 Claude Code가 지킬 규칙.

## What it does
A local-only Flask app. It lists comments on the user's Instagram posts that the user hasn't replied to,
and — only for people the user ticks — sends a private reply DM (`POST /{ig-user-id}/messages`, `recipient.comment_id`)
and a public reply (`POST /{ig-comment-id}/replies`) with text the user wrote.
Default: Business Login (unified login) system user token (EAA…, no expiry) on graph.facebook.com,
using `INSTAGRAM_USER_ID` instead of `/me`. `INSTAGRAM_GRAPH_HOST=graph.instagram.com` supports Instagram Login tokens (IGAA…).

## Must follow / 꼭 지킬 것
- Never add automatic sending. Always: list → tick → review screen → Send. / 자동 발송 기능을 넣지 않는다.
- `DRY_RUN` defaults to true. Only the user switches it to false in `.env`. / 실제 발송 전환은 사용자가 직접.
- Tokens live only in `.env`. Never ask for, print, or commit them. Never commit `data/sent_log.json` (commenters' usernames).
  / 토큰은 .env에만. 채팅에 요구·출력·커밋 금지. 발송 기록도 커밋 금지.
- Keep `MAX_PER_RUN` and `SEND_DELAY_SEC` limits. / 한 번 최대 인원과 발송 간격 유지.
- Check Meta's current official docs before changing endpoints, fields, or API versions. / 엔드포인트 변경 전 공식 문서 확인.
- All screen text goes through `i18n.py` (`T("key")`), with both `ko` and `en`. / 화면 문구는 i18n.py에 한국어·영어 둘 다.

## Run / 실행
`./start.command` (creates venv, installs, opens http://localhost:5050). No token → demo data.
To test without touching the user's `.env`: `INSTAGRAM_ACCESS_TOKEN= UI_LANGUAGE=en PORT=5051 ./.venv/bin/python app.py`

## Known facts (checked 2026-12-20)
- New Meta apps can't use the "Instagram Login" setup; unified login needs a business portfolio and a login configuration.
- Private reply DMs work in development mode (no App Review) for the app owner's account.
- graph.facebook.com comment responses include `username` and `from`.
- Liking comments (`POST /{ig-user-id}/likes`) is documented for Instagram API with Facebook Login only.

## Usage results / 실적 갱신
When the user asks to update the results: run `./.venv/bin/python update_results.py` (read-only),
show the new numbers, scan the diff for account names, captions, links or usernames, then commit `docs/results.md` and push if they agree.
"실적 업데이트" 요청 시: 위 스크립트 실행 → 숫자 보여주기 → 계정·게시물·아이디가 없는지 확인 → 승인 후 커밋·푸시.

## Ideas
Keyword filter, multiple posts at once, unanswered-count alerts, DM link tracking.
