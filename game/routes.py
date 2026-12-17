"""Des gestes concrets lorsque le narrateur ne propose que des généralités."""

import re

from game.inventory import norm
from game.language import clean
from game.missions import MISSIONS, direct

# Une méthode de secours par obstacle, jamais un résultat garanti. Le récit, les
# autres méthodes et les suites d'une action libre sont générés en cours de jeu.
METHODS = {
    "grece": [
        (
            "Comparer les empreintes avec les sandales des courriers",
            "Se glisser sous les marches du sanctuaire",
            "Faire levier sur les gonds avec une dalle",
            "Soutenir le messager sur le sentier des bergers",
        ),
        (
            "Répondre aux éclats de lumière avec un miroir",
            "Longer les récifs à la rame",
            "Glisser des rondins sous la coque",
            "Hisser les naufragés à bord entre deux vagues",
        ),
        (
            "Déposer une goutte du puits sur une feuille d’olivier",
            "Suivre les dépôts sur les pierres du canal",
            "Dévier le courant avec un barrage de pierres",
            "Faire passer l’eau à travers du sable et du charbon",
        ),
        (
            "Comparer la cire du socle aux sceaux des porteurs",
            "Suivre la piste de cire dans les collines",
            "Échanger un bâton enveloppé de tissu contre la torche",
            "Concentrer les rayons du soleil sur la mèche",
        ),
    ],
    "enquete": [
        (
            "Ralentir le disque pour distinguer l’accent de la voix",
            "Suivre les vibrations sous les lattes du parquet",
            "Glisser une épingle dans le barillet",
            "Guider la victime à la lueur des allumettes",
        ),
        (
            "Souffler sur la vitre pour faire ressortir les lettres",
            "Glisser une règle sous le meuble du miroir",
            "Maintenir les bords du cadre avec du fil de cuivre",
            "Saisir les doigts de l’enfant à travers le verre",
        ),
        (
            "Comparer le poinçon du billet aux horaires de nuit",
            "Franchir le tourniquet au dernier coup de sifflet",
            "Tirer sur le frein de secours depuis le marchepied",
            "Entraîner le passager vers les lumières du hall",
        ),
        (
            "Comparer les ombres de la photo au plan des rues",
            "Couper par les arrière-cours du quartier",
            "Coincer une chaise sous la poignée de service",
            "Coudre le bijou dans la doublure de mon manteau",
        ),
    ],
    "fantasy": [
        (
            "Frotter les feuilles écrasées entre mes doigts",
            "Suivre les racines qui percent la pierre",
            "Passer une boucle de corde autour du goulot",
            "Mélanger une goutte de potion au bouillon de chaque malade",
        ),
        (
            "Comparer les fers des chevaux à la boue du chemin",
            "Longer le ruisseau en direction des fumées",
            "Faire sauter les gonds avec une pointe de fer",
            "Déposer la couronne aux pieds du trône",
        ),
        (
            "Frapper trois coups sur la glace et écouter la réponse",
            "Ramper sous les étais du puits voisin",
            "Enfoncer un coin dans la fissure de la paroi",
            "Hisser les mineurs un par un avec une corde",
        ),
        (
            "Présenter au dragon du miel et de la viande sur deux pierres",
            "Faire le tour des cuisines avec un grand panier",
            "Tracer une piste de miettes jusque dans les bois",
            "Faire passer les familles par petits groupes sous mon manteau",
        ),
    ],
}
TACTICS = {
    goal: tactic
    for world, missions in MISSIONS.items()
    for mission, methods in zip(missions, METHODS[world], strict=True)
    for goal, tactic in zip(mission[1:], methods, strict=True)
}

TACTICS.update(
    {
        # Les anciennes sauvegardes conservent leurs intitulés.
        "Identifier la maison photographiée": TACTICS["Reconnaître la maison sur la photo"],
        "Bloquer l’entrée des voleurs": TACTICS["Empêcher les voleurs d’entrer"],
        "Localiser les planches fragiles": "Sonder le bois avec le manche d’une pelle",
        "Mettre les villageois à couvert": "Abriter les familles derrière les piles de pierre du pont",
        "Consolider le pont endommagé": "Sangler les planches fendues avec les cordes du garde-corps",
    }
)
GENERIC = re.compile(
    r"^(?:manipuler l.indice|poser une question precise|demander conseil|chercher des indices|avancer seul|explorer les environs|tenter une approche|votre |notre |examiner un indice|explorer un endroit|interroger votre allie|risquer de)|\b(?:la piste a suivre|accomplir la tache|remplir l.objectif|gagner la partie)\b"
)
PASSIVE = re.compile(
    r"^(?:(?:je |j['’])?(?:regard|observ|etudi|examin|verifi|inspect|cherch|attend|ecout|questionn|interrog|demand|parl|remerci|pens|souhait|refus|imagin|lis|lir|scrut)\w*\b)"
)


