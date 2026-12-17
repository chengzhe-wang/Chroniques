from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

World = Literal["grece", "enquete", "fantasy"]
Difficulty = Literal["Facile", "Normal", "Difficile"]
Short = Annotated[str, Field(min_length=1, max_length=180)]
Stat = Literal["Force", "Agilité", "Intelligence", "Charisme"]
STATS = list(Stat.__args__)


class Model(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class Config(Model):
    modele: Literal["qwen3:4b", "qwen3:8b"] = "qwen3:4b"
    nom: str = Field(min_length=1, max_length=32)
    univers: World
    niveau: Difficulty
    description: str = Field(min_length=1, max_length=600)


class Profile(Model):
    metier: Short
    portrait: str = Field(min_length=3, max_length=900)
    Force: int = Field(ge=1, le=10)
    Agilité: int = Field(ge=1, le=10)
    Intelligence: int = Field(ge=1, le=10)
    Charisme: int = Field(ge=1, le=10)


class Start(Model):
    config: Config
    profil: Profile

    @model_validator(mode="after")
    def budget(self):
        if sum(getattr(self.profil, s) for s in STATS) != 20:
            raise ValueError("Le total doit valoir 20.")
        return self


class Setting(Model):
    titre: Short
    nom_pnj: Short
    personnalite: Short
    motivation: Short
    lieu: Short
    outil: Short


class Quest(Setting):
    objectif: Short
    piste: Short
    exploration: Short
    confrontation: Short


class Intent(Model):
    possible: bool
    nature: Literal["combat", "dialogue", "recherche", "déplacement", "soin", "autre"]
    aptitude: Stat
    objet: str = Field(max_length=180)
    tactique: int = Field(ge=0, le=2)
    obstacle: int = Field(ge=0, le=2)
    danger: bool
    utile: bool
    intention: Short
    vise: bool = False


class Scene(Model):
    lieu: Short
    recit: str = Field(min_length=35, max_length=1800)
    fait: Short
    investigation: Short
    dialogue: Short
    risque: Short

    @model_validator(mode="after")
    def distinct(self):
        if len(set(self.choices())) < 3:
            raise ValueError("Trois actions différentes sont nécessaires.")
        return self

    def choices(self):
        return [self.investigation, self.dialogue, self.risque]


class Ending(Model):
    epilogue: str = Field(min_length=60, max_length=1800)


class Action(Model):
    option: int | None = Field(default=None, ge=0, le=2)
    tour: int = Field(ge=0, le=12)
    texte: str = Field(min_length=1, max_length=400)
    objet: str = Field(default="", max_length=180)


class Opening(Setting):
    role: Short = "Compagnon de route"
    histoire: str = Field(min_length=30, max_length=550)
    depart: str = Field(min_length=35, max_length=450)
    investigation: Short
    dialogue: Short
    risque: Short


class Decision(Model):
    portee: Literal["quête", "relation", "détail", "impossible", "improvisation", "défi"]
    geste: Literal[
        "observer",
        "parler",
        "aider",
        "provoquer",
        "combattre",
        "forcer",
        "se déplacer",
        "soigner",
        "autre",
    ]
    objet: str = Field(max_length=180)
    tactique: int = Field(ge=0, le=2)
    obstacle: int = Field(ge=0, le=2)
    danger: bool


class Interpretation(Decision):
    portee: Literal["quête", "relation", "improvisation"]
    vise: bool


class Reaction(Scene):
    suite: Short


class Introduction(Opening):
    role: Short
