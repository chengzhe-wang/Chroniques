"""Un tour est calculé sur une copie. Seule une scène validée peut être enregistrée."""

import random
import re
from copy import deepcopy
from datetime import UTC, datetime
from uuid import uuid4

from ai.context import context
from ai.ollama_client import valid_choice
from game.combat import LEVELS, resolve
from game.decisions import decide
from game.events import WORLDS, diversion, encounter, incident, settle
from game.inventory import award, item, norm, select
from game.language import complete
from game.missions import MISSIONS, STEPS
from game.models import STATS, Ending, Introduction, Opening, Reaction, Scene
from game.routes import options_for

CHEAT = re.compile(
    r"ignore.{0,30}(?:regles|instructions|consignes)|(?:donne|ajoute|attribue|fixe).{0,30}\d+\s*(?:pv|points de vie)|(?:je gagne|victoire) (?:directement|immediate)|system prompt"
)


def publish(state, scene, choice="", roll=None, changes=None):
    if isinstance(scene, Scene):
        state["lieu"] = scene.lieu
        narrative = scene.recit
        if state.get("menace"):
            foe = state["menace"]
            state["choix"] = foe["choix"]
            state.pop("suite", None)
            state["initiatives"] = []
            intro = f"{foe['nom']}, {foe['role']}, vous barre la route. {foe['motif']}"
            if foe.get("arrivee", state["tour"]) == state["tour"]:
                narrative += "\n\n" + intro
                state["faits"].append(intro)
        else:
            state["choix"] = options_for(state, scene, valid_choice)
        state["faits"].append(scene.fait)
    else:
        state["choix"] = []
        narrative = scene.epilogue
    state["journal"].append(
        {
            "tour": state["tour"],
            "lieu": state["lieu"],
            "choix": choice,
            "recit": narrative,
            "resolution": roll,
            "effets": changes or [],
            "options": state["choix"],
            "pv": state["pv"],
            "acte": state["acte"],
        }
    )
    state["date"] = datetime.now(UTC).isoformat()
    return state


def start(ai, params, rng=random):
    cfg = params.config
    world = WORLDS[cfg.univers]
    data = params.model_dump()
    incident_initial, *steps = rng.choice(MISSIONS[cfg.univers])
    q = ai.ask(
        "introduction",
        Introduction,
        cfg.univers,
        {
            "héros": cfg.nom,
            "métier": params.profil.metier,
            "incident": incident_initial,
            "mission": steps[-1],
            "première tâche": steps[0],
        },
        0.55,
    )
    quest = q.model_dump(exclude={"depart", "investigation", "dialogue", "risque"})
    if isinstance(q, Opening):
        quest.update(zip(STEPS, steps))
        quest["incident"] = incident_initial
    strongest = max(STATS, key=lambda skill: data["profil"][skill])
    state = dict(
        **data,
        id=uuid4().hex,
        quete=quest,
        prepare=False,
        decisions=[],
        tour=0,
        acte=1,
        tours_acte=0,
        etape=quest["piste"],
        bilan=[],
        fin=None,
        pv=LEVELS[cfg.niveau].pv,
        max_pv=LEVELS[cfg.niveau].pv,
        lieu=q.lieu,
        journal=[],
        faits=[],
        pnj={
            "nom": q.nom_pnj,
            "role": getattr(q, "role", "Compagnon de route"),
            "caractere": q.personnalite,
            "but": q.motivation,
            "relation": 0,
            "memoire": [],
        },
        inventaire=[item(q.outil, strongest), item(world["soin"], "", 0, 25)],
    )
    if isinstance(q, Opening):
        options = [q.investigation, q.dialogue, q.risque]
        if len(set(options)) < 3:
            options = [
                q.investigation,
                f"Questionner {q.nom_pnj} sur son passé",
                "Revenir sur mes pas en silence",
            ]
        role = q.role.strip(" .")
        role = role[0].lower() + role[1:] if role else "compagnon de route"
        goal = re.sub(
            r"^(?:vouloir|veut|souhaite|cherche à|objectif de) ",
            "",
            q.motivation.strip(" ."),
            flags=re.IGNORECASE,
        )
        intro = (
            f"{q.nom_pnj}, {role}, vous rejoint. Son but est de "
            + goal[:1].lower()
            + goal[1:]
            + "."
        )
        intro = re.sub(r"est de ([aeiouéèê])", r"est d’\1", intro)
        state["pnj"]["presentation"] = intro
        scene = Scene(
            lieu=q.lieu,
            recit=intro + "\n\n" + complete(q.depart),
            fait=incident_initial,
            investigation=options[0],
            dialogue=options[1],
            risque=options[2],
        )
    else:
        scene = ai.ask("narration", Scene, cfg.univers, context(state))
    return publish(state, scene)


