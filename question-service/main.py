from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import random
import os
import psycopg2
import psycopg2.extras

app = FastAPI(title="Question Service", version="1.0.0")

DB_HOST = os.getenv("DB_HOST", "postgres")
DB_NAME = os.getenv("DB_NAME", "quizdb")
DB_USER = os.getenv("DB_USER", "quizuser")
DB_PASS = os.getenv("DB_PASS", "quizpass")

def get_conn():
    return psycopg2.connect(host=DB_HOST, dbname=DB_NAME, user=DB_USER, password=DB_PASS)

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS questions (
            id SERIAL PRIMARY KEY,
            category VARCHAR(50),
            question TEXT,
            options TEXT[],
            correct_answer TEXT
        )
    """)
    cur.execute("SELECT COUNT(*) FROM questions")
    count = cur.fetchone()[0]
    if count == 0:
        questions = [
            ("science", "Quelle est la formule chimique de l'eau ?", ["H2O","CO2","O2","H2SO4"], "H2O"),
            ("science", "Combien de planètes dans le système solaire ?", ["7","8","9","10"], "8"),
            ("histoire", "En quelle année a eu lieu la Révolution française ?", ["1789","1750","1800","1776"], "1789"),
            ("histoire", "Qui était le premier président des États-Unis ?", ["Lincoln","Jefferson","Washington","Adams"], "Washington"),
            ("geo", "Quelle est la capitale de l'Australie ?", ["Sydney","Melbourne","Canberra","Brisbane"], "Canberra"),
            ("geo", "Quel est le plus long fleuve du monde ?", ["Amazone","Nil","Mississippi","Yangtsé"], "Nil"),
            ("tech", "Qui a créé Linux ?", ["Bill Gates","Linus Torvalds","Steve Jobs","Dennis Ritchie"], "Linus Torvalds"),
            ("tech", "Que signifie HTTP ?", ["HyperText Transfer Protocol","High Transfer Text Protocol","HyperText Type Protocol","Home Tool Transfer Protocol"], "HyperText Transfer Protocol"),
        ]
        for q in questions:
            cur.execute("INSERT INTO questions (category, question, options, correct_answer) VALUES (%s, %s, %s, %s)", q)
    conn.commit()
    cur.close()
    conn.close()

# --- Modèles ---
class Question(BaseModel):
    id: int
    category: str
    question: str
    options: List[str]
    correct_answer: str

class AnswerRequest(BaseModel):
    question_id: int
    answer: str

class AnswerResponse(BaseModel):
    correct: bool
    correct_answer: str

@app.on_event("startup")
def startup():
    init_db()

@app.get("/")
def root():
    return {"service": "question-service", "status": "running"}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/questions", response_model=List[Question])
def get_all_questions(category: Optional[str] = None):
    conn = get_conn()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    if category:
        cur.execute("SELECT * FROM questions WHERE category = %s", (category,))
    else:
        cur.execute("SELECT * FROM questions")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    if not rows:
        raise HTTPException(status_code=404, detail="Aucune question trouvée")
    return rows

@app.get("/questions/random", response_model=Question)
def get_random_question(category: Optional[str] = None):
    conn = get_conn()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    if category:
        cur.execute("SELECT * FROM questions WHERE category = %s ORDER BY RANDOM() LIMIT 1", (category,))
    else:
        cur.execute("SELECT * FROM questions ORDER BY RANDOM() LIMIT 1")
    row = cur.fetchone()
    cur.close()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Aucune question disponible")
    return row

@app.get("/questions/{question_id}", response_model=Question)
def get_question(question_id: int):
    conn = get_conn()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("SELECT * FROM questions WHERE id = %s", (question_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Question non trouvée")
    return row

@app.post("/questions/check", response_model=AnswerResponse)
def check_answer(answer: AnswerRequest):
    conn = get_conn()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("SELECT * FROM questions WHERE id = %s", (answer.question_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Question non trouvée")
    is_correct = row["correct_answer"].strip().lower() == answer.answer.strip().lower()
    return AnswerResponse(correct=is_correct, correct_answer=row["correct_answer"])

@app.get("/categories")
def get_categories():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT category FROM questions ORDER BY category")
    cats = [row[0] for row in cur.fetchall()]
    cur.close()
    conn.close()
    return {"categories": cats}
