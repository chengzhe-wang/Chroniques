"""Contrats de quête. Le narrateur invente les indices, les rencontres et les moyens."""

import re

from game.inventory import norm

STEPS = ["piste", "exploration", "confrontation", "objectif"]

# Un incident et quatre objectifs vérifiables. Aucun dialogue ou événement imposé.
MISSIONS = {
    "grece": [
        (
            "Un messager a disparu près du temple.",
            "Identifier les traces du messager",
            "Rejoindre la grotte sous le temple",
            "Ouvrir la grille de la grotte",
            "Ramener le messager au village",
        ),
        (
            "Un équipage est bloqué sur une île qui dérive.",
            "Repérer le signal des marins",
            "Atteindre la crique de l’île",
            "Dégager la barque des rochers",
            "Évacuer les marins en barque",
        ),
        (
            "Le puits du village est empoisonné. L’eau arrive par un canal antique.",
            "Identifier le poison dans le puits",
            "Remonter le canal jusqu’à la source",
            "Retirer le poison de la source",
            "Purifier l’eau du puits",
        ),
        (
            "La torche sacrée a été volée avant les jeux.",
            "Identifier le voleur de la torche",
            "Rejoindre le camp du voleur",
            "Récupérer la torche sacrée",
            "Rallumer la flamme des jeux",
        ),
    ],
    "enquete": [
        (
            "Un phonographe diffuse un appel au secours venu des caves.",
            "Identifier la voix enregistrée",
            "Rejoindre les caves de la maison",
            "Déverrouiller la porte de la cellule",
            "Évacuer la victime des caves",
        ),
        (
            "Un enfant est prisonnier du miroir de sa chambre. Il trace des mots sur la vitre. Un morceau du cadre manque.",
            "Déchiffrer le message de l’enfant",
            "Retrouver le fragment du cadre",
            "Réparer le cadre du miroir",
            "Libérer l’enfant du miroir",
        ),
        (
            "Un passager a disparu dans une gare condamnée.",
            "Identifier le train du disparu",
            "Rejoindre le quai fantôme",
            "Ouvrir le wagon verrouillé",
            "Ramener le passager dans la gare",
        ),
        (
            "Une photo datée de demain révèle que deux voleurs vont cambrioler une maison. Le bijou est encore sur place.",
            "Reconnaître la maison sur la photo",
            "Rejoindre la maison avant la nuit",
            "Empêcher les voleurs d’entrer",
            "Mettre le bijou à l’abri",
        ),
    ],
    "fantasy": [
        (
            "Un remède pour les malades du village est perdu dans la forêt pétrifiée.",
            "Repérer les traces de l’herboriste",
            "Rejoindre la clairière des statues",
            "Récupérer la fiole du remède",
            "Administrer le remède aux malades",
        ),
        (
            "Des brigands ont volé la couronne du roi.",
            "Repérer la piste des brigands",
            "Atteindre leur camp dans les bois",
            "Ouvrir le coffre des brigands",
            "Rendre la couronne au roi",
        ),
        (
            "Des mineurs sont prisonniers sous les glaces.",
            "Localiser les mineurs sous la glace",
            "Rejoindre le tunnel de secours",
            "Briser la paroi de glace",
            "Évacuer les mineurs du tunnel",
        ),
        (
            "Un dragon affamé bloque le pont du village.",
            "Identifier la nourriture du dragon",
            "Rassembler les provisions nécessaires",
            "Attirer le dragon loin du pont",
            "Guider les villageois de l’autre côté du pont",
        ),
    ],
}

# Les verbes et les cibles doivent correspondre. Observer une porte ne l'ouvre pas.
VERBS = (
    "identifi determin reconnai decouvr demasqu",
    "reper trouv retrouv localis discern detect suiv pist distingu",
    "rejoign rejoint rejoind atteign atteind travers emprunt remont dirig parcour march",
    "ouvr deverrouill debloc debloqu crochet forc bris cass defonc",
    "ramen sauv evacu liber delivr secour sort guid escort condui emmen tir extrai",
    "retir enlev ot elimin isol stopp bouch degag",
    "purifi nettoy filtr decontamin assain trait bouill",
    "recuper reprend repren saisi pren prend attrap trouv retrouv ramass collect rassembl",
    "repar restaur recoll replac remont assembl reconstitu fix",
    "allum rallum embras enflamm",
    "bloqu condamn barricad ferm",
    "mett met cach prote securis abrit",
    "administr donn distribu vers[eoa] soign guer",
    "rend remet remett rapport restitu offr",
    "attir appat eloign leurr detourn",
    "dechiffr decod tradui li[rs] compren",
)
TARGETS = (
    "enfant petit garcon fille gamin",
    "marin equipage naufrag",
    "poison tox venin substance",
    "eau puits liquide",
    "malad patient villageoi habitant",
    "remed fiole potion elixir medicament",
    "fragment morceau eclat",
    "trace empreinte piste",
    "passager disparu voyageur",
    "brigand bandit voleur",
    "cellule porte grille",
    "mineur prisonnier",
    "couronne diademe",
)


def matches(line, roots):
    return any(re.search(r"\b" + root + r"\w*\b", line) for root in roots)


def direct(text, goal):
    line = norm(text).strip(" .!")
    target = norm(goal).strip(" .!")
    if line == target:
        return True
    if (
        re.search(
            r"\b(?:pas|jamais|refus\w*|renonc\w*|excuse\w*|imagin\w*|songe\w*|hesit\w*|pens\w*|demande\w*|envisag\w*|pretend\w*|semblant|souhait\w*)\b",
            line,
        )
        or "?" in line
    ):
        return False
    # Une intention future, une question ou une observation ne vaut pas exécution.
    attempt = re.split(r"\b(?:pour|afin|avant|comment|si|demain|sans|apres avoir)\b", line)[0]
    verb, _, rest = target.partition(" ")
    roots = next(
        (v.split() for v in VERBS if verb.startswith(tuple(v.split()))), [verb.rstrip("re")]
    )
    # Ne pas confondre « je regarde l'enfant » et « je libère l'enfant ».
    if re.match(
        r"^(?:je |j['’])?(?:observ|regard|inspect|verifi|etudi|examin|parl|ecout|attend|cherch)\w*\b",
        attempt,
    ) and not re.search(r"\b(?:puis|ensuite|et je)\b", attempt):
        return False
    if not matches(attempt, roots):
        return False
    nouns = [
        n
        for n in re.findall(r"\w{3,}", rest)
        if n
        not in {
            "les",
            "des",
            "dans",
            "sur",
            "sous",
            "aux",
            "une",
            "leur",
            "son",
            "ses",
            "avec",
            "vers",
            "loin",
            "jusqu",
            "avant",
        }
    ]
    if not nouns:
        return False
    noun = nouns[0].removesuffix("s")
    synonyms = next(
        (group.split() for group in TARGETS if noun.startswith(tuple(group.split()))), [noun]
    )
    return matches(attempt, synonyms)
