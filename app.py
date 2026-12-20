"""Instagram comment reply + private reply (DM) tool. Runs locally only.
인스타 댓글 대댓·DM 도구 (내 컴퓨터에서만 실행).

Run / 실행: ./start.command  or  python app.py  → http://localhost:5050
"""
from __future__ import annotations

import os
import secrets
import time
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from flask import Flask, abort, redirect, render_template, request, url_for

load_dotenv()

import store  # noqa: E402
from i18n import LANG, T  # noqa: E402
from instagram_api import InstagramError, make_client, parse_ts  # noqa: E402

TZ = store.local_tz()
DRY_RUN = os.getenv("DRY_RUN", "true").strip().lower() not in ("false", "0", "no")
MAX_PER_RUN = int(os.getenv("MAX_PER_RUN", "30"))
SEND_DELAY_SEC = float(os.getenv("SEND_DELAY_SEC", "3"))
DM_WINDOW = timedelta(days=7)
PORT = int(os.getenv("PORT", "5050"))

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)
client, MOCK = make_client()
PLANS: dict[str, dict] = {}  # 확인 화면 → 보내기 사이에 잠깐 보관


@app.context_processor
def inject_globals():
    return {"DRY_RUN": DRY_RUN, "MOCK": MOCK, "MAX_PER_RUN": MAX_PER_RUN, "T": T, "LANG": LANG}


@app.template_filter("localtime")
def localtime(ts: str) -> str:
    try:
        return parse_ts(ts).astimezone(TZ).strftime("%m-%d %H:%M")
    except Exception:
        return ts


@app.template_filter("first_line")
def first_line(s: str | None) -> str:
    return (s or "").strip().splitlines()[0][:60] if (s or "").strip() else T("no_caption")


def my_username() -> str:
    return (client.me().get("username") or os.getenv("INSTAGRAM_USERNAME", "")).lower()


def dm_possible(ts: str) -> bool:
    try:
        return datetime.now(timezone.utc) - parse_ts(ts) < DM_WINDOW
    except Exception:
        return False


def fill(text: str, username: str) -> str:
    return text.replace("{username}", username)


# ---------------- 화면 ----------------
@app.get("/")
def index():
    try:
        media = client.list_media()
        error = None
    except InstagramError as e:
        media, error = [], str(e)
    return render_template("index.html", media=media, error=error, stats=store.stats())


@app.get("/media/<media_id>")
def media_page(media_id):
    show_all = request.args.get("all") == "1"
    show_hidden = request.args.get("hidden") == "1"
    try:
        media = client.get_media(media_id)
        comments = client.list_comments(media_id)
        me = my_username()
    except InstagramError as e:
        return render_template("index.html", media=[], error=str(e))

    sent = store.sent_status()
    hidden = store.hidden()
    rows, n_hidden = [], 0
    for c in comments:
        if (c.get("username") or "").lower() == me:
            continue  # 내가 쓴 댓글
        if any((r.get("username") or "").lower() == me for r in c.get("replies", [])):
            continue  # 이미 내가 대댓 단 댓글
        is_hidden = c["id"] in hidden
        n_hidden += is_hidden
        if is_hidden != show_hidden:
            continue  # 숨긴 댓글은 "숨긴 댓글" 보기에서만
        done = sent.get(c["id"], set())
        if done and not show_all and not show_hidden:
            continue
        rows.append(
            {
                **c,
                "dm_ok": dm_possible(c["timestamp"]) and "dm" not in done,
                "dm_expired": not dm_possible(c["timestamp"]),
                "done": sorted(done),
            }
        )
    rows.sort(key=lambda c: c["timestamp"], reverse=True)
    return render_template(
        "comments.html",
        media=media,
        rows=rows,
        show_all=show_all,
        show_hidden=show_hidden,
        n_hidden=n_hidden,
        templates=store.templates(),
    )


@app.post("/media/<media_id>/hide")
def hide_comments(media_id):
    """체크한 댓글을 목록에서만 숨김 (인스타 댓글은 그대로). Hide from this list only."""
    ids = request.form.getlist("comment_id")
    if not ids:
        return render_template("message.html", title=T("msg_check_h"), lines=[T("err_no_pick")],
                               back=url_for("media_page", media_id=media_id))
    store.hide(media_id, ids)
    return redirect(url_for("media_page", media_id=media_id))


@app.post("/media/<media_id>/unhide")
def unhide_comments(media_id):
    store.unhide(request.form.getlist("comment_id"))
    return redirect(url_for("media_page", media_id=media_id, hidden=1))


