"""보낸 기록(data/sent_log.json)과 문구 템플릿(data/templates.json) 관리."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

DATA = Path(__file__).parent / "data"
LOG = DATA / "sent_log.json"
TEMPLATES = DATA / "templates.json"
TEMPLATES_EXAMPLE = DATA / "templates.example.json"
HIDDEN = DATA / "hidden.json"  # 목록에서 숨긴 댓글 (인스타에서는 그대로) / comments hidden from the list only


def _load(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _save(path: Path, obj) -> None:
    DATA.mkdir(exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def local_tz():
    """화면에 쓰는 시간대. .env의 TIMEZONE(예: Asia/Seoul), 없으면 컴퓨터 시간대.
    Display time zone: TIMEZONE in .env (e.g. America/New_York), else the computer's."""
    from zoneinfo import ZoneInfo

    name = os.getenv("TIMEZONE", "").strip()
    return ZoneInfo(name) if name else datetime.now().astimezone().tzinfo


# ---------- 보낸 기록 ----------
def log_entries() -> list[dict]:
    return _load(LOG, [])


def add_log(entry: dict) -> None:
    entries = log_entries()
    entry = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **entry}
    entries.append(entry)
    _save(LOG, entries)


def sent_status(dry_run_counts: bool = False) -> dict[str, set[str]]:
    """comment_id -> {"reply", "dm"} 실제로 성공한 것만 (DRY_RUN 기록 제외)."""
    out: dict[str, set[str]] = {}
    for e in log_entries():
        if not e.get("ok"):
            continue
        if e.get("dry_run") and not dry_run_counts:
            continue
        out.setdefault(e["comment_id"], set()).add(e["action"])
    return out


def stats() -> dict:
    """실제로 성공한 발송(DRY_RUN 제외)의 누적 통계. sent_log.json에서 매번 계산."""
    tz = local_tz()
    live = [e for e in log_entries() if e.get("ok") and not e.get("dry_run")]
    people: set[str] = set()
    comments: set[str] = set()
    by_day: dict[str, dict] = {}
    by_media: dict[str, dict] = {}
    for e in live:
        people.add((e.get("username") or "").lower())
        comments.add(e["comment_id"])
        try:
            day = datetime.fromisoformat(e["at"]).astimezone(tz).strftime("%Y-%m-%d")
        except (KeyError, ValueError):
            day = "?"
        d = by_day.setdefault(day, {"dm": 0, "reply": 0})
        d[e["action"]] = d.get(e["action"], 0) + 1
        m = by_media.setdefault(e.get("media_id", ""), {"dm": 0, "reply": 0})
        m[e["action"]] = m.get(e["action"], 0) + 1
    fails = sum(1 for e in log_entries() if not e.get("ok") and not e.get("dry_run"))
    return {
        "dm": sum(1 for e in live if e["action"] == "dm"),
        "reply": sum(1 for e in live if e["action"] == "reply"),
        "people": len(people),
        "comments": len(comments),
        "fails": fails,
        "first": live[0]["at"][:10] if live else "",
        "by_day": sorted(by_day.items(), reverse=True),
        "by_media": by_media,
    }


# ---------- 템플릿 ----------
def templates() -> list[dict]:
    if not TEMPLATES.exists() and TEMPLATES_EXAMPLE.exists():
        return _load(TEMPLATES_EXAMPLE, [])
    return _load(TEMPLATES, [])


def save_template(name: str, dm: str, reply: str) -> None:
    items = [t for t in templates() if t["name"] != name]
    items.append({"name": name, "dm": dm, "reply": reply})
    _save(TEMPLATES, items)


def delete_template(name: str) -> None:
    _save(TEMPLATES, [t for t in templates() if t["name"] != name])


def hidden() -> dict[str, dict]:
    """목록에서 숨긴 댓글 {comment_id: {"media_id", "at"}}. Instagram is not changed."""
    return _load(HIDDEN, {})


def hide(media_id: str, comment_ids: list[str]) -> None:
    h = hidden()
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for cid in comment_ids:
        h.setdefault(cid, {"media_id": media_id, "at": now})
    _save(HIDDEN, h)


def unhide(comment_ids: list[str]) -> None:
    h = hidden()
    for cid in comment_ids:
        h.pop(cid, None)
    _save(HIDDEN, h)
