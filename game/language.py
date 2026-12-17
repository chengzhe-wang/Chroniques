"""Nettoyage des sorties générées et lecture des anciennes parties sans les réécrire."""

import re
from copy import deepcopy

CJK = re.compile(r"[\u3400-\u9fff\uf900-\ufaff\U00020000-\U0002fa1f]+")
MARKS = re.compile(r"\\?\*+|__+|`+")
INITIAL = re.compile(r"(^|[.!?…][»”’\"]?\s+|\n|«\s*|^—\s*)([a-zà-öø-ÿœ])", re.MULTILINE)


# Corrections locales sûres sur les textes du narrateur. Un accord n'est
# imposé que lorsque le nom auquel il se rapporte est explicite.
CORRECTIONS = (
    (r"\bphotograph(ée?s?)\b", r"photographi\1"),
    (
        r"\bmontre (une|la) maison (?:en train de se cambrioler|qui se cambriole)\b",
        r"montre des voleurs en train de cambrioler \1 maison",
    ),
    (
        r"\bmaison(s?) (?:en train de se cambrioler|qui se cambriole(?:nt)?)\b",
        r"maison\1 que des voleurs cambriolent",
    ),
    (
        r"\b(maison|façade|porte|fenêtre|rue|scène|silhouette|victime)(s?) photographié(?:e?s?)\b",
        r"\1\2 photographiée\2",
    ),
    (
        r"\b(bijou|bâtiment|visage|suspect|lieu|objet)(s?) photographié(?:e?s?)\b",
        r"\1\2 photographié\2",
    ),
    (r"\bvous (?:vous )?cachessez\b", "vous vous cachez"),
    (r"\bvous a barre la route\b", "vous a barré la route"),
    (r"\ben un silhouettes\b", "en silhouettes"),
    (r"\bun silhouettes\b", "des silhouettes"),
    (r"\bbrume froid\b", "brume froide"),
    (r"\bpréfère la tranquillité que le chassement\b", "préfère la tranquillité à la chasse"),
    (r"\bcomme s[’'](une?)\b", r"comme si \1"),
    (r"\breflète les reflets des miroirs\b", "reflète les miroirs"),
    (r"\bmontre un chiffre\s*:\s*([0-2]?\d)\s*h\s*([0-5]\d)\b", r"indique \1 h \2"),
    (
        r"\bmanipuler le chiffre pour voir si c[’']est l[’']heure exacte\b",
        "Vérifier si l’heure indiquée est exacte",
    ),
    (r"\b(avoir|avez|a|ont) coudé (le bijou|la doublure|le tissu)\b", r"\1 cousu \2"),
    (r"\bce qui l[’']inquiète dans cette histoire du bijou à l[’']abri\b", "où cacher le bijou"),
    (
        r"\bce qui l[’']inquiète dans cette histoire de la maison photographiée\b",
        "si la maison sur la photo lui est familière",
    ),
    (
        r"\bnégocier un passage contre le secret sur sa présence\b",
        "négocier le passage contre mon silence",
    ),
)
CORRECTIONS = tuple(
    (re.compile(pattern, re.IGNORECASE), replacement) for pattern, replacement in CORRECTIONS
)


def proofread(text):
    for pattern, replacement in CORRECTIONS:
        text = pattern.sub(replacement, text)
    return text


def clean(text):
    text = MARKS.sub("", text)
    text = CJK.sub("", text.replace("avec une attention细致", "avec minutie"))
    # Certains modèles fusionnent deux phrases par un mot coupé suivi de deux-points.
    if re.search(r"\w: [A-ZÉÀÈ]", text):
        text = re.sub(
            r"\b(?:avant que|alors que|jusqu’à ce que|pour que) [^.!?]{1,45}\w: (?=[A-ZÉÀÈ])",
            ". ",
            text,
        )
    text = re.sub(r"[ \t]+([.,])", r"\1", text.strip())
    text = re.sub(r"[ \t]{2,}", " ", text)
    return INITIAL.sub(lambda m: m[1] + m[2].upper(), proofread(text))


def complete(text, fallback=""):
    """Garder les phrases terminées. Une virgule finale n'est pas une fin de phrase."""
    text = clean(text)
    if not re.search(r'[.!?…][»”"]?$', text):
        last = list(re.finditer(r'[.!?…][»”"]?(?=\s|$)', text))
        if last:
            text = text[: last[-1].end()]
        elif not text or text.endswith((",", ":", "-", " et", " de", " qui")):
            text = clean(fallback)
        if text and not text.endswith((".", "!", "?", "…", "»")):
            text = text.rstrip(", ") + "."
    if text.count("«") == text.count("»") + 1:
        text = text.rstrip() + " »"
    return text


