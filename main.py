import os
import sqlite3
import re
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from passlib.context import CryptContext
from pydantic import BaseModel, field_validator

load_dotenv()

SECRET_KEY: str = os.getenv("SECRET_KEY", "change-me-in-production")
ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
EXPIRARE_TOKEN_MINUTE: int = int(os.getenv("EXPIRARE_TOKEN_MINUTE", "30"))
DATABASE_PATH: str = os.getenv("DATABASE_PATH", "sarcini.db")

app = FastAPI(title="Task Manager API", version="1.0.0")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/autentificare")


# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

def get_db():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db() -> None:
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS utilizatori (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            parola_hash TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sarcini (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titlu TEXT NOT NULL,
            descriere TEXT,
            finalizata INTEGER DEFAULT 0,
            utilizator_id INTEGER NOT NULL,
            FOREIGN KEY (utilizator_id) REFERENCES utilizatori(id)
        )
    """)
    conn.commit()
    conn.close()


@app.on_event("startup")
def startup_event():
    init_db()


# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------

class UtilizatorInregistrare(BaseModel):
    email: str
    parola: str

    @field_validator("email")
    @classmethod
    def valideaza_email(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 5 or len(v) > 100:
            raise ValueError("Email-ul trebuie să aibă între 5 și 100 de caractere.")
        if "@" not in v:
            raise ValueError("Email-ul trebuie să conțină @.")
        parts = v.split("@")
        if len(parts) != 2 or "." not in parts[1]:
            raise ValueError("Email-ul trebuie să conțină un domeniu valid cu punct.")
        return v

    @field_validator("parola")
    @classmethod
    def valideaza_parola(cls, v: str) -> str:
        if len(v) < 8 or len(v) > 100:
            raise ValueError("Parola trebuie să aibă între 8 și 100 de caractere.")
        return v


class SarcinaCreare(BaseModel):
    titlu: str
    descriere: Optional[str] = None

    @field_validator("titlu")
    @classmethod
    def valideaza_titlu(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 1 or len(v) > 200:
            raise ValueError("Titlul trebuie să aibă între 1 și 200 de caractere.")
        return v

    @field_validator("descriere")
    @classmethod
    def valideaza_descriere(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and len(v) > 1000:
            raise ValueError("Descrierea nu poate depăși 1000 de caractere.")
        return v


class SarcinaActualizare(BaseModel):
    titlu: Optional[str] = None
    descriere: Optional[str] = None
    finalizata: Optional[int] = None

    @field_validator("titlu")
    @classmethod
    def valideaza_titlu(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if len(v) < 1 or len(v) > 200:
                raise ValueError("Titlul trebuie să aibă între 1 și 200 de caractere.")
        return v

    @field_validator("descriere")
    @classmethod
    def valideaza_descriere(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and len(v) > 1000:
            raise ValueError("Descrierea nu poate depăși 1000 de caractere.")
        return v


class SarcinaRaspuns(BaseModel):
    id: int
    titlu: str
    descriere: Optional[str]
    finalizata: int
    utilizator_id: int


class TokenRaspuns(BaseModel):
    access_token: str
    token_type: str


class UtilizatorCurent(BaseModel):
    id: int
    email: str


# ---------------------------------------------------------------------------
# Password helpers
# ---------------------------------------------------------------------------

def hash_parola(parola: str) -> str:
    return pwd_context.hash(parola)


def verifica_parola(parola: str, parola_hash: str) -> bool:
    return pwd_context.verify(parola, parola_hash)


# ---------------------------------------------------------------------------
# JWT helpers
# ---------------------------------------------------------------------------

def creeaza_token(date: dict) -> str:
    to_encode = date.copy()
    expira = datetime.now(timezone.utc) + timedelta(minutes=EXPIRARE_TOKEN_MINUTE)
    to_encode["exp"] = expira
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def obtine_utilizator_curent(
    token: str = Depends(oauth2_scheme),
    db: sqlite3.Connection = Depends(get_db),
) -> UtilizatorCurent:
    exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token invalid sau expirat.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: Optional[str] = payload.get("sub")
        if email is None:
            raise exc
    except jwt.PyJWTError:
        raise exc

    row = db.execute(
        "SELECT id, email FROM utilizatori WHERE email = ?", (email,)
    ).fetchone()
    if row is None:
        raise exc
    return UtilizatorCurent(id=row["id"], email=row["email"])


# ---------------------------------------------------------------------------
# Public endpoints
# ---------------------------------------------------------------------------

@app.post("/inregistrare", status_code=status.HTTP_201_CREATED)
def inregistrare(
    utilizator: UtilizatorInregistrare,
    db: sqlite3.Connection = Depends(get_db),
):
    existing = db.execute(
        "SELECT id FROM utilizatori WHERE email = ?", (utilizator.email,)
    ).fetchone()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Email-ul {utilizator.email} este deja înregistrat.",
        )
    parola_hash = hash_parola(utilizator.parola)
    db.execute(
        "INSERT INTO utilizatori (email, parola_hash) VALUES (?, ?)",
        (utilizator.email, parola_hash),
    )
    db.commit()
    return {"mesaj": f"Utilizatorul {utilizator.email} a fost înregistrat cu succes."}


@app.post("/autentificare", response_model=TokenRaspuns)
def autentificare(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: sqlite3.Connection = Depends(get_db),
):
    row = db.execute(
        "SELECT id, email, parola_hash FROM utilizatori WHERE email = ?",
        (form_data.username,),
    ).fetchone()
    if row is None or not verifica_parola(form_data.password, row["parola_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email sau parolă incorectă.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = creeaza_token({"sub": row["email"]})
    return {"access_token": token, "token_type": "bearer"}


# ---------------------------------------------------------------------------
# Protected task endpoints
# ---------------------------------------------------------------------------

@app.get("/sarcini", response_model=list[SarcinaRaspuns])
def lista_sarcini(
    doar_nefinalizate: bool = False,
    utilizator: UtilizatorCurent = Depends(obtine_utilizator_curent),
    db: sqlite3.Connection = Depends(get_db),
):
    if doar_nefinalizate:
        rows = db.execute(
            "SELECT id, titlu, descriere, finalizata, utilizator_id "
            "FROM sarcini WHERE utilizator_id = ? AND finalizata = 0",
            (utilizator.id,),
        ).fetchall()
    else:
        rows = db.execute(
            "SELECT id, titlu, descriere, finalizata, utilizator_id "
            "FROM sarcini WHERE utilizator_id = ?",
            (utilizator.id,),
        ).fetchall()
    return [dict(r) for r in rows]


@app.get("/sarcini/{sarcina_id}", response_model=SarcinaRaspuns)
def obtine_sarcina(
    sarcina_id: int,
    utilizator: UtilizatorCurent = Depends(obtine_utilizator_curent),
    db: sqlite3.Connection = Depends(get_db),
):
    row = db.execute(
        "SELECT id, titlu, descriere, finalizata, utilizator_id "
        "FROM sarcini WHERE id = ? AND utilizator_id = ?",
        (sarcina_id, utilizator.id),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sarcina nu a fost găsită.")
    return dict(row)


@app.post("/sarcini", response_model=SarcinaRaspuns, status_code=status.HTTP_201_CREATED)
def creeaza_sarcina(
    sarcina: SarcinaCreare,
    utilizator: UtilizatorCurent = Depends(obtine_utilizator_curent),
    db: sqlite3.Connection = Depends(get_db),
):
    cursor = db.execute(
        "INSERT INTO sarcini (titlu, descriere, utilizator_id) VALUES (?, ?, ?)",
        (sarcina.titlu, sarcina.descriere, utilizator.id),
    )
    db.commit()
    row = db.execute(
        "SELECT id, titlu, descriere, finalizata, utilizator_id FROM sarcini WHERE id = ?",
        (cursor.lastrowid,),
    ).fetchone()
    return dict(row)


@app.put("/sarcini/{sarcina_id}", response_model=SarcinaRaspuns)
def actualizeaza_sarcina(
    sarcina_id: int,
    date: SarcinaActualizare,
    utilizator: UtilizatorCurent = Depends(obtine_utilizator_curent),
    db: sqlite3.Connection = Depends(get_db),
):
    row = db.execute(
        "SELECT id, titlu, descriere, finalizata, utilizator_id "
        "FROM sarcini WHERE id = ? AND utilizator_id = ?",
        (sarcina_id, utilizator.id),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sarcina nu a fost găsită.")

    titlu = date.titlu if date.titlu is not None else row["titlu"]
    descriere = date.descriere if date.descriere is not None else row["descriere"]
    finalizata = date.finalizata if date.finalizata is not None else row["finalizata"]

    db.execute(
        "UPDATE sarcini SET titlu = ?, descriere = ?, finalizata = ? WHERE id = ?",
        (titlu, descriere, finalizata, sarcina_id),
    )
    db.commit()
    updated = db.execute(
        "SELECT id, titlu, descriere, finalizata, utilizator_id FROM sarcini WHERE id = ?",
        (sarcina_id,),
    ).fetchone()
    return dict(updated)


@app.patch("/sarcini/{sarcina_id}/finalizeaza", response_model=SarcinaRaspuns)
def finalizeaza_sarcina(
    sarcina_id: int,
    utilizator: UtilizatorCurent = Depends(obtine_utilizator_curent),
    db: sqlite3.Connection = Depends(get_db),
):
    row = db.execute(
        "SELECT id FROM sarcini WHERE id = ? AND utilizator_id = ?",
        (sarcina_id, utilizator.id),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sarcina nu a fost găsită.")

    db.execute("UPDATE sarcini SET finalizata = 1 WHERE id = ?", (sarcina_id,))
    db.commit()
    updated = db.execute(
        "SELECT id, titlu, descriere, finalizata, utilizator_id FROM sarcini WHERE id = ?",
        (sarcina_id,),
    ).fetchone()
    return dict(updated)


@app.delete("/sarcini/{sarcina_id}")
def sterge_sarcina(
    sarcina_id: int,
    utilizator: UtilizatorCurent = Depends(obtine_utilizator_curent),
    db: sqlite3.Connection = Depends(get_db),
):
    row = db.execute(
        "SELECT id FROM sarcini WHERE id = ? AND utilizator_id = ?",
        (sarcina_id, utilizator.id),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sarcina nu a fost găsită.")

    db.execute("DELETE FROM sarcini WHERE id = ?", (sarcina_id,))
    db.commit()
    return {"mesaj": f"Sarcina cu ID-ul {sarcina_id} a fost ștearsă."}


# ---------------------------------------------------------------------------
# Static files and frontend
# ---------------------------------------------------------------------------

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def frontend():
    return FileResponse("static/index.html")
