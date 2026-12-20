# 인스타 댓글 답장 도구

**[English README →](README.md)** · **[사례: Claude Code로 만든 과정 →](docs/case-study.ko.md)**

내 컴퓨터에서 돌아가는 작은 도구예요. 인스타 게시물에서 **내가 아직 답하지 않은 댓글**만 모아 보여 주고,
**내가 고른 사람에게만** 내가 쓴 문구로 **비공개 답장(DM)**과 **대댓**을 보내요.

자동으로 보내는 기능은 없어요. 항상 목록 → 체크 → 확인 화면 → 보내기를 거쳐요.

> 릴스 하나에 하루 만에 "어디예요?" 댓글이 50개 넘게 달려서 만든 도구예요.
> 첫날 실적: 21명에게 DM 22건·대댓 22건(실패 0건), 응답률 66%. 자세한 내용은 [사례](docs/case-study.ko.md), 최신 숫자는 [사용 실적](docs/results.md)에 있어요.

## 기능

| 기능 | 설명 |
|---|---|
| 미답변 댓글만 보기 | 이미 대댓을 단 댓글(인스타 앱에서 단 것 포함), 내 댓글, 이 도구로 보낸 댓글은 뺌 |
| 골라서 보내기 | 체크 → DM·대댓 문구 입력 → 확인 화면 → 보내기 |
| 비공개 답장(DM) | 인스타 공식 Private Reply (댓글 7일 이내, 댓글당 1번) |
| 대댓 | `{username}`을 쓰면 상대 아이디로 바뀜 |
| 순서 보장 | DM 먼저 → DM이 성공한 사람에게만 대댓 |
| 목록에서 숨기기 | 답할 필요 없는 댓글(스팸·잡담)을 체크해서 목록에서 숨김. 인스타 댓글은 그대로, 언제든 다시 보이기 |
| 템플릿 | 자주 쓰는 문구 저장 |
| 성과 | 누적 DM·대댓·사람·실패, 날짜별, **게시물별** 응답률·도구 처리 비율·남은 미답변·응답 시간(중앙값) |
| 안전장치 | 시험 모드(DRY_RUN) 기본값, 한 번에 최대 30명, 건마다 3초 간격, 같은 댓글에 두 번 안 보냄 |
| 언어 | 화면 한국어·영어 (`UI_LANGUAGE=ko` 또는 `en`) |

## 준비물

- 맥(macOS). 리눅스도 돼요. 윈도우는 `python app.py`로 직접 실행
- Python 3.9 이상
- 인스타 **프로페셔널 계정** (크리에이터 또는 비즈니스)
- 무료 Meta 개발자 앱 (아래 순서)

## 빠른 시작 (가짜 데이터, 토큰 없이)

1. 이 저장소를 내려받아요 (초록색 **Code** 버튼 → **Download ZIP**) → 압축 풀기
2. **`시작하기.command`** (또는 `start.command`)를 더블클릭해요.
   - "확인되지 않은 개발자" 경고가 뜨면 우클릭 → **열기**.
     또는 터미널에서 `xattr -dr com.apple.quarantine <폴더>`
   - 처음 한 번은 설치 때문에 1~2분 걸려요.
3. 브라우저에 `http://localhost:5050`이 열리고 **가짜 데이터 모드** 배지가 보여요.

`.env`에서 `UI_LANGUAGE=ko`로 바꾸고 다시 실행하면 화면이 한국어로 나와요. (기본값은 en)

## 내 인스타 연결하기

2026년 12월 기준, 새 Meta 앱은 **통합 로그인(Business Login)** 방식만 쓸 수 있어요.

1. <https://developers.facebook.com>에서 개발자 등록 → **앱 만들기**
   - 이용 사례: **Instagram에서 메시지 및 콘텐츠 관리**
2. 이용 사례 → Instagram API → **권한 및 기능**에서 추가:
   `instagram_business_basic`, `instagram_business_manage_comments`, `instagram_business_manage_messages`
3. 앱 역할 → 역할 → **사람 추가** → **Instagram 테스터** → 내 인스타 계정
   <https://www.instagram.com/accounts/manage_access/> → **테스터 초대**에서 수락