def readable(original):
    """Ne pas normaliser les identifiants, les textes du joueur ni les clés d'objets."""
    s = deepcopy(original)
    s["profil"]["portrait"] = complete(s["profil"]["portrait"], s["config"]["description"])
    s["profil"]["metier"] = clean(s["profil"]["metier"])
    for key in ("titre", "objectif", "piste", "exploration", "confrontation", "histoire"):
        if key in s["quete"]:
            s["quete"][key] = clean(s["quete"][key])
    for key in ("lieu", "etape"):
        s[key] = clean(s[key])
    for k in ("nom", "caractere", "but", "presentation", "role"):
        if k in s["pnj"]:
            s["pnj"][k] = clean(s["pnj"][k])
    for i, e in enumerate(s["journal"]):
        # Un bouton rejoué dans le journal doit reprendre le même libellé.
        # Les actions libres, les noms et les identifiants restent inchangés.
        if i and e.get("choix") in original["journal"][i - 1].get("options", []):
            e["choix"] = clean(e["choix"])
        for k in ("lieu", "recit"):
            e[k] = clean(e[k])
        e["options"] = [clean(o) for o in e["options"]]
        e["effets"] = [clean(o) for o in e["effets"]]
    s["choix"] = [clean(o) for o in s["choix"]]
    for b in s["bilan"]:
        b["etape"] = clean(b["etape"])
    return s


def incoherent(world, text, creative=False):
    if re.search(
        r"\b\d+[.)]\s|\w:\s*[a-zà-ÿ]|\b(?:for|sph|vill|tem|gro|chât|miro|de la)\s*[:.]",
        text,
        re.IGNORECASE,
    ):
        return True
    if creative:
        return False
    if re.search(
        r"\b(?:smartphone|wifi|internet|numérique|ordinateur|écran tactile|laser)\w*\b",
        text,
        re.IGNORECASE,
    ):
        return True
    return world != "enquete" and bool(
        re.search(
            r"\b(?:usine|industri|pipeline|pollution|électri|moteur|automobile|laboratoire|chimique|plastique|pétrole|métro|train|police|téléphone)\w*\b|\b[12]\d{3}\b",
            text,
            re.IGNORECASE,
        )
    )


def contradiction(data, text):
    """Refuser les retours en arrière les plus visibles et le jargon des règles."""
    if re.search(
        r"\b(?:[+-]?\d+ PV|points? de vie|confiance (?:à|de|revient)|dernière étape|étape (?:manquée|accomplie)|score|victoire (?:partielle|complète))\b",
        text,
        re.IGNORECASE,
    ):
        return True
    if data.get("dragon_repousse") and re.search(
        r"dragon (?:est |reste |se |n.arriv|[a-zé]+ encore|s.approche|[a-zé]*menac|fond|revient|bloque|arrive|relève|attaque|rugit|grogne|revien|surgit|se dresse)",
        text,
        re.IGNORECASE,
    ):
        return True
    if data.get("menace") == "Le dragon" and re.search(
        r"pont (?:est |reste )?libre|dragon (?:a fui|s.enfuit|s.éloigne|part|est parti|est vaincu)|rassasié",
        text,
        re.IGNORECASE,
    ):
        return True
    done = {b["etape"] for b in data.get("bilan", []) if b["acquise"]}
    # Des phrases comme « vous aviez déchiffré » ne doivent pas transformer
    # un échec en réussite au moment de la conclusion.
    for step in data.get("bilan", []):
        verb = step["etape"].split()[0].lower()
        if not step["acquise"] and verb.endswith("er"):
            past = re.escape(verb[:-2] + "é")
            if re.search(
                r"\b(?:avez|aviez|ont|avait|avons) (?:déjà |enfin )?" + past + r"e?s?\b",
                text,
                re.IGNORECASE,
            ):
                return True
    if "Réparer le cadre du miroir" in done and re.search(
        r"(?:cadre|fragment|morceau)[^.!?]{0,28}(?:incomplet|manqu|bris[ée]|cass[ée])|manque (?:un|le) (?:morceau|fragment)",
        text,
        re.IGNORECASE,
    ):
        return True
    if "Récupérer la fiole du remède" in done and re.search(
        r"(?:remède|fiole) (?:est |reste )?(?:introuvable|perdu|à retrouver)", text, re.IGNORECASE
    ):
        return True
    if data.get("objectif") == "Libérer l’enfant du miroir":
        free = "Libérer l’enfant du miroir" in done
        if not free and re.search(
            r"enfant (?:est (?:enfin )?(?:libre|libéré|sauvé)|sort du miroir|retrouve sa famille)",
            text,
            re.IGNORECASE,
        ):
            return True
        if free and re.search(
            r"enfant (?:est|reste) (?:toujours )?(?:prisonnier|enfermé|piégé)", text, re.IGNORECASE
        ):
            return True
    return False
