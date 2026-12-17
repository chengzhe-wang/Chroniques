"""Contrôles du français des textes générés et des anciennes sauvegardes."""

import pytest

from game.language import clean, readable


@pytest.mark.parametrize(
    "original,expected",
    [
        ("Voici les maisons photographées.", "Voici les maisons photographiées."),
        ("La maison photographées", "La maison photographiée"),
        ("La maison photographée", "La maison photographiée"),
        ("Le bijou photographée", "Le bijou photographié"),
        ("Les objets photographiés", "Les objets photographiés"),
        ("Les maisons que j’ai photographiées.", "Les maisons que j’ai photographiées."),
        ("Une photographie de la rue.", "Une photographie de la rue."),
        ("Une maison qui se cambriole", "Une maison que des voleurs cambriolent"),
        (
            "Une photo montre une maison en train de se cambrioler.",
            "Une photo montre des voleurs en train de cambrioler une maison.",
        ),
        ("La maison se fait cambrioler.", "La maison se fait cambrioler."),
        ("Vous vous cachessez.", "Vous vous cachez."),
        ("Blanche vous a barre la route.", "Blanche vous a barré la route."),
        ("Une brume froid se forme.", "Une brume froide se forme."),
        ("Il se transforme en un silhouettes.", "Il se transforme en silhouettes."),
        (
            "Il préfère la tranquillité que le chassement.",
            "Il préfère la tranquillité à la chasse.",
        ),
        ("Le papier montre un chiffre : 12h30.", "Le papier indique 12 h 30."),
    ],
)
def test_proofread(original, expected):
    assert clean(original) == expected
    assert clean(expected) == expected


def test_reading_does_not_change_player_text_or_inventory():
    text = "Je dessine les maisons photographées."
    state = {
        "profil": {"portrait": "Un chat noir.", "metier": "Enquêteur"},
        "config": {"description": text},
        "lieu": "Paris",
        "etape": "Rejoindre la maison",
        "quete": {"histoire": "Une photo montre une maison qui se cambriole."},
        "pnj": {"nom": "Élodie", "but": "Aider", "caractere": "Discrète"},
        "journal": [
            {
                "lieu": "Paris",
                "recit": "Une brume froid.",
                "choix": text,
                "options": [],
                "effets": [],
            }
        ],
        "inventaire": [{"nom": "Maisons photographées"}],
        "choix": ["Observer les maisons photographées"],
        "bilan": [],
    }
    displayed = readable(state)
    assert displayed["choix"] == ["Observer les maisons photographiées"]
    assert displayed["journal"][0]["recit"] == "Une brume froide."
    assert displayed["journal"][0]["choix"] == text
    assert displayed["inventaire"] == state["inventaire"]
    assert displayed["config"] == state["config"]
    assert state["journal"][0]["recit"] == "Une brume froid."
