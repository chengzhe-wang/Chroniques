"""Une sauvegarde atomique par aventure, lisible et portable."""

import json
import os
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

from game.language import clean

ROOT = Path(os.environ.get("CHRONIQUES_SAVES", Path(__file__).resolve().parents[1] / "saves"))


def filename(key):
    if not re.fullmatch("[a-f0-9]{32}", key):
        raise KeyError(key)
    return ROOT / (key + ".json")


def load(key):
    try:
        state = json.loads(filename(key).read_text(encoding="utf-8"))
        if state["id"] != key or not state["journal"]:
            raise KeyError(key)
        return state
    except (OSError, ValueError, TypeError) as err:
        raise KeyError(key) from err


def save(state):
    ROOT.mkdir(exist_ok=True, parents=True)
    dest = filename(state["id"])
    with NamedTemporaryFile(
        mode="w", dir=ROOT, suffix=".tmp", delete=False, encoding="utf-8"
    ) as file:
        json.dump(state, file, ensure_ascii=False, indent=2)
    Path(file.name).replace(dest)


def summaries():
    entries = []
    for path in ROOT.glob("*.json"):
        try:
            s = load(path.stem)
            entries.append(
                {
                    "id": s["id"],
                    "date": s["date"],
                    "titre": clean(s["quete"]["titre"]),
                    "nom": s["config"]["nom"],
                    "univers": s["config"]["univers"],
                    "tour": s["tour"],
                    "fin": s["fin"],
                }
            )
        except (KeyError, TypeError):
            continue
    return sorted(entries, key=lambda x: x["date"], reverse=True)
