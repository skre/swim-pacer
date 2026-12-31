#!/bin/bash
# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: GPL-3.0-or-later
# Double-click in the Finder: builds the app if needed and opens it in Chrome.
cd "$(dirname "$0")" || exit 1
URL=http://localhost:4173
if ! command -v npm >/dev/null; then
  PATH="$PATH:/opt/homebrew/bin:/usr/local/bin"
fi
if ! command -v npm >/dev/null; then
  echo "Node.js fehlt. Bitte von https://nodejs.org installieren und noch einmal starten."
  exit 1
fi
if ! curl -s -o /dev/null "$URL"; then
  [ -d node_modules ] || npm ci || exit 1
  (for _ in $(seq 60); do curl -s -o /dev/null "$URL" && break; sleep 0.5; done; open -a "Google Chrome" "$URL") &
  echo "Swim Pacer läuft, solange dieses Fenster offen ist."
  npm start
else
  open -a "Google Chrome" "$URL"
fi
