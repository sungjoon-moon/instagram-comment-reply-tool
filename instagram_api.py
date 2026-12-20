"""Instagram API client (Meta Graph API) + demo data.

- INSTAGRAM_GRAPH_HOST=graph.facebook.com (default): Business Login / unified login token (EAA...),
  calls use INSTAGRAM_USER_ID (your Instagram professional account ID) instead of /me.
- INSTAGRAM_GRAPH_HOST=graph.instagram.com: Instagram Login token (IGAA...), uses /me.
- No token → demo data (MockInstagram).

인스타그램 API 연결.

두 가지 방식을 지원합니다 (.env의 INSTAGRAM_GRAPH_HOST로 선택):
- graph.facebook.com (기본값): 통합 로그인(Business Login) 토큰, EAA...로 시작.
  /me 대신 INSTAGRAM_USER_ID(인스타 프로페셔널 계정 ID)로 게시물·댓글·DM을 부른다.
- graph.instagram.com: Instagram 로그인 토큰, IGAA...로 시작. /me 사용.

토큰이 없으면 MockInstagram(가짜 데이터)을 씁니다.
엔드포인트 근거 (2026-12-20 확인):
- 비공개 답장: POST /{IG_ID}/messages, recipient.comment_id (댓글 7일 이내, 댓글당 1회)
  https://developers.facebook.com/docs/instagram-platform/private-replies
- 대댓: POST /{ig-comment-id}/replies, message
  https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-comment/replies
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

import requests

from i18n import T


class InstagramError(Exception):
    pass


def _parse_ts(ts: str) -> datetime:
    # 예: 2026-12-19T05:28:11+0000
    return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%S%z")


class InstagramAPI:
    def __init__(self, token: str, api_version: str = "v23.0",
                 host: str = "graph.facebook.com", ig_user_id: str = ""):
        self.token = token
        self.host = host
        self.base = f"https://{host}/{api_version}"
        self.ig_user_id = ig_user_id.strip()
        if self.host != "graph.instagram.com" and not self.ig_user_id:
            raise InstagramError("Set INSTAGRAM_USER_ID in .env / .env에 INSTAGRAM_USER_ID(인스타 계정 ID)를 넣어 주세요.")
        self._me = None

    @property
    def _account(self) -> str:
        """게시물 목록·DM에 쓰는 계정 경로. graph.instagram.com이면 /me."""
        return f"/{self.ig_user_id}" if self.ig_user_id else "/me"

    # ---------- 공통 ----------
    def _get(self, path_or_url: str, params: dict | None = None) -> dict:
        url = path_or_url if path_or_url.startswith("http") else f"{self.base}{path_or_url}"
        p = dict(params or {})
        if "access_token=" not in url:
            p["access_token"] = self.token
        r = requests.get(url, params=p, timeout=30)
        return self._check(r)

    def _post(self, path: str, data: dict | None = None, json: dict | None = None) -> dict:
        r = requests.post(
            f"{self.base}{path}",
            data=data,
            json=json,
            headers={"Authorization": f"Bearer {self.token}"},
            timeout=30,
        )
        return self._check(r)

    @staticmethod
    def _check(r: requests.Response) -> dict:
        try:
            body = r.json()
        except ValueError:
            raise InstagramError(f"HTTP {r.status_code}: {r.text[:200]}")
        if r.status_code >= 400 or "error" in body:
            err = body.get("error", {})
            msg = err.get("message", r.text[:200])
            code = err.get("code")
            raise InstagramError(f"{msg} (code {code})" if code else msg)
        return body

    def _paged(self, path: str, params: dict, max_items: int = 500) -> list[dict]:
        items: list[dict] = []
        body = self._get(path, params)
        while True:
            items.extend(body.get("data", []))
            nxt = body.get("paging", {}).get("next")
            if not nxt or len(items) >= max_items:
                break
            body = self._get(nxt)
        return items[:max_items]

    # ---------- 읽기 ----------
    def me(self) -> dict:
        if self._me is None:
            if self.ig_user_id:
                body = self._get(self._account, {"fields": "id,username"})
                self._me = {"user_id": body.get("id", self.ig_user_id), "username": body.get("username", "")}
            else:
                self._me = self._get("/me", {"fields": "user_id,username"})
        return self._me

    def list_media(self, limit: int = 25) -> list[dict]:
        body = self._get(
            f"{self._account}/media",
            {
                "fields": "id,caption,media_type,thumbnail_url,media_url,permalink,timestamp,comments_count",
                "limit": limit,
            },
        )
        return body.get("data", [])

    def get_media(self, media_id: str) -> dict:
        return self._get(
            f"/{media_id}",
            {"fields": "id,caption,media_type,thumbnail_url,media_url,permalink,timestamp,comments_count"},
        )

    def list_comments(self, media_id: str) -> list[dict]:
        comments = self._paged(
            f"/{media_id}/comments",
            {
                "fields": "id,text,username,timestamp,from,replies{id,text,username,timestamp,from}",
                "limit": 50,
            },
        )
        for c in comments:
            c["replies"] = (c.get("replies") or {}).get("data", [])
            if not c.get("username"):
                c["username"] = (c.get("from") or {}).get("username", "")
            for rp in c["replies"]:
                if not rp.get("username"):
                    rp["username"] = (rp.get("from") or {}).get("username", "")
        return comments

    # ---------- 보내기 ----------
    def reply_comment(self, comment_id: str, text: str) -> dict:
        return self._post(f"/{comment_id}/replies", data={"message": text})

    def private_reply(self, comment_id: str, text: str) -> dict:
        ig_id = self.me()["user_id"]
        return self._post(
            f"/{ig_id}/messages",
            json={"recipient": {"comment_id": comment_id}, "message": {"text": text}},
        )


class MockInstagram:
    """토큰 없이 화면을 시험해 보기 위한 가짜 데이터."""

    def __init__(self):
        now = datetime.now(timezone.utc)

        def ts(**kw):
            return (now - timedelta(**kw)).strftime("%Y-%m-%dT%H:%M:%S+0000")

        self._media = [
            {
                "id": "m1",
                "caption": T("mock_post_1"),
                "media_type": "VIDEO",
                "thumbnail_url": "",
                "permalink": "https://www.instagram.com/",
                "timestamp": ts(hours=7),
                "comments_count": 6,
            },
            {
                "id": "m2",
                "caption": T("mock_post_2"),
                "media_type": "VIDEO",
                "thumbnail_url": "",
                "permalink": "https://www.instagram.com/",
                "timestamp": ts(days=9),
                "comments_count": 2,
            },
        ]
        me = "your_account"
        self._comments = {
            "m1": [
                {"id": "c1", "username": "guest_a", "text": T("mock_c1"), "timestamp": ts(minutes=25), "replies": []},
                {"id": "c2", "username": "guest_b", "text": "😀", "timestamp": ts(minutes=29), "replies": []},
                {"id": "c3", "username": "guest_c", "text": T("mock_c3"), "timestamp": ts(hours=1), "replies": []},
                {
                    "id": "c4",
                    "username": "guest_d",
                    "text": T("mock_c4"),
                    "timestamp": ts(hours=2),
                    "replies": [{"id": "r1", "username": me, "text": T("mock_r1"), "timestamp": ts(hours=1)}],
                },
                {"id": "c5", "username": "guest_e", "text": T("mock_c5"), "timestamp": ts(hours=4), "replies": []},
                {"id": "c6", "username": me, "text": T("mock_c6"), "timestamp": ts(hours=6), "replies": []},
            ],
            "m2": [
                {"id": "c7", "username": "guest_f", "text": T("mock_c7"), "timestamp": ts(days=8), "replies": []},
                {"id": "c8", "username": "guest_g", "text": T("mock_c8"), "timestamp": ts(days=8, hours=2), "replies": []},
            ],
        }

    def me(self):
        return {"user_id": "0", "username": "your_account"}

    def list_media(self, limit=25):
        return self._media[:limit]

    def get_media(self, media_id):
        for m in self._media:
            if m["id"] == media_id:
                return m
        raise InstagramError(T("mock_not_found"))

    def list_comments(self, media_id):
        return [dict(c) for c in self._comments.get(media_id, [])]

    def reply_comment(self, comment_id, text):
        return {"id": f"mock-reply-{comment_id}"}

    def private_reply(self, comment_id, text):
        if comment_id == "c3":  # 실패 화면 확인용
            raise InstagramError(T("mock_dm_error"))
        return {"recipient_id": "mock", "message_id": f"mock-dm-{comment_id}"}


def make_client():
    token = os.getenv("INSTAGRAM_ACCESS_TOKEN", "").strip()
    if not token:
        return MockInstagram(), True
    try:
        api = InstagramAPI(
            token,
            os.getenv("INSTAGRAM_API_VERSION", "v23.0"),
            host=os.getenv("INSTAGRAM_GRAPH_HOST", "graph.facebook.com").strip() or "graph.facebook.com",
            ig_user_id=os.getenv("INSTAGRAM_USER_ID", ""),
        )
    except InstagramError as e:
        raise SystemExit(f"Config error / 설정 오류: {e}")
    return api, False


def parse_ts(ts: str) -> datetime:
    return _parse_ts(ts)
