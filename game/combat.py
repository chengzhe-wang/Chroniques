"""Le hasard ne participe jamais à la résolution d'un geste."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Rules:
    pv: int
    seuil: int
    degats: int
    alea: float


LEVELS = {
    "Facile": Rules(120, 4, 10, 0.45),
    "Normal": Rules(100, 5, 15, 0.55),
    "Difficile": Rules(80, 6, 20, 0.65),
}


def resolve(profile, intent, level, bonus, possible=True, piste=0, confiance=0):
    rules = LEVELS[level]
    value = profile[intent.aptitude]
    score = value + intent.tactique + bonus + piste + confiance
    threshold = rules.seuil + intent.obstacle
    result = (
        "Impossible"
        if not possible
        else "Réussite"
        if score >= threshold
        else "Réussite partielle"
        if score == threshold - 1
        else "Échec"
    )
    damage = 0
    if intent.danger or intent.nature == "combat":
        if result == "Échec":
            damage = rules.degats
        if result == "Réussite partielle":
            damage = (rules.degats + 1) // 2
    return {
        "verdict": result,
        "aptitude": intent.aptitude,
        "base": value,
        "tactique": intent.tactique,
        "bonus": bonus,
        "score": score,
        "piste": piste,
        "confiance": confiance,
        "seuil": threshold,
        "degats": damage,
        "type": intent.nature,
    }