@app.post("/media/<media_id>/confirm")
def confirm(media_id):
    ids = request.form.getlist("comment_id")
    do_dm = bool(request.form.get("do_dm"))
    do_reply = bool(request.form.get("do_reply"))
    dm_text = request.form.get("dm_text", "").strip()
    reply_text = request.form.get("reply_text", "").strip()

    problems = []
    if not ids:
        problems.append(T("err_no_pick"))
    if not (do_dm or do_reply):
        problems.append(T("err_no_action"))
    if do_dm and not dm_text:
        problems.append(T("err_dm_empty"))
    if do_reply and not reply_text:
        problems.append(T("err_reply_empty"))
    if len(ids) > MAX_PER_RUN:
        problems.append(T("err_too_many", max=MAX_PER_RUN, n=len(ids)))

    by_id = {c["id"]: c for c in client.list_comments(media_id)}
    sent = store.sent_status()
    targets = []
    for cid in ids:
        c = by_id.get(cid)
        if not c:
            continue
        done = sent.get(cid, set())
        targets.append(
            {
                "id": cid,
                "username": c["username"],
                "text": c["text"],
                "timestamp": c["timestamp"],
                "dm": do_dm and dm_possible(c["timestamp"]) and "dm" not in done,
                "dm_skip": do_dm and not (dm_possible(c["timestamp"]) and "dm" not in done),
                # DM도 보내기로 했는데 7일이 지나 DM을 못 보내면 대댓도 건너뜀 (DM → 대댓 순서 유지)
                "reply": do_reply and "reply" not in done and not (do_dm and not dm_possible(c["timestamp"])),
                "dm_text": fill(dm_text, c["username"]),
                "reply_text": fill(reply_text, c["username"]),
            }
        )

    if problems:
        return render_template("message.html", title=T("msg_check_h"), lines=problems,
                               back=url_for("media_page", media_id=media_id))

    if request.form.get("save_template_name", "").strip():
        store.save_template(request.form["save_template_name"].strip(), dm_text, reply_text)

    plan_id = secrets.token_urlsafe(8)
    PLANS[plan_id] = {"media_id": media_id, "targets": targets, "created": time.time()}
    n_dm = sum(t["dm"] for t in targets)
    n_reply = sum(t["reply"] for t in targets)
    return render_template("confirm.html", plan_id=plan_id, media_id=media_id,
                           targets=targets, n_dm=n_dm, n_reply=n_reply)


@app.post("/send/<plan_id>")
def send(plan_id):
    plan = PLANS.pop(plan_id, None)
    if not plan or time.time() - plan["created"] > 30 * 60:
        return render_template("message.html", title=T("expired_h"),
                               lines=[T("expired_body")], back=url_for("index"))

    results = []
    first = True
    for t in plan["targets"]:
        dm_failed = False
        # 순서: DM 먼저 → 대댓. DM이 실패하면 그 사람에게는 대댓을 달지 않음
        # (대댓 문구가 "DM 보내드렸어요"인 경우가 많아서)
        for action, enabled, text in (("dm", t["dm"], t["dm_text"]), ("reply", t["reply"], t["reply_text"])):
            if not enabled:
                continue
            if action == "reply" and dm_failed:
                results.append({"media_id": plan["media_id"], "comment_id": t["id"], "username": t["username"],
                                "action": "reply", "text": text, "dry_run": DRY_RUN, "ok": False,
                                "error": T("dm_failed_skip_reply")})
                continue
            if not first and not DRY_RUN:
                time.sleep(SEND_DELAY_SEC)
            first = False
            entry = {"media_id": plan["media_id"], "comment_id": t["id"], "username": t["username"],
                     "comment_ts": t.get("timestamp", ""),
                     "action": action, "text": text, "dry_run": DRY_RUN}
            try:
                if not DRY_RUN:
                    if action == "reply":
                        client.reply_comment(t["id"], text)
                    else:
                        client.private_reply(t["id"], text)
                entry.update(ok=True, error="")
            except InstagramError as e:
                entry.update(ok=False, error=str(e))
            except Exception as e:  # 네트워크 등
                entry.update(ok=False, error=f"{type(e).__name__}: {e}")
            if action == "dm" and not entry["ok"]:
                dm_failed = True
            if not MOCK:
                store.add_log(entry)
            results.append(entry)
    return render_template("result.html", results=results, media_id=plan["media_id"], stats=store.stats())