def passive(text):
    line = norm(text)
    return bool(PASSIVE.search(line) and not re.search(r"\b(?:puis|ensuite|et je)\b", line))


def method(state):
    return TACTICS.get(
        state["etape"], f"Mettre en pratique le plan de {state['pnj']['nom']} avec mon équipement"
    )


def words(line):
    return {
        w.removesuffix("s")
        for w in re.findall(r"\b[a-z]{4,}\b", norm(line))
        if w
        not in {
            "pour",
            "dans",
            "avec",
            "tout",
            "cette",
            "afin",
            "faire",
            "puis",
            "vers",
            "sous",
            "sans",
            "leur",
            "montrer",
            "vous",
            "votre",
            "quand",
            "aussi",
            "suis",
            "devant",
            "veux",
            "encore",
            "autre",
            "mettre",
            "utilise",
            "utiliser",
            "apres",
            "lance",
            "avant",
            "chez",
            "vais",
            "alors",
            "trouver",
            "entre",
            "pendant",
            "partir",
            "jusque",
        }
    }


def targets(state, text):
    if text == method(state) or direct(text, state["etape"]):
        return True
    if passive(text):
        return False
    if text == state.get("suite") or text in state.get("initiatives", []):
        return True
    # Une méthode libre peut atteindre la cible sans répéter le verbe prescrit.
    # Ex. le dragon suit un appât, même si on ne dit pas « attirer ».
    line = norm(text)
    if re.search(r"\b(?:pas|sans|imagin\w*|demain|jamais|refus\w*|ignor\w*|evit\w*)\b", line):
        return False
    target = words(state["etape"].partition(" ")[2])
    if not (words(line) & target):
        return False
    return bool(
        re.search(
            r"\b(?:appat|attir|nourri|tend|offr|donn|ramen|present|leurr|sauv|delivr|travers|guid|pouss|transport|emmen|soign|administr|verser|filtr|distill|purifi|nettoy|devi|coll|repar|dechiffr|forc|bris|ouvr|liber|hiss|rassembl|collect)\w*",
            line,
        )
    )


def french(text):
    text = re.sub(
        r"\b(de|que) (?=[aàâeéèêëiîoôuûyœ])", lambda m: m[1][:-1] + "’", text, flags=re.IGNORECASE
    )
    return re.sub(r"\b(?:le|la) (?=[aàâeéèêëiîoôuûyœ])", "l’", text, flags=re.IGNORECASE)


def detail(action, known):
    # Priorité aux éléments transformés ou créés par le joueur.
    matches = re.findall(
        r"\b(des |du |une? |le |la |les |ma |mon |mes |en |l[’'])([a-zà-ÿ][a-zà-ÿ-]{2,}(?: de [a-zà-ÿ-]+)?)",
        action.lower(),
    )
    for article, noun in matches:
        if words(noun) - known and not noun.endswith("ant"):
            if article == "en ":
                continue
            return french(
                {"mon ": "le ", "ma ": "la ", "mes ": "les "}.get(article, article) + noun
            )
    return ""


