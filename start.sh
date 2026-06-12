#!/bin/bash
# Запуск локального сервера и открытие карты в системном браузере
cd "$(dirname "$0")"
PORT="${PORT:-8080}"
URL="http://127.0.0.1:${PORT}/"

if lsof -nP -iTCP:"${PORT}" -sTCP:LISTEN >/dev/null 2>&1; then
  echo "Сервер уже слушает порт ${PORT}"
else
  echo "Запуск сервера на ${URL}"
  /usr/bin/python3 -m http.server "${PORT}" >/dev/null 2>&1 &
  echo $! > .server.pid
  sleep 0.6
fi

if command -v open >/dev/null 2>&1; then
  open -a "Safari" "${URL}" 2>/dev/null \
    || open -a "Google Chrome" "${URL}" 2>/dev/null \
    || open -a "Firefox" "${URL}" 2>/dev/null \
    || open "${URL}" 2>/dev/null \
    || true
fi
echo ""
echo "Карта доступна в браузере:"
echo "  ${URL}"
echo ""
echo "Или дважды щёлкните файл «Открыть карту.command» в папке проекта."
echo "Остановить сервер: kill \$(cat .server.pid 2>/dev/null)"