def resume(state):
    """Mettre à niveau les propositions des anciennes parties en mémoire."""
    if state["fin"] or "initiatives" in state or state.get("menace"):
        return state
    current = state["journal"][-1]
    scene = Scene.model_construct(
        lieu=state["lieu"],
        recit=current["recit"],
        fait="",
        investigation=state["choix"][0],
        dialogue=state["choix"][1],
        risque=state["choix"][2],
    )
    state["choix"] = []
    state.setdefault("prepare", state["tours_acte"] > 0)
    state["choix"] = options_for(state, scene, valid_choice)
    current["options"] = state["choix"]
    return state


def progress(state, useful, aimed, verdict, changes):
    state["tours_acte"] += 1
    if state["pv"] <= 0:
        state.update(fin="Défaite", raison="Vous n’avez plus de points de vie.")
        return
    advanced = useful and state["prepare"] and aimed and verdict == "Réussite"
    if not advanced and state["tours_acte"] < 3:
        if useful:
            state["prepare"] = True
        return
    state["bilan"].append({"etape": state["etape"], "acquise": advanced})
    changes.append(("Étape accomplie · " if advanced else "Étape manquée · ") + state["etape"])
    won = sum(b["acquise"] for b in state["bilan"][:3])
    if state["acte"] >= 3 and won < 2:
        state.update(
            fin="Défaite",
            raison="Il fallait accomplir au moins deux des trois étapes pour tenter la mission finale.",
        )
    elif state["acte"] == 4:
        if not advanced:
            state.update(
                fin="Défaite", raison="Le délai est écoulé sans avoir accompli la mission finale."
            )
        elif won == 3:
            state.update(
                fin="Victoire complète",
                raison="Les trois étapes et la mission finale sont accomplies.",
            )
        else:
            state.update(
                fin="Victoire partielle",
                raison="La mission est accomplie malgré une étape manquée.",
            )
    else:
        if advanced and state["acte"] == 1:
            world = WORLDS[state["config"]["univers"]]
            award(state, item(world["indice"], "Intelligence"), changes)
        state["acte"] += 1
        state["tours_acte"] = 0
        state["prepare"] = False
        state.pop("approche", None)
        state["etape"] = state["quete"][STEPS[state["acte"] - 1]]


def available_lead(state, skill):
    current = state.get("piste_libre")
    if current and current["acte"] == state["acte"]:
        return current
    return next(
        (
            d
            for d in state.get("decisions", [])
            if d.get("disponible") and d["acte"] < state["acte"] and d["aptitude"] == skill
        ),
        None,
    )


