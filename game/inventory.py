import re
import unicodedata


def norm(text):
    return "".join(
        c for c in unicodedata.normalize("NFD", text.casefold()) if unicodedata.category(c) != "Mn"
    ).strip()


def item(name, stat, bonus=2, heal=0):
    return {"nom": name, "aptitude": stat, "bonus": bonus, "soin": heal}


def find(state, name):
    return next((o for o in state["inventaire"] if norm(o["nom"]) == norm(name)), None)


def select(state, action, intent):
    # Le sélecteur explicite est prioritaire. Un objet fictif ne donne aucun bonus.
    explicit = action.objet or next(
        (o["nom"] for o in state["inventaire"] if norm(o["nom"]) in norm(action.texte)), ""
    )
    requested = explicit or intent.objet
    if not explicit and norm(requested) in {"", "aucun", "aucune", "rien", "null", "none", "n/a"}:
        return None, False
    obj = find(state, requested)
    if not obj and requested:
        name = re.sub(r"^(?:un |une |mon |ma |le |la |l[’'])", "", norm(requested))
        obj = find(state, name)
    # Seul le sélecteur de l'interface exige de posséder l'objet. On peut
    # toujours inventer un accessoire dans le récit, sans bonus d'équipement.
    return obj, bool(action.objet and not obj)


def award(state, obj, changes):
    if not find(state, obj["nom"]):
        state["inventaire"].append(obj)
        changes.append("Objet obtenu · " + obj["nom"])
