from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import httpx
import os

app = FastAPI(title="Score Service", version="1.0.0")

QUESTION_SERVICE_URL = os.getenv("QUESTION_SERVICE_URL", "http://question-service:8000")

# --- Modèles ---
class ScoreSubmit(BaseModel):
    player: str
    question_id: int
    answer: str

class ScoreEntry(BaseModel):
    player: str
    score: int
    total: int

# --- Base de données in-memory ---
scores_db: dict = {}   # { player: {"score": int, "total": int} }

# --- Routes ---
@app.get("/")
def root():
    return {"service": "score-service", "status": "running"}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/submit")
async def submit_answer(submission: ScoreSubmit):
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(
                f"{QUESTION_SERVICE_URL}/questions/check",
                json={"question_id": submission.question_id, "answer": submission.answer},
                timeout=5.0
            )
            resp.raise_for_status()
            result = resp.json()
        except httpx.RequestError:
            raise HTTPException(status_code=503, detail="Question service indisponible")

    player = submission.player
    if player not in scores_db:
        scores_db[player] = {"score": 0, "total": 0}

    scores_db[player]["total"] += 1
    if result["correct"]:
        scores_db[player]["score"] += 1

    return {
        "player": player,
        "correct": result["correct"],
        "correct_answer": result["correct_answer"],
        "score": scores_db[player]["score"],
        "total": scores_db[player]["total"],
    }

@app.get("/leaderboard", response_model=List[ScoreEntry])
def get_leaderboard():
    board = [
        ScoreEntry(player=p, score=v["score"], total=v["total"])
        for p, v in scores_db.items()
    ]
    return sorted(board, key=lambda x: x.score, reverse=True)

@app.get("/scores/{player}")
def get_player_score(player: str):
    if player not in scores_db:
        raise HTTPException(status_code=404, detail="Joueur non trouvé")
    return {"player": player, **scores_db[player]}

@app.delete("/scores/{player}")
def reset_player(player: str):
    if player not in scores_db:
        raise HTTPException(status_code=404, detail="Joueur non trouvé")
    scores_db[player] = {"score": 0, "total": 0}
    return {"message": f"Score de {player} remis à zéro"}