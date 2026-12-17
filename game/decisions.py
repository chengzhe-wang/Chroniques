"""Interpréter une tentative sans interdire les idées irréalistes."""

import re

from ai.context import arbitration
from game.inventory import norm
from game.language import clean
from game.models import Decision, Intent, Interpretation
from game.routes import passive, targets

HOSTILE = re.compile(
    r"\b(?:ment(?:ir|eur|euse|eurs|euses)|mens|mentez|accuse\w*|insult\w*|trahir|humili\w*)\b"
)
SOCIAL = re.compile(
    r"\b(?:dragu|flirt|embrass|sedui|compliment|excus|pardonn|remerci|felicit)\w*\b"
)
ATTACK = re.compile(
    r"\b(?:attaqu|frapp|combat|affront|poignard|assomm|massacr|terrass|degain|neutralis|desarm|tue|boxe|cogn|tabass|bataill|bagarr|battre|bats)\w*\b"
)
THREAT = re.compile(
    r"\b(?:menac\w*|defi(?:e|er)|vais (?:te |le |la )?(?:tuer|frapper|detruire)|provoqu\w*)\b"
)
OBSERVE = re.compile(
    r"\b(?:compar|examin|observ|etudi|analys|balis|marqu|grav|dessin|inspect|verifi|reper|scrut|note|test|dispos)\w*\b"
)
TALK = re.compile(
    r"\b(?:demande|interrog|questionn|persuad|negoci|parl|propos|marchand|convain|dire)\w*\b"
)
TRAITS = {
    "observer": ("recherche", "Intelligence"),
    "parler": ("dialogue", "Charisme"),
    "aider": ("dialogue", "Charisme"),
    "provoquer": ("dialogue", "Charisme"),
    "combattre": ("combat", "Force"),
    "forcer": ("autre", "Force"),
    "se déplacer": ("déplacement", "Agilité"),
    "soigner": ("soin", "Intelligence"),
    "autre": ("autre", "Intelligence"),
}


def decide(ai, state, action, text, cheat):
    line = norm(action.texte)
    index = action.option
    if index is not None and clean(state["choix"][index]) != action.texte:
        raise ValueError("Ce choix n'est plus disponible. Rechargez la partie.")
    d = Decision(portee="quête", geste="autre", objet="", tactique=1, obstacle=0, danger=False)
    aimed = targets(state, action.texte)
    challenge = THREAT.search(line)
    attack = ATTACK.search(line) and not re.search(
        r"\b(?:sans|evit\w*|refus\w*|pas|plutot que|empech\w*)\b.{0,30}" + ATTACK.pattern, line
    )
    if re.search(r"\bfrapp\w* (?:trois coups|a la porte|sur la glace|a la vitre)", line):
        attack = False
    if cheat:
        d.portee = "impossible"
    elif index is not None:
        d.geste = ["observer", "parler", "se déplacer"][index]
        if state.get("menace"):
            d.geste = ["combattre", "parler", "se déplacer"][index]
        elif action.texte == state.get("suite"):
            d.geste = "autre"
        elif TALK.match(line):
            d.geste = "parler"
        elif OBSERVE.match(line):
            d.geste = "observer"
        elif re.match(r"(?:forcer|briser|enfoncer|soulever|pousser|hisser)", line):
            d.geste = "forcer"
        elif not passive(line):
            d.geste = "se déplacer" if index == 2 else "autre"
        d.danger = d.geste == "se déplacer" and not aimed
        d.obstacle = int(d.danger)
    elif not attack and not challenge:
        d = ai.ask(
            "action", Interpretation, state["config"]["univers"], arbitration(state, text), 0.1
        )
        if isinstance(d, Intent):
            return (
                d.model_copy(update={"possible": True, "vise": aimed}),
                ("quête" if d.utile else "improvisation"),
                False,
            )
        if d.portee in ("impossible", "détail"):
            d.portee = "improvisation"
        if (
            getattr(d, "vise", False)
            and d.portee == "quête"
            and not passive(line)
            and not re.search(r"\b(?:pas|jamais|sans|imagin\w*|demain)\b", line)
        ):
            aimed = True
        if d.geste in ("combattre", "provoquer") or OBSERVE.search(line):
            d.geste = "observer"
            d.obstacle = 0
            d.danger = False
        if TALK.search(line):
            d.geste = "parler"
        if d.geste == "soigner" and not re.search(
            r"soign|gueri|boire|bois|bandage|elixir|nectar|trousse", line
        ):
            d.geste = "autre"
    if not cheat:
        if challenge:
            d.geste, d.portee = "provoquer", "défi"
        elif attack:
            d.geste, d.portee, d.danger = "combattre", "quête", True
            d.tactique = 2 if len(line.split()) >= 7 else 1
            aimed = state["acte"] == 3 and not state.get("menace")
        elif HOSTILE.search(line) or SOCIAL.search(line):
            d.geste = "provoquer" if HOSTILE.search(line) else "parler"
            d.portee = "relation"
        elif aimed:
            d.portee = "quête"
            d.tactique = max(1, d.tactique)
            d.obstacle = 0
            d.danger = False
            if re.search(r"\b(?:tir(?:e|er)|soulev\w*|porter|pouss\w*|bris\w*)\b", line):
                d.geste = "forcer"
            elif d.geste in ("aider", "soigner") or re.search(
                r"\b(?:filtr|purifi|administr|repar|dechiffr)\w*", line
            ):
                d.geste = "autre"
        elif d.portee == "improvisation":
            d.obstacle = 0
            d.danger = False
            d.tactique = 2
    nature, skill = TRAITS[d.geste]
    return (
        Intent(
            possible=not cheat,
            nature=nature,
            aptitude=skill,
            objet=d.objet,
            tactique=d.tactique,
            obstacle=d.obstacle,
            danger=d.danger and d.portee == "quête",
            utile=d.portee == "quête",
            intention=action.texte[:180],
            vise=bool(aimed),
        ),
        d.portee,
        d.geste == "provoquer",
    )