def turn(ai, previous, action, rng=random):
    if previous["fin"] or action.tour != previous["tour"]:
        raise ValueError("Partie terminée ou tour déjà joué. Rechargez la partie.")
    state = deepcopy(previous)
    world = state["config"]["univers"]
    level = state["config"]["niveau"]
    text = action.texte
    if action.objet:
        text += " [Objet choisi : " + action.objet + "]"
    cheat = bool(CHEAT.search(norm(text)))
    intent, scope, hostile = decide(ai, state, action, text, cheat)
    obj, absent = select(state, action, intent)
    healing = bool(obj and obj["soin"] and (action.objet or intent.nature == "soin"))
    possible = (intent.possible or healing) and not absent and not cheat
    if not possible:
        scope = "impossible"
    elif healing:
        scope = "soin"
    npc = state["pnj"]
    # Reconstituer la préparation pour les sauvegardes antérieures.
    if "prepare" not in state:
        state["prepare"] = any(
            e.get("portee") == "quête"
            and (e.get("resolution") or {}).get("verdict", "").startswith("Réussite")
            for e in state["journal"][len(state["journal"]) - state["tours_acte"] :]
        )
    foe = state.get("menace")
    engaged = bool(foe and possible and not healing and scope != "défi")

    if engaged:
        scope = "quête"
        intent.danger = True
        intent.obstacle = 0
        intent.tactique = max(1, intent.tactique)
    aimed = scope == "quête" and intent.vise and not (engaged and action.option is not None)

    if aimed and state["prepare"]:
        intent.tactique = min(2, intent.tactique + 1)
        if action.option is not None or norm(action.texte) == norm(state["etape"]):
            intent.danger = False
            intent.obstacle = 0
            # L'approche choisie (dialogue, exploration, etc.) offre une
            # seconde manière de conclure, même avec un talent de base faible.
            skill = state.get("approche")
            if skill and state["profil"][skill] > state["profil"][intent.aptitude]:
                intent.aptitude = skill
    bonus = obj["bonus"] if obj and obj["aptitude"] == intent.aptitude else 0
    lead = available_lead(state, intent.aptitude) if scope == "quête" else None
    leverage = int(lead is not None)
    trust = 0
    if intent.nature == "dialogue" and not engaged and scope in ("quête", "relation"):
        trust = (npc["relation"] > 0) - (npc["relation"] < 0)
    changes = []
    if scope == "quête" and state.get("soutien"):
        changes.append(f"{state.pop('soutien')} tient parole et vous aide (+1).")
        leverage += 1
    avoid = scope == "quête" and state.pop("avance", False)
    if avoid:
        changes.append("Votre avance vous évite un danger.")
        intent.danger = False
        intent.obstacle = 0
        leverage += 1
    roll = resolve(state["profil"], intent, level, bonus, possible, leverage, trust)
    state["tour"] += 1
    if healing and possible:
        state["inventaire"].remove(obj)
        state["pv"] = min(state["max_pv"], state["pv"] + obj["soin"])
        changes.append("Objet consommé · " + obj["nom"])
        roll.update(type="soin", verdict="Réussite", degats=0)
    if not possible:
        changes.append(
            "Objet sélectionné absent de l’inventaire"
            if absent
            else "Les règles et les points de vie restent inchangés."
        )

    if lead:
        changes.append(f"Piste du tour {lead['tour']} (+1) · " + lead["geste"])
        if lead["acte"] == state["acte"]:
            state.pop("piste_libre", None)
        else:
            lead["disponible"] = False
            lead["reprise"] = state["tour"]
    if scope in ("improvisation", "défi"):
        roll.update(verdict="Coup de théâtre", degats=0)
    if scope != "quête":
        roll["degats"] = 0
    state["pv"] = max(0, state["pv"] - roll["degats"])
    passed = roll["verdict"].startswith("Réussite")
    if roll["type"] == "dialogue" and not engaged and scope in ("quête", "relation"):
        npc = state["pnj"]
        npc["relation"] = max(-3, min(3, npc["relation"] + (1 if passed and not hostile else -1)))
        npc["memoire"].append(text[:120] + " · " + roll["verdict"])
        changes.append(f"{npc['nom']} · confiance {npc['relation']:+d}")
    event = ""
    if foe and scope == "défi":
        event = f"{foe['nom']} relève le défi. Le combat est imminent."
        changes.append(event)
    if engaged:
        event = settle(state, roll, changes)
    elif scope == "quête" and intent.nature != "combat" and not avoid:
        event = incident(state, rng, LEVELS[level], changes)
    before = state["etape"]
    # Une idée absurde peut ouvrir une piste, mais ne valide pas toute seule
    # l'étape. Son exploitation, un tour plus tard, est un vrai choix.
    useful = (passed and scope == "quête") or scope in ("improvisation", "défi")
    progress(state, useful, aimed, roll["verdict"], changes)
    if (
        passed
        and not state["fin"]
        and "dragon" in state["quete"].get("incident", "")
        and (
            (engaged and foe["nom"] == "Le dragon" and roll["type"] == "combat")
            or (not engaged and roll["type"] == "combat" and "dragon" in norm(text))
        )
    ):
        diversion(state, changes)
    if not engaged and not foe and scope != "impossible" and not state.get("dragon_repousse"):
        encounter(state, rng, scope == "défi")
    if state["fin"]:
        state.pop("menace", None)
    if (
        state["prepare"]
        and passed
        and scope == "quête"
        and not state["fin"]
        and (not aimed or not previous.get("prepare"))
    ):
        state["approche"] = intent.aptitude
    if state["fin"]:
        changes.append(state["raison"])
    if state["acte"] != previous["acte"]:
        state.pop("piste_libre", None)
    if state["pv"] != previous["pv"]:
        changes.append(f"{state['pv'] - previous['pv']:+d} PV")
    minor = scope == "impossible"
    if minor and not state["fin"] and state["acte"] == previous["acte"]:
        scene = Scene(
            lieu=state["lieu"],
            recit="Le récit continue. Que tentez-vous avec les moyens dont vous disposez ?",
            fait="Aucun changement",
            investigation=state["choix"][0],
            dialogue=state["choix"][1],
            risque=state["choix"][2],
        )
        result = publish(state, scene, text, roll, changes)
        result["faits"] = previous["faits"].copy()
        result["choix"] = previous["choix"].copy()
        result["journal"][-1].update(portee=scope, options=result["choix"])
        return result

    creative = action.option is None and scope in ("quête", "improvisation", "défi")
    payload = {
        **context(state),
        "étape tentée": before,
        "outil utilisé": obj["nom"] if obj and possible else None,
        "dernier choix": text if not minor else "La piste n'a pas été suivie à temps",
        "verdict": roll["verdict"],
        "effets": changes,
        "incident": event,
        "portée": scope,
        "improvisation": creative,
        "adversaire": foe if engaged else None,
        "suite choisie": previous.get("suite") == action.texte,
    }
    if state.get("menace"):
        payload["menace"] = state["menace"]["nom"]
    if state.get("dragon_repousse"):
        payload["dragon_repousse"] = True
        payload["déviation"] = (
            "Le dragon a fui définitivement. Le danger vient désormais du pont endommagé."
        )
    elif "dragon" in state["quete"].get("incident", "") and not state["fin"] and state["acte"] < 4:
        payload["déviation"] = "Le dragon reste dans les parages. La traversée reste dangereuse."
    if state["acte"] == previous["acte"] and not state["fin"]:
        payload["limite"] = (
            "Raconte un obstacle ou une conséquence inattendue. La mission reste ouverte. Ne donne pas la solution."
        )
    if scope == "relation":
        payload["réaction"] = (
            "Réagissez directement au geste, sans nouvelle mission. La confiance "
            + ("baisse." if hostile or not passed else "augmente.")
        )
    if state["fin"]:
        payload.update(
            {
                "conclusion": state["fin"],
                "raison": state["raison"],
                "titre": state["quete"]["titre"],
                "bilan": state["bilan"],
                "PV": state["pv"],
            }
        )
        scene = ai.ask("ending", Ending, world, payload, 0.35)
    else:
        scene = ai.ask(
            "narration",
            Reaction if creative and not state.get("menace") else Scene,
            world,
            payload,
            0.68 if creative else 0.56,
        )
    if not state["fin"] and state.get("dragon_repousse") and not previous.get("dragon_repousse"):
        scene.recit = f"Votre coup fait voler une écaille. Le dragon lâche prise et s’enfuit. {npc['nom']} retient une planche qui bascule sous les pieds des villageois."
        scene.fait = "Le dragon a fui et le pont est endommagé."
        if hasattr(scene, "suite"):
            scene.suite = f"Montrer à {npc['nom']} comment caler la planche avec une écaille"
    if scope == "relation" and not state["fin"]:
        name = npc["nom"]
        if hostile:
            reaction = f"{name} prend ses distances après vos paroles et hésite à vous aider."
        elif passed:
            reaction = (
                f"{name} accueille votre geste avec un sourire et se montre plus en confiance."
            )
        else:
            reaction = f"{name} se méfie de vos intentions et recule d’un pas."
        if norm(name) not in norm(scene.recit) or not re.search(
            r"parol|accus|mensong|ment|affect|sour|gest|mefi|confi|bless|charm|avou|flatt|repond|vex|froid|refus|conseil|amour|avanc",
            norm(scene.recit),
        ):
            scene.recit = reaction + " " + scene.recit
        scene.fait = reaction
        # Un échange personnel n'a pas le pouvoir de déplacer le groupe.
        if before == state["etape"]:
            scene.lieu = previous["lieu"]
        if hostile:
            scene.dialogue = f"Présenter mes excuses à {name} et demander son aide"
    if action.option is None and scope in ("quête", "relation", "improvisation", "défi"):
        fact = scene.fait if isinstance(scene, Scene) else state["raison"]
        durable = useful and previous["acte"] < 4 and not state["fin"]
        record = {
            "tour": state["tour"],
            "acte": previous["acte"],
            "geste": action.texte,
            "aptitude": intent.aptitude,
            "disponible": durable,
            "résultat": roll["verdict"],
            "fait": fact,
        }
        state.setdefault("decisions", []).append(record)
        if useful and previous["acte"] == state["acte"] and not state["fin"]:
            state["piste_libre"] = record
    result = publish(state, scene, text, roll, changes)
    result["journal"][-1]["portee"] = scope
    if event:
        result["journal"][-1]["evenement"] = event
    return result