def follow_up(state, scene, valid):
    previous = state.get("decisions", [])
    if not previous or previous[-1]["tour"] != state["tour"] or not hasattr(scene, "suite"):
        return ""
    if state.get("dragon_repousse") and state["etape"] == "Localiser les planches fragiles":
        return "Marquer les fissures au bord du pont avec l’écaille"
    if state.get("dragon_repousse") and state["etape"] == "Mettre les villageois à couvert":
        return f"Glisser l’écaille sous la planche que retient {state['pnj']['nom']}"
    move = previous[-1]["geste"]
    familiar = words(state["etape"] + " " + state["quete"]["objectif"])
    novel = words(move) - familiar
    if not novel:
        novel = words(move)
    for proposal in [scene.suite, *scene.choices()]:
        if (
            valid(proposal)
            and not GENERIC.search(norm(proposal))
            and not passive(proposal)
            and norm(proposal) != norm(state["etape"])
            and words(proposal) & novel
        ):
            return proposal
    if (
        valid(scene.suite)
        and not passive(scene.suite)
        and not GENERIC.search(norm(scene.suite))
        and norm(scene.suite) != norm(state["etape"])
        and words(scene.suite) & (words(scene.recit) - familiar)
    ):
        return scene.suite
    name = state["pnj"]["nom"]
    accessory = detail(move, familiar)
    if accessory:
        if state.get("dragon_repousse"):
            return f"Montrer à {name} comment renforcer le pont avec {accessory}"
        if "dragon" in state["quete"].get("incident", ""):
            return f"Essayer d’apprivoiser le dragon avec {accessory}"
        if "miroir" in state["quete"].get("incident", ""):
            return f"Envoyer un signal à l’enfant avec {accessory}"
        return f"Créer un leurre avec {accessory} pour couvrir la fuite de {name}"
    return f"Refaire mon numéro pendant que {name} passe en douce"


def options_for(state, scene, valid):
    name = state["pnj"]["nom"]
    target = state["etape"]
    tactic = method(state)
    fallbacks = [
        f"Confier à {name} mon équipement pour fouiller les alentours",
        f"Demander à {name} de raconter sa dernière visite ici",
        f"Faire diversion pendant que {name} se glisse derrière moi",
    ]
    if state["tour"] % 2:
        fallbacks[0] = f"Comparer mes empreintes à celles de {name}"
        fallbacks[1] = f"Offrir à {name} de faire équipe en échange d’un secret"
        fallbacks[2] = f"Prendre {name} à revers en imitant un cri de détresse"
    if target in TACTICS:
        if not state.get("prepare"):
            fallbacks[0] = f"Demander à {name} de monter la garde pendant que je suis les traces"
        fallbacks[1] = f"Demander à {name} ce qui pourrait nous ralentir"
        if target in ("Reconnaître la maison sur la photo", "Identifier la maison photographiée"):
            fallbacks[0] = "Comparer les volets de la photo à ceux des maisons de la rue"
            fallbacks[1] = f"Demander à {name} si la maison sur la photo lui est familière"
        elif target == "Mettre le bijou à l’abri":
            fallbacks[0] = "Chercher une cachette dans la doublure de mon manteau"
            fallbacks[1] = f"Demander à {name} où cacher le bijou"
    fallbacks = [french(c) for c in fallbacks]
    options = []
    previous = state.get("choix", [])
    for i, c in enumerate(scene.choices()):
        if (
            not valid(c)
            or state.get("dragon_repousse")
            and "dragon" in norm(c)
            or GENERIC.search(norm(c))
            or len(c.split()) < 4
            or norm(c).strip(". ") in {norm(target), norm(state["quete"]["objectif"])}
            or c in previous
            or c in options
        ):
            c = fallbacks[i]
        if c in options:
            c = next(option for option in [*fallbacks, tactic] if option not in options)
        options.append(clean(c))
    state.pop("suite", None)
    state["initiatives"] = []
    suite = french(clean(follow_up(state, scene, valid)))
    if suite and suite != target:
        state["suite"] = suite
        if suite not in options:
            slots = [i for i, c in enumerate(options) if c in fallbacks]
            options[slots[0] if slots else state["tour"] % 3] = suite
    if state.get("prepare"):
        # Les manipulations concrètes peuvent aboutir, une simple observation
        # ne libère jamais une victime. Conserver plusieurs voies si possible.
        if not any(direct(c, target) and not passive(c) for c in options) and tactic not in options:
            slots = [i for i, c in enumerate(options) if c != suite and "excuse" not in norm(c)]
            if slots:
                i = min(
                    slots,
                    key=lambda j: (
                        options[j] not in fallbacks,
                        (j - state["tour"] - state["acte"]) % 3,
                    ),
                )
                options[i] = tactic
        links = words(target + " " + tactic)
        state["initiatives"] = [
            c
            for c in options
            if c not in fallbacks
            and not passive(c)
            and words(c) & links
            and not re.search(r"\b(?:excuse|pardon|fuir|renoncer|abandonner|ignorer)\w*", norm(c))
        ]
    elif not state.get("prepare") and not suite:
        # Réserver la méthode de secours au deuxième temps de la scène.
        for i, c in enumerate(options):
            if c == tactic:
                options[i] = next(candidate for candidate in fallbacks if candidate not in options)
    return options
