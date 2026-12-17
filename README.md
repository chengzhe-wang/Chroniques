# Chroniques

Chroniques est un jeu d’aventure textuel en français. Décrivez votre héros, choisissez un univers et tentez une action parmi trois propositions ou écrivez la vôtre. Le narrateur tourne sur votre machine avec Ollama. Le jeu ne demande aucune clé d’API.

## Lancer le jeu

Prévoyez **Python 3.14**, la version utilisée pour les tests, [Ollama](https://ollama.com/download) et un navigateur. Lancez l’application Ollama. Si vous utilisez uniquement le terminal, laissez `ollama serve` tourner dans une autre fenêtre. Une connexion Internet est nécessaire pour télécharger le code, les dépendances et le modèle.

```bash
git clone https://github.com/chengzhe-wang/Chroniques.git
cd Chroniques
ollama pull qwen3:4b
```

Si le projet est déjà sur votre machine, ouvrez un terminal à la racine du dossier qui contient `main.py` et téléchargez le modèle si nécessaire.

### macOS et Linux

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

### Windows avec PowerShell

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Ouvrez [Chroniques sur le port 8000](http://127.0.0.1:8000/). Arrêtez le serveur avec **Ctrl+C**. Pour les lancements suivants sur macOS, un double-clic sur `Jouer.command` utilise le dossier `.venv` et ouvre le navigateur.

Les commandes ci-dessous utilisent le Python de l’environnement virtuel. Sous Windows, remplacez `python` par `.\.venv\Scripts\python.exe` si vous ne l’avez pas activé.

## Jouer une aventure

1. Choisissez la mythologie grecque, l’enquête paranormale ou la fantasy médiévale. Renseignez un nom, un portrait et une difficulté.
2. Consultez la fiche générée. Le moteur répartit 20 points entre Force, Agilité, Intelligence et Charisme. Vous pouvez générer une autre fiche avant de partir.
3. Lisez le prologue. Au fil des quatre actes, explorez, négociez ou affrontez une menace. Sélectionnez un outil avant d’agir pour profiter de son bonus. Un soin consomme un tour.
4. Essayez une action libre comme « Je projette des ombres de dragons sur le mur pour détourner l’attention du gardien ». Une idée peut modifier les choix suivants ou servir de piste plus tard.

Chaque acte dure deux ou trois tours. Il faut préparer une approche, puis réussir une action qui résout le problème. Réussir deux des trois premières étapes donne accès au dénouement. Si l’objectif final est atteint, la victoire est partielle avec deux étapes et complète avec trois. La partie peut se terminer plus tôt en cas de défaite, notamment à zéro point de vie.

Les parties sont enregistrées automatiquement dans `saves/`. Les fichiers JSON contiennent aussi les actions personnelles. Le dépôt les ignore. La variable `CHRONIQUES_SAVES` permet de choisir un autre dossier avant de lancer `main.py`.

## Organisation du code

| Élément | Rôle |
| --- | --- |
| [main.py](main.py) | API FastAPI locale, contrôle des tours et accès aux parties |
| [static/](static/) | Interface en HTML, CSS et JavaScript, paysages en SVG |
| [game/](game/) | Missions, progression, personnages, combats, inventaire et sauvegardes |
| [ai/](ai/) | Contexte, prompts, appels à Ollama et validation des réponses JSON |
| [tests/](tests/) | Tests automatisés du jeu |

Le moteur propose douze situations de départ, quatre par univers. Python conserve les faits de jeu et décide de l’issue. Le modèle invente les scènes, les dialogues et les conséquences narratives. Des erreurs de langue ou de continuité restent possibles.

## Lancer les tests

```bash
python -m pytest -q
```

Cette commande fonctionne sans Ollama. Le workflow GitHub Actions exécute les tests et vérifie la syntaxe JavaScript.

## Dépannage

- **Narrateur indisponible** — Vérifiez `ollama list` et [le statut du jeu](http://127.0.0.1:8000/api/statut). Ollama doit répondre sur `127.0.0.1:11434`.
- **Génération lente** — Choisissez Qwen3 4B. Le premier appel peut inclure le chargement du modèle. Pour essayer le modèle plus volumineux, exécutez `ollama pull qwen3:8b` et sélectionnez-le à la création du personnage.
- **Port 8000 occupé** — Lancez `python -m uvicorn main:app --host 127.0.0.1 --port 8010` puis ouvrez [le port 8010](http://127.0.0.1:8010/).
