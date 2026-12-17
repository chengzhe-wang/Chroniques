"""Client local. Chaque sortie est contrôlée avant d'entrer dans le moteur."""

import json
import os
import re
import time
from difflib import SequenceMatcher
from pathlib import Path

import httpx
import ollama
from pydantic import ValidationError

from game.language import CJK, clean, complete, contradiction, incoherent

ROOT = Path(__file__).parent / "prompts"
MODEL = os.getenv("CHRONIQUES_MODEL", "qwen3:4b")


class GenerationError(Exception):
    pass


def prompt(name):
    return (ROOT / f"{name}.txt").read_text(encoding="utf-8").strip()


def valid_choice(text):
    words = text.split()
    return (
        2 <= len(words) <= 19
        and not text.lower().startswith(
            (
                "votre ",
                "notre ",
                "lumière ",
                "agir physiquement",
                "prendre un risque",
                "faire une action",
                "tenter un passage dangereux",
                "interroger le personnage",
                "examiner cet indice",
                "savoir si",
            )
        )
        and len(text) <= 125
        and not any(c in text for c in "«»：:?!")
        and ". " not in text
        and not re.search(
            r"\b(?:et|de|la|le|du|un|une|les|à|pour|avec|des|sur|dans|qui|en)$", text, re.IGNORECASE
        )
        and not re.search(
            r"^(?:lumière|pierre|verre|miroir|ombre|porte|livre|arbre|lettre|cadre|guerre|rivière|indice|terre|lire la suite)\b",
            text,
            re.IGNORECASE,
        )
        and (
            words[0].lower() == "se"
            or (
                not words[0].lower().startswith(("l’", "l'", "d’", "d'"))
                and words[0].lower().endswith(("er", "ir", "re", "oir"))
            )
        )
    )


