from game.inventory import award, item

WORLDS = {
    "grece": {
        "soin": "Nectar",
        "indice": "Tablette gravée",
        "talisman": "Sceau d’Hermès",
        "danger": "Une secousse fend le sol",
        "aide": "Une prêtresse panse vos blessures",
        "trouvaille": "Un messager dépose une offrande",
    },
    "enquete": {
        "soin": "Trousse de soins",
        "indice": "Carnet annoté",
        "talisman": "Insigne de cuivre",
        "danger": "Une vitre éclate à votre passage",
        "aide": "Un médecin de passage vous soigne",
        "trouvaille": "Une enveloppe glisse sous la porte",
    },
    "fantasy": {
        "soin": "Élixir",
        "indice": "Carte runique",
        "talisman": "Broche royale",
        "danger": "Des épines enchantées jaillissent",
        "aide": "Une source magique vous rend des forces",
        "trouvaille": "Un corbeau laisse tomber un paquet",
    },
}


def incident(state, rng, rules, changes):
    if rng.random() >= rules.alea or state["pv"] <= 0:
        return ""
    world = WORLDS[state["config"]["univers"]]
    kinds = ["danger"]
    if state["pv"] < rules.pv:
        kinds.append("aide")
    if not any(o["nom"] == world["talisman"] for o in state["inventaire"]):
        kinds.append("trouvaille")
    choices = [k for k in kinds if k != state.get("dernier_incident")]
    if not choices:
        return ""
    kind = rng.choice(choices)
    state["dernier_incident"] = kind
    if kind == "danger":
        state["pv"] = max(0, state["pv"] - 5)
    elif kind == "aide":
        state["pv"] = min(rules.pv, state["pv"] + 10)
    else:
        award(state, item(world["talisman"], "Charisme"), changes)
    changes.append(world[kind])
    return world[kind]


# Chaque adversaire a un motif et trois points faibles. Le joueur peut aussi
# inventer une quatrième approche. Aucun jet de dés ne décide du combat.
ENCOUNTERS = {
    "grece": [
        (
            "Doros",
            "mercenaire du port",
            "Il veut saisir votre équipement pour payer sa traversée.",
            "sa lance",
            "une place sur le prochain navire",
            "ses filets",
            "Brassard de bronze",
        ),
        (
            "Myrto",
            "chasseresse d’Artémis",
            "Elle vous prend pour des braconniers et bande son arc.",
            "son arc",
            "une offrande à Artémis",
            "les hautes herbes",
            "Gant d’archer",
        ),
    ],
    "enquete": [
        (
            "Marcel",
            "gardien de nuit",
            "Il vous croit coupable de la disparition et brandit sa matraque.",
            "sa matraque",
            "un témoignage signé",
            "le faisceau de sa lampe",
            "Matraque",
        ),
        (
            "Blanche",
            "ancienne médium devenue spectre",
            "Elle veut effacer les preuves de sa présence.",
            "son médaillon",
            "mon silence",
            "son voile de brume",
            "Médaillon de fer",
        ),
    ],
    "fantasy": [
        (
            "Ronce",
            "pillard des bois",
            "Il réclame vos provisions et bloque le passage avec sa hache.",
            "sa hache",
            "un partage du butin",
            "les ronces",
            "Hache ébréchée",
        ),
        (
            "Silex",
            "garde du péage",
            "Il exige une pièce d’or que personne ne possède.",
            "son bouclier",
            "une reconnaissance de dette",
            "la chaîne du péage",
            "Gantelet de garde",
        ),
    ],
}
DRAGON = (
    "Le dragon",
    "gardien affamé du pont",
    "Ses écailles se dressent. Il protège son territoire.",
    "sa patte avant",
    "un banquet",
    "ses ailes",
    "Écaille de dragon",
)


def encounter(state, rng, challenge=False):
    if state["fin"] or state.get("menace"):
        return
    world = state["config"]["univers"]
    past = state.setdefault("rencontres", [])
    # Des rencontres aux transitions laissent le temps de réagir sans
    # sacrifier le dernier tour d'une étape.
    if not challenge:
        if state.get("dragon_repousse") and state["acte"] == 3:
            return
        if state["tours_acte"] or state["acte"] == 4 or not state["bilan"]:
            return
        if state["acte"] == 2 and rng.random() >= 0.65:
            return
        if state["acte"] == 3 and past and rng.random() >= 0.45:
            return
    candidates = [c for c in ENCOUNTERS[world] if c[0] not in past and c[0] != state["pnj"]["nom"]]
    if (
        "dragon" in state["quete"].get("incident", "")
        and not state.get("dragon_repousse")
        and (challenge or "Le dragon" not in past)
    ):
        foe = DRAGON
    elif candidates:
        foe = rng.choice(candidates)
    else:
        return
    name, role, motive, weapon, deal, cover, prize = foe
    past.append(name)
    state["menace"] = {
        "arrivee": state["tour"],
        "nom": name,
        "role": role,
        "motif": motive,
        "butin": prize,
        "choix": [
            f"Frapper {weapon} pour déséquilibrer {name.lower() if name.startswith('Le ') else name}",
            f"Négocier le passage contre {deal}",
            f"Feinter un repli et contourner {cover}",
        ],
    }


def settle(state, roll, changes):
    foe = state.pop("menace")
    name = foe["nom"]
    if roll["verdict"] == "Échec":
        effect = f"{name} vous plaque au sol. Vous vous dégagez de justesse."
    elif roll["type"] == "combat":
        award(state, item(foe["butin"], "Force"), changes)
        effect = f"{name} bat en retraite et abandonne son butin."
    elif roll["type"] == "dialogue":
        state["soutien"] = name
        effect = f"{name} accepte le marché et vous doit un service."
    else:
        state["avance"] = True
        effect = f"{name} perd votre trace. Vous avez une longueur d’avance."
    changes.append(effect)
    return effect


def diversion(state, changes):
    """Le pont reste à franchir, mais la bête a déjà fui. Ne plus exiger d'appât."""
    if state.get("dragon_repousse") or state["acte"] > 3:
        return
    state["dragon_repousse"] = True
    q = state["quete"]
    q["incident"] = "Le dragon a fui. Les villageois attendent devant le pont endommagé."
    if state["acte"] == 1:
        q["piste"] = "Localiser les planches fragiles"
        state["etape"] = q["piste"]
    if state["acte"] <= 2:
        q["exploration"] = "Mettre les villageois à couvert"
        if state["acte"] == 2:
            state["etape"] = q["exploration"]
    q["confrontation"] = "Consolider le pont endommagé"
    if state["acte"] == 3:
        state["etape"] = q["confrontation"]
    changes.append("Le dragon a quitté le pont. Des planches cèdent sous le poids des villageois.")
