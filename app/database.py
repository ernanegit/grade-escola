
# ═══════════════════════════════════════════════════════════
# database.py — Conexão com PostgreSQL
# ═══════════════════════════════════════════════════════════
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
import os

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://usuario:senha@localhost:5432/horarios_escolares"
)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,       # verifica conexão antes de usar
    pool_size=5,
    max_overflow=10,
    echo=False                # True para ver SQL no terminal
)

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)

class Base(DeclarativeBase):
    pass

def get_db():
    """Gerador de sessão — usar com 'with' ou como dependência FastAPI."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()