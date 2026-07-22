#!/usr/bin/env bash
set -e
echo "Running AQI intelligence agent (source attribution, forecast, enforcement priority, citizen advisories)..."
python3 agent.py || python agent.py
echo "Opening dashboard..."
if command -v open >/dev/null; then open dashboard.html
elif command -v xdg-open >/dev/null; then xdg-open dashboard.html
else echo "Open dashboard.html manually in a browser."
fi
