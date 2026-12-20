#!/bin/bash
# Double-click to open the tool. First run takes 1-2 minutes to install.
# 더블클릭하면 도구가 열려요. 처음 한 번은 설치 때문에 1~2분 걸려요.
cd "$(dirname "$0")" || exit 1

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 not found. Run: xcode-select --install"
  echo "python3가 없어요. 터미널에서 xcode-select --install 을 먼저 실행해 주세요."
  read -r -p "Press Enter to close / 엔터를 누르면 닫혀요"; exit 1
fi

if [ ! -d .venv ]; then
  echo "First run: installing... / 처음 실행: 설치하는 중..."
  python3 -m venv .venv || exit 1
  ./.venv/bin/pip install -q -r requirements.txt || exit 1
fi

[ -f .env ] || cp .env.example .env

PORT=$(grep -E '^PORT=' .env | cut -d= -f2); PORT=${PORT:-5050}
(sleep 2; open "http://localhost:$PORT" 2>/dev/null || xdg-open "http://localhost:$PORT" 2>/dev/null) &
./.venv/bin/python app.py