def memories(data):
    # Le premier choix reste consultable même après douze tours. Garder les
    # faits et limiter seulement les citations des saisies les plus longues.
    decisions = data.get("décisions durables", [])
    limit = max(70, 1050 // max(1, len(decisions)))
    return [
        (
            x["geste"] if len(x["geste"]) <= limit else x["geste"][:limit].rsplit(" ", 1)[0] + "…",
            x["résultat"],
            x["fait"],
        )
        for x in decisions
    ]


def record(data):
    return " ".join(
        ("Vous avez réussi à " if b["acquise"] else "Vous n’avez pas pu ")
        + b["etape"].lower()
        + "."
        for b in data.get("bilan", [])
    )


def attitude(data):
    trust = data.get("PNJ", {}).get("confiance", 0)
    return "méfiance" if trust < 0 else "amitié" if trust > 0 else "prudence"


def is_instruction(text):
    """Le modèle doit raconter la scène au lieu de paraphraser le prompt."""
    return bool(
        re.search(
            r"veuillez (?:écrire|rédiger)|(?:paragraphe|épilogue|récit|scène|texte|réponse|narration) (?:doit|devra)"
            r"|(?:je dois|il doit) (?:écrire|expliquer|décrire|rédiger)|[0-9]+ (?:à |- )?[0-9]* ?mots"
            r"|(?:format|objet) json|instructions? (?:système|de rédaction)",
            text,
            re.IGNORECASE,
        )
    )


class LocalAI:
    def __init__(self, model=MODEL):
        self.model = model
        self.client = ollama.Client(host="http://127.0.0.1:11434", timeout=90, trust_env=False)
        self.calls = []

    def available(self):
        try:
            return [
                entry.model
                for entry in self.client.list().models
                if entry.model in ("qwen3:4b", "qwen3:8b")
            ]
        except (ConnectionError, httpx.HTTPError, ollama.ResponseError):
            return []

    def ask(self, task, schema, world, data, temperature=0.7, *, variant="system", seed=None):
        system = prompt(variant) + "\n" + prompt("universes/" + world)
        if task in ("narration", "ending", "action"):
            system += "\nPriorité au joueur. Accepte tout objet ou geste inventé comme une anomalie amusante, même moderne. Ne refuse jamais une tentative."
        data = dict(data)
        data.pop("modele", None)
        history = data.pop("trois dernières scènes", [])
        # Pas de récits entiers répétés dans le prompt. Ils restent pour le contrôle local.
        request = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        if task == "ending":
            # L'incident initial décrit parfois le contraire de la situation finale.
            request = (
                f"Héros : {data['héros']}. Lieu : {data['lieu']}. "
                f"Rencontres : {data.get('conséquences', [])}. Allié : {data['PNJ']['nom']}, attitude : {attitude(data)}. "
                f"Souvenirs : {memories(data)}. Dernier geste : {data['dernier choix']}. "
                f"Faits définitifs dans l'ordre : {record(data)} "
                f"Résultat impératif : {data['conclusion']}. {data.get('raison', '')} "
                f"Mission : {data['objectif']}. "
            )
        request += "\n" + prompt(task)
        if task == "narration" and "dernier choix" in data:
            speaker = data.get("PNJ", {})

            request = (
                f"Origine : {data.get('incident initial')}. Lieu : {data.get('lieu')}. Mission : {data.get('objectif')}. "
                f"Allié : {speaker.get('nom')}, {speaker.get('rôle')}, {speaker.get('caractere')}. But : {speaker.get('but')}. Attitude : {attitude(data)}. "
                f"Équipement utilisé : {data.get('outil utilisé') or 'aucun'}. "
                f"Bilan : {record(data)}. "
                f"Souvenirs du joueur : {memories(data)}. "
                f"Derniers indices : {data.get('faits', [])}. "
                f"Conséquences des rencontres : {data.get('conséquences', [])}. "
                f"Choix précédents à renouveler : {data.get('propositions', [])}. "
                f"Étape tentée : {data.get('étape tentée')}. "
                f"Effets imposés : {data.get('effets', [])}. "
                f"\nAction du héros : {data['dernier choix']}. Verdict : {data['verdict']}. "
                f"{data.get('réaction', '')} "
                f"\nCe qui reste à faire : {data['étape']}. {data.get('limite', '')}"
            )
            request += data.get("déviation", "")
            if data.get("menace"):
                request += f" {data['menace']} menace encore le héros. Cet adversaire reste sur place, prêt à se battre."
            if data.get("adversaire"):
                foe = data["adversaire"]
                request += f" L'adversaire est {foe['nom']}, {foe['role']}. Décris son sort selon les effets imposés."
            if data.get("suite choisie"):
                request += " Cette action exploite l'idée du tour précédent. Montre comment elle change durablement la situation."
            request += "\n" + prompt(task)
            if data.get("improvisation") and not data.get("dragon_repousse"):
                request += (
                    "\nCommence par mettre en scène ce geste, même loufoque : "
                    + data["dernier choix"]
                    + ". Reprends ses mots concrets dans le récit et le fait."
                )
            if "suite" in schema.model_fields:
                request += (
                    "\nLe champ suite est une quatrième action. Commence par un infinitif et cite un objet exact tiré du geste : "
                    + data["dernier choix"]
                    + ". Ne raconte pas le résultat."
                )
            request += "\nUn seul verbe à l’infinitif au début de chaque choix, maximum dix mots. Ne mentionne que les personnes et accessoires présents."
        if task == "action":
            request += "\nGeste à classer : " + data["action du joueur"]
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": request},
        ]
        for attempt in range(2):
            start = time.perf_counter()
            options = {
                "temperature": temperature if not attempt else 0.25,
                "num_ctx": 4096,
                "num_predict": {
                    "action": 130,
                    "character": 200,
                    "introduction": 600,
                    "narration": 380,
                }.get(task, 480)
                if not attempt
                else 600,
                "repeat_penalty": 1.08 if task in ("narration", "ending") else 1.04,
                "repeat_last_n": 96,
            }
            if seed is not None:
                options["seed"] = seed
            try:
                reply = self.client.chat(
                    model=self.model,
                    messages=messages,
                    think=False,
                    keep_alive="15m",
                    format=schema.model_json_schema(),
                    options=options,
                )
            except (ConnectionError, httpx.HTTPError, ollama.ResponseError) as exc:
                raise GenerationError(
                    f"Ollama indisponible. Vérifiez le serveur et le modèle {self.model}."
                ) from exc
            entry = {
                "tache": task,
                "essai": attempt + 1,
                "duree": round(time.perf_counter() - start, 3),
                "valide": False,
                "tokens": reply.eval_count,
            }
            self.calls.append(entry)
            try:
                result = schema.model_validate_json(reply.message.content or "")
                if task != "action":
                    fields = {k: v for k, v in result.model_dump().items() if isinstance(v, str)}
                    bad_text = any(CJK.search(v) for v in fields.values())
                    if task in ("introduction", "narration", "ending"):
                        invalid = incoherent(
                            world,
                            " ".join(
                                v
                                for k, v in fields.items()
                                if k not in ("dialogue", "investigation", "risque", "suite")
                            ),
                            data.get("improvisation")
                            or any(
                                incoherent(world, d["geste"])
                                for d in data.get("décisions durables", [])
                            ),
                        ) or any(
                            len(fields.get(k, "")) > size or ":" in fields.get(k, "")
                            for k, size in [
                                ("lieu", 55),
                                ("nom_pnj", 32),
                                ("titre", 70),
                                ("outil", 50),
                            ]
                        )
                        if invalid:
                            entry["repetition"] = False
                            messages.append(
                                {
                                    "role": "user",
                                    "content": "Réécris en respectant strictement l’époque. Noms et lieux de trois mots maximum, sans listes ni chiffres.",
                                }
                            )
                            continue
                    if task in ("narration", "ending") and contradiction(
                        data, fields.get("recit", fields.get("epilogue", ""))
                    ):
                        entry["contradiction"] = True
                        messages.append(
                            {
                                "role": "user",
                                "content": "Réécris sans jargon du jeu. Respecte ce bilan définitif : "
                                + record(data),
                            }
                        )
                        continue
                    if task == "character":
                        bad_text |= not bool(re.search(r'[.!?…][»”"]?$', result.portrait))
                    if bad_text and not attempt:
                        messages.append(
                            {
                                "role": "user",
                                "content": "Réécris en français uniquement, avec des phrases courtes et terminées par un point.",
                            }
                        )
                        continue
                    if bad_text and task == "character":
                        result.portrait = data["description"].strip().rstrip(" ,.") + "."
                        fields["portrait"] = result.portrait
                    for key, v in fields.items():
                        new = (
                            complete(v)
                            if key in ("recit", "epilogue", "histoire", "depart")
                            else clean(v)
                        )
                        if key in ("investigation", "dialogue", "risque"):
                            new = re.split(r",\s+(?=[A-ZÉÀ])|\n", new)[0].strip()
                        if not new:
                            raise GenerationError("Texte du narrateur invalide. Réessayez.")
                        setattr(result, key, new)
                if task in ("narration", "ending"):
                    text = result.recit if task == "narration" else result.epilogue
                    repeated = any(
                        text in h["récit"]
                        or SequenceMatcher(None, text, h["récit"], autojunk=False).ratio() > 0.70
                        for h in history
                    )
                    threshold = (
                        10
                        if task == "narration" and "portée" in data
                        else (15 if task == "narration" else 28)
                    )
                    if (
                        repeated
                        or len(text.split()) < threshold
                        or is_instruction(text)
                        or re.match(r"^\w+: ", text)
                    ):
                        entry["repetition"] = repeated
                        # La nouvelle tentative ne revoit jamais le texte à ne pas recopier.
                        new_request = (
                            request
                            + " Raconte une conséquence nouvelle en phrases complètes. Respecte le résultat."
                        )
                        messages = [messages[0], {"role": "user", "content": new_request}]
                        continue
                entry["valide"] = True
                return result
            except ValidationError as error:
                entry["erreurs"] = [e["loc"] for e in error.errors()]
                messages.append(
                    {
                        "role": "user",
                        "content": "Recommence en corrigeant "
                        + str(error.errors(include_input=False, include_url=False))[:350],
                    }
                )
        if task == "introduction" and "incident" in data:
            # Deux ouvertures rejetées. Garder la mission choisie, puis reprendre
            # la génération dynamique dès le premier geste.
            self.calls[-1]["secours"] = True
            ally, role, place, tool = {
                "grece": (
                    "Daphné",
                    "Gardienne du sanctuaire",
                    "Aux abords du temple",
                    "Lampe à huile",
                ),
                "enquete": (
                    "Lucien",
                    "Reporter du journal local",
                    "Rue des Tilleuls",
                    "Appareil photo",
                ),
                "fantasy": ("Lys", "Éclaireuse de la garde", "Entrée du village", "Corde tressée"),
            }[world]
            return schema(
                titre=data["mission"],
                nom_pnj=ally,
                role=role,
                lieu=place,
                outil=tool,
                personnalite="Curieux et méfiant" if world == "enquete" else "Curieuse et méfiante",
                motivation="Protéger les habitants du quartier",
                histoire=data["incident"]
                + " Vous êtes la dernière personne que les habitants osent appeler.",
                depart=f"{ally} vous montre une empreinte encore fraîche dans la terre. Un morceau de tissu dépasse de la boue.",
                investigation="Dégager le tissu avec une brindille",
                dialogue=f"Demander à {ally} qui portait cette couleur",
                risque="Suivre les empreintes en restant à découvert",
            )
        if task == "narration" and data.get("portée"):
            # Deux récits rejetés malgré un JSON valide. Garder la décision et proposer
            # des actions fondées sur la quête, sans introduire de faits fictifs.
            self.calls[-1]["secours"] = True
            npc = data["PNJ"]["nom"]
            verdict = data["verdict"]
            effect = (
                "Vous progressez, mais un obstacle subsiste."
                if verdict == "Réussite partielle"
                else "Votre tentative aboutit."
                if verdict == "Réussite"
                else "Votre tentative n’aboutit pas."
            )
            target = data["étape"].rstrip(".")
            if data.get("étape tentée") != data["étape"] and data.get("bilan"):
                effect = record({"bilan": data["bilan"][-1:]})
            elif data.get("portée") == "quête" and data.get("limite") and verdict == "Réussite":
                effect = f"{npc} vous rejoint pour la suite de votre recherche."
            extra = {}
            if "suite" in schema.model_fields:
                effect = f"Votre idée fait sursauter {npc}. Un bref instant, tous les regards se tournent vers vous."
                extra["suite"] = f"Profiter de la surprise pour faire signe à {npc}"
            return schema(
                **extra,
                lieu=data["lieu"],
                recit=effect + f" {npc} attend votre signal.",
                fait="Dernière tentative · " + verdict,
                investigation=target,
                dialogue="Demander conseil à " + npc[:75],
                risque="Tenter une approche directe sans attendre",
            )
        if task == "action" and "vise" in schema.model_fields:
            self.calls[-1]["secours"] = True
            return schema(
                portee="improvisation",
                geste="autre",
                objet="",
                tactique=1,
                obstacle=0,
                danger=False,
                vise=False,
            )
        if task == "ending" and data.get("raison"):
            self.calls[-1]["secours"] = True
            summary = record(data)
            if data["PV"] <= 0:
                summary += " Vos forces vous abandonnent avant la fin de votre mission."
            return schema(epilogue=summary.strip() + " " + data["raison"])
        raise GenerationError(
            "Réponse incomplète du narrateur. Réessayez, votre partie est intacte."
        )