def _fmt_minutes(mins: float | None) -> str:
    if mins is None:
        return "-"
    if mins < 60:
        return T("min", n=f"{mins:.0f}")
    if mins < 60 * 24:
        return T("hour", n=f"{mins / 60:.1f}")
    return T("day", n=f"{mins / 1440:.1f}")


def _median(xs: list[float]) -> float | None:
    if not xs:
        return None
    xs = sorted(xs)
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


@app.get("/stats")
def stats_page():
    """콘텐츠(게시물)별 성과 화면."""
    s, rows, tot = compute_stats()
    return render_template("stats.html", rows=rows, tot=tot, stats=s)


def compute_stats():
    """콘텐츠(게시물)별 성과. 이 도구로 한 번이라도 보낸 게시물만 인스타에서 다시 불러와 계산.
    Per-post results, recomputed from live Instagram comments. Also used by update_results.py."""
    s = store.stats()
    live = [e for e in store.log_entries() if e.get("ok") and not e.get("dry_run")]
    me = my_username()
    rows, all_waits = [], []
    tot = {"asked": 0, "answered": 0, "tool": 0, "left": 0, "hidden": 0, "dm": 0, "reply": 0}
    for media_id in s["by_media"]:
        mine = [e for e in live if e.get("media_id") == media_id]
        try:
            m = client.get_media(media_id)
            cs = client.list_comments(media_id)
        except InstagramError as e:
            rows.append({"title": media_id, "error": str(e)})
            continue
        hidden = store.hidden()
        n_hid = sum(1 for c in cs if c["id"] in hidden and (c.get("username") or "").lower() != me)
        others = [c for c in cs if (c.get("username") or "").lower() != me and c["id"] not in hidden]
        other_ids = {c["id"] for c in others}
        ts_by_id = {c["id"]: c["timestamp"] for c in cs}
        replied = {c["id"] for c in others
                   if any((r.get("username") or "").lower() == me for r in c.get("replies", []))}
        tool_ids = {e["comment_id"] for e in mine}
        answered = replied | (tool_ids & other_ids)
        # 응답 시간: 댓글 작성 → 이 도구로 처음 성공 발송까지
        first_sent: dict[str, datetime] = {}
        for e in mine:
            at = datetime.fromisoformat(e["at"])
            if e["comment_id"] not in first_sent or at < first_sent[e["comment_id"]]:
                first_sent[e["comment_id"]] = at
        waits = []
        for cid, at in first_sent.items():
            cts = ts_by_id.get(cid) or next((e.get("comment_ts") for e in mine if e["comment_id"] == cid and e.get("comment_ts")), None)
            if cts:
                waits.append((at - parse_ts(cts)).total_seconds() / 60)
        all_waits += waits
        row = {
            "id": media_id,
            "first_sent": min(first_sent.values()).isoformat() if first_sent else "",
            "wait_min": _median(waits),
            "title": first_line(m.get("caption")),
            "posted": m.get("timestamp", ""),
            "asked": len(others),
            "answered": len(answered),
            "rate": round(100 * len(answered) / len(others)) if others else 0,
            "tool": len(tool_ids & other_ids),
            "by_hand": len(replied - tool_ids),
            "left": len(other_ids - answered),
            "hidden": n_hid,
            "dm": sum(1 for e in mine if e["action"] == "dm"),
            "reply": sum(1 for e in mine if e["action"] == "reply"),
            "people": len({(e.get("username") or "").lower() for e in mine}),
            "wait_med": _fmt_minutes(_median(waits)),
            "error": "",
        }
        rows.append(row)
        for k in tot:
            tot[k] += row[k]
    rows.sort(key=lambda r: r.get("dm", 0), reverse=True)
    tot["rate"] = round(100 * tot["answered"] / tot["asked"]) if tot["asked"] else 0
    tot["share"] = round(100 * tot["tool"] / tot["answered"]) if tot["answered"] else 0
    tot["wait_min"] = _median(all_waits)
    tot["wait_med"] = _fmt_minutes(tot["wait_min"])
    return s, rows, tot


@app.post("/templates/delete")
def template_delete():
    store.delete_template(request.form.get("name", ""))
    return redirect(request.form.get("back") or url_for("index"))


if __name__ == "__main__":
    print(f"\n  {T('app_title')}: http://localhost:{PORT}")
    print(f"  {T('badge_mock') if MOCK else 'Instagram'} / {T('badge_dry') if DRY_RUN else T('badge_live')}\n")
    app.run(host="127.0.0.1", port=PORT, debug=False)