4. 이용 사례 → Instagram API → **API setup with Unified login**
   - **비즈니스 포트폴리오** 연결(없으면 새로 만들기). 인증은 나중에 해도 돼요.
   - 1단계: 템플릿으로 **구성 만들기**
   - 2단계: **계정 추가** → **토큰 생성** → *Instagram으로 계속하기*. 광고 계정은 비워 둬도 돼요.
5. `.env`를 텍스트 편집기로 열어서 넣기:
   ```
   INSTAGRAM_ACCESS_TOKEN=<토큰, EAA로 시작>
   INSTAGRAM_GRAPH_HOST=graph.facebook.com
   INSTAGRAM_USER_ID=<2단계에서 계정 옆에 나오는 숫자>
   ```
   **토큰은 채팅창에 붙여넣거나 GitHub에 올리지 마세요.** `.env`는 `.gitignore`에 들어 있어요.
6. 다시 실행하면 가짜 데이터 배지가 사라지고 내 게시물이 나와요.

이 토큰은 만료되지 않아요. 유출되면 바로 폐기하고 새로 발급하세요.
(예전 Instagram 로그인 토큰(`IGAA…`)이면 `INSTAGRAM_GRAPH_HOST=graph.instagram.com`, `INSTAGRAM_USER_ID`는 비워 두기.
그 토큰은 `refresh_token.py`로 60일씩 연장해요.)

## 처음 실제로 보낼 때

1. `DRY_RUN=true` 그대로 두고 댓글 목록이 맞는지 확인 (아무것도 안 나감)
2. `DRY_RUN=false`로 바꾸고 다시 실행 → 배지가 빨간 **실제 발송 모드**로 바뀜
3. 테스트 댓글 **1건**만 보내 보고 인스타에서 확인
4. 그다음 10명 정도씩 나눠서 보내기

팁: 같은 사람은 한 번만 체크하고, 이모지만 단 댓글은 상황을 보고, `{username}`을 넣어 문구가 똑같지 않게 하세요.

## 인스타 규칙

- 비공개 답장은 댓글이 달린 지 **7일 이내**, **댓글당 1번**만 가능해요.
- 대댓은 최상위 댓글에만 달 수 있어요.
- 원치 않는 자동 메시지는 계정 제한을 받을 수 있어요. 이 도구는 사람이 직접 고르고, 한 번에 보내는 수를 제한하고,
  건마다 쉬어요. 사용 책임은 사용자에게 있고 [Meta 플랫폼 약관](https://developers.facebook.com/terms/)을 따라야 해요.

## 설정 (`.env`)

| 키 | 뜻 |
|---|---|
| `INSTAGRAM_ACCESS_TOKEN` | 토큰. 비우면 가짜 데이터 |
| `INSTAGRAM_GRAPH_HOST` | `graph.facebook.com`(EAA 토큰) 또는 `graph.instagram.com`(IGAA 토큰) |
| `INSTAGRAM_USER_ID` | 인스타 프로페셔널 계정 ID (graph.facebook.com일 때 필요) |
| `UI_LANGUAGE` | `ko` 또는 `en` |
| `TIMEZONE` | 예: `Asia/Seoul`. 비우면 컴퓨터 시간대 |
| `DRY_RUN` | `true` = 안 보냄, `false` = 실제 발송 |
| `MAX_PER_RUN` / `SEND_DELAY_SEC` | 한 번에 최대 인원 / 건마다 쉬는 시간(초) |
| `PORT` | 포트 (기본 5050) |

## 파일

```
start.command / 시작하기.command   더블클릭 실행
app.py               화면과 발송 흐름 (Flask)
instagram_api.py     Meta Graph API 연결 + 가짜 데이터
store.py             발송 기록, 성과 계산, 템플릿
i18n.py              화면 문구 (영어/한국어)
templates/           화면 HTML
data/templates.example.json   예시 문구
data/hidden.json     숨긴 댓글 목록 (GitHub에 안 올라감)
data/sent_log.json   내 발송 기록 (첫 발송 때 생김, GitHub에 안 올라감)
docs/                사례 문서
```

## Claude Code로 만들었어요

설정, 문제 해결, 기능 추가 대부분을 [Claude Code](https://claude.com/claude-code)와 함께 했어요.
`CLAUDE.md`에는 이 폴더에서 Claude Code가 지킬 규칙(자동 발송 금지, 시험 모드 기본값, 토큰은 `.env`에만)이 있어요.

## 라이선스

[MIT](LICENSE)
