from pathlib import Path
from threading import Lock

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from ai.ollama_client import MODEL, GenerationError, LocalAI
from game import character, engine, storage
from game.language import readable
from game.models import Action, Config, Start

WEB = Path(__file__).parent / "static"
app = FastAPI(title="Chroniques")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])
app.mount("/static", StaticFiles(directory=WEB), name="static")
turn_lock = Lock()


@app.exception_handler(GenerationError)
async def generation_failed(request: Request, exc: GenerationError):
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.get("/")
def index():
    return FileResponse(WEB / "index.html")


@app.get("/api/statut")
def status():
    available = LocalAI().available()
    default = "qwen3:4b" if "qwen3:4b" in available else next(iter(available), "qwen3:4b")
    return {"modele": default, "pret": bool(available), "modeles": available}


@app.post("/api/personnage")
def profile(params: Config):
    return character.create(LocalAI(params.modele), params)


def visible(state):
    # Le joueur découvre les étapes à mesure qu'il avance.
    s = readable(state)
    for internal in ("initiatives", "suite", "prepare", "approche", "piste_libre"):
        s.pop(internal, None)
    q = s["quete"]
    s["quete"] = {k: q[k] for k in ("titre", "objectif", "piste", "lieu")}
    s["quete"]["histoire"] = q.get("histoire") or s["journal"][0]["recit"]
    return s


@app.post("/api/parties")
def new(params: Start):
    state = engine.start(LocalAI(params.config.modele), params)
    storage.save(state)
    return visible(state)


@app.get("/api/parties")
def games():
    return storage.summaries()


def lookup(key):
    try:
        return engine.resume(storage.load(key))
    except KeyError:
        raise HTTPException(404, "Sauvegarde introuvable ou illisible.")


@app.get("/api/parties/{key}")
def resume(key: str):
    return visible(lookup(key))


@app.post("/api/parties/{key}/actions")
def play(key: str, action: Action):
    with turn_lock:
        current = lookup(key)
        try:
            updated = engine.turn(LocalAI(current["config"].get("modele", MODEL)), current, action)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        storage.save(updated)
        return visible(updated)


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
