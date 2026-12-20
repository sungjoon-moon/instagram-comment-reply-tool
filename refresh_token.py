"""장기 액세스 토큰 연장 (약 60일 → 다시 60일).

※ Instagram 로그인 토큰(IGAA…)용. 통합 로그인 시스템 사용자 토큰(EAA…)은 만료되지 않아 필요 없어요.

실행: python refresh_token.py
토큰이 발급된 지 24시간이 지났고 아직 만료되지 않았을 때만 연장할 수 있어요.
한 달에 한 번 정도 실행하면 됩니다.
"""
from pathlib import Path

import requests
from dotenv import load_dotenv, set_key
import os

ENV = Path(__file__).parent / ".env"
load_dotenv(ENV)
token = os.getenv("INSTAGRAM_ACCESS_TOKEN", "").strip()
if not token:
    raise SystemExit(".env에 INSTAGRAM_ACCESS_TOKEN이 없어요.")

r = requests.get(
    "https://graph.instagram.com/refresh_access_token",
    params={"grant_type": "ig_refresh_token", "access_token": token},
    timeout=30,
)
body = r.json()
if "access_token" not in body:
    raise SystemExit(f"연장 실패: {body}")

set_key(str(ENV), "INSTAGRAM_ACCESS_TOKEN", body["access_token"])
days = int(body.get("expires_in", 0)) // 86400
print(f"토큰을 연장했어요. 앞으로 약 {days}일 동안 쓸 수 있어요.")
