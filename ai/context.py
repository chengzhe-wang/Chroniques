"""L'historique complet est sauvegardé. Seul un extrait est transmis à Ollama."""

from game.language import clean


def context(state):
    q = state["quete"]
    npc = state["pnj"]
    return {
        "héros": state["config"]["nom"],
        "métier": state["profil"]["metier"],
        "objectif": q["objectif"],
        "étape": state["etape"],
        "lieu": state["lieu"],
        "inventaire": [o["nom"] for o in state["inventaire"]],
        "PNJ": {
            "nom": npc["nom"],
            "rôle": npc.get("role", "compagnon de route"),
            "caractere": npc["caractere"],
            "but": npc["but"],
            "confiance": npc["relation"],
            "souvenir": npc["memoire"][-1:],
        },
        "décisions durables": state.get("decisions", []),
        "bilan": state["bilan"],
        "rencontres": state.get("rencontres", []),
        "conséquences": [e["evenement"] for e in state["journal"] if e.get("evenement")][-3:],
        "propositions": state.get("choix", []),
        "incident initial": q.get("incident", q.get("histoire", "")),
        "faits": [clean(f) for f in state["faits"] if not (f.startswith("T") and f[1:2].isdigit())][
            -3:
        ],
        "trois dernières scènes": [
            {"choix": e["choix"], "récit": clean(e["recit"])}
            for e in state["journal"][-3:]
            if e.get("portee") not in ("impossible", "détail")
        ],
    }


def arbitration(state, text):
    return {
        "objectif": state["quete"]["objectif"],
        "étape": state["etape"],
        "lieu": state["lieu"],
        "allié": state["pnj"]["nom"],
        "adversaire": state.get("menace", {}).get("nom"),
        "inventaire": [o["nom"] for o in state["inventaire"]],
        "faits connus": state["faits"][-3:],
        "initiatives": [d["geste"] for d in state.get("decisions", []) if d.get("disponible")],
        "scène": state["journal"][-1]["recit"][:380],
        "action du joueur": text,
    }
