from game.models import STATS, Profile


def create(ai, config):
    p = ai.ask("character", Profile, config.univers, config.model_dump(), 0.6)
    # Préserver l'ordre des talents en corrigeant les erreurs de somme du modèle.
    values = {s: getattr(p, s) for s in STATS}
    while sum(values.values()) != 20:
        if sum(values.values()) > 20:
            values[max(values, key=values.get)] -= 1
        else:
            values[min(values, key=values.get)] += 1
    return p.model_copy(update=values)
