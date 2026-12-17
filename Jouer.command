#!/bin/zsh
# Lanceur local macOS. Fermer cette fenêtre arrête le serveur lancé ici.
set -eu
cd -- "${0:A:h}"
if [[ ! -x .venv/bin/python ]]; then
  echo "Environnement Python introuvable dans le dossier du jeu."
  exit 1
fi
if ! curl -fsS --noproxy '*' --max-time 2 http://127.0.0.1:11434/api/version >/dev/null 2>&1; then
  open -gj -a Ollama
  curl -fsS --noproxy '*' --max-time 3 --retry 10 --retry-delay 1 --retry-connrefused http://127.0.0.1:11434/api/version >/dev/null 2>&1 || echo "Ouvrez Ollama pour jouer."
fi
if curl -fsS --noproxy '*' --max-time 3 http://127.0.0.1:8000/api/statut 2>/dev/null | grep -q '"modele"'; then
  open http://127.0.0.1:8000/
  exit 0
fi
(
  for attempt in {1..30}; do
    if curl -fsS --noproxy '*' --max-time 2 http://127.0.0.1:8000/api/statut 2>/dev/null | grep -q '"modele"'; then
      open http://127.0.0.1:8000/
      exit
    fi
    sleep 0.5
  done
) &
exec .venv/bin/python main.py
