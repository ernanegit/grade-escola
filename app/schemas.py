
"""
INTEGRAÇÃO OR-TOOLS + SQLALCHEMY
=================================
Estrutura de arquivos:
    app/
    ├── database.py        ← conexão e sessão
    ├── models.py          ← modelos ORM (espelham o schema)
    ├── schemas.py         ← dataclasses para o solver
    ├── loader.py          ← carrega dados do DB para o solver
    ├── solver.py          ← motor OR-Tools
    └── persister.py       ← salva resultado no DB

Dependências:
    pip install ortools sqlalchemy psycopg2-binary python-dotenv
"""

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


# ═══════════════════════════════════════════════════════════
# models.py — Modelos ORM (espelham exatamente o schema)
# ═══════════════════════════════════════════════════════════
from sqlalchemy import (
    Column, Integer, String, Text, Boolean, Numeric,
    DateTime, Time, ForeignKey, UniqueConstraint, func
)
from sqlalchemy.orm import relationship

class Escola(Base):
    __tablename__ = "escola"
    id            = Column(Integer, primary_key=True, autoincrement=True)
    nome          = Column(String(200), nullable=False)
    cnpj          = Column(String(18), unique=True)
    endereco      = Column(Text)
    ativo         = Column(Boolean, default=True)
    criado_em     = Column(DateTime, default=func.now())
    atualizado_em = Column(DateTime, default=func.now(), onupdate=func.now())

    turmas        = relationship("Turma",       back_populates="escola", cascade="all, delete")
    professores   = relationship("Professor",   back_populates="escola", cascade="all, delete")
    disciplinas   = relationship("Disciplina",  back_populates="escola", cascade="all, delete")
    configs       = relationship("ConfigGrid",  back_populates="escola", cascade="all, delete")
    restricoes    = relationship("RestricaoHorario", back_populates="escola", cascade="all, delete")


class Turma(Base):
    __tablename__ = "turma"
    __table_args__ = (
        UniqueConstraint("escola_id", "ano_serie", "complemento", "turno", name="uq_turma"),
    )
    id          = Column(Integer, primary_key=True, autoincrement=True)
    escola_id   = Column(Integer, ForeignKey("escola.id", ondelete="CASCADE"), nullable=False)
    ano_serie   = Column(Integer, nullable=False)
    complemento = Column(String(5), nullable=False)
    turno       = Column(String(20), nullable=False)
    num_alunos  = Column(Integer)
    ativo       = Column(Boolean, default=True)

    escola   = relationship("Escola",  back_populates="turmas")
    lotacoes = relationship("Lotacao", back_populates="turma")


class Disciplina(Base):
    __tablename__ = "disciplina"
    __table_args__ = (
        UniqueConstraint("escola_id", "codigo", name="uq_disc_codigo"),
    )
    id        = Column(Integer, primary_key=True, autoincrement=True)
    escola_id = Column(Integer, ForeignKey("escola.id", ondelete="CASCADE"), nullable=False)
    nome      = Column(String(100), nullable=False)
    codigo    = Column(String(20))
    area      = Column(String(50))
    cor_hex   = Column(String(7), default="#4A90D9")

    escola   = relationship("Escola",  back_populates="disciplinas")
    lotacoes = relationship("Lotacao", back_populates="disciplina")


class Professor(Base):
    __tablename__ = "professor"
    id            = Column(Integer, primary_key=True, autoincrement=True)
    escola_id     = Column(Integer, ForeignKey("escola.id", ondelete="CASCADE"), nullable=False)
    nome          = Column(String(200), nullable=False)
    cpf           = Column(String(14), unique=True)
    email         = Column(String(200))
    ch_mensal_max = Column(Numeric(5, 1), nullable=False)
    ch_aula_pct   = Column(Numeric(5, 2), default=80.00)
    ch_plan_pct   = Column(Numeric(5, 2), default=20.00)
    ativo         = Column(Boolean, default=True)
    criado_em     = Column(DateTime, default=func.now())

    escola          = relationship("Escola",    back_populates="professores")
    lotacoes        = relationship("Lotacao",   back_populates="professor")
    disponibilidade = relationship("DisponibilidadeProfessor", back_populates="professor",
                                   cascade="all, delete")


class DisponibilidadeProfessor(Base):
    __tablename__ = "disponibilidade_professor"
    __table_args__ = (
        UniqueConstraint("professor_id", "dia_semana", "tempo_ordem", name="uq_disp"),
    )
    id           = Column(Integer, primary_key=True, autoincrement=True)
    professor_id = Column(Integer, ForeignKey("professor.id", ondelete="CASCADE"), nullable=False)
    dia_semana   = Column(Integer, nullable=False)   # 0=Seg..4=Sex
    tempo_ordem  = Column(Integer, nullable=False)   # 0=1º tempo...
    disponivel   = Column(Boolean, default=True)

    professor = relationship("Professor", back_populates="disponibilidade")


class Lotacao(Base):
    __tablename__ = "lotacao"
    __table_args__ = (
        UniqueConstraint("professor_id", "turma_id", "disciplina_id", "ano_letivo",
                         name="uq_lotacao"),
    )
    id            = Column(Integer, primary_key=True, autoincrement=True)
    escola_id     = Column(Integer, ForeignKey("escola.id",      ondelete="CASCADE"), nullable=False)
    professor_id  = Column(Integer, ForeignKey("professor.id",   ondelete="CASCADE"), nullable=False)
    turma_id      = Column(Integer, ForeignKey("turma.id",       ondelete="CASCADE"), nullable=False)
    disciplina_id = Column(Integer, ForeignKey("disciplina.id",  ondelete="CASCADE"), nullable=False)
    aulas_semana  = Column(Integer, nullable=False)
    ano_letivo    = Column(Integer, nullable=False)
    ativo         = Column(Boolean, default=True)

    escola      = relationship("Escola",     back_populates="lotacoes"   if hasattr(Escola, "lotacoes") else [])
    professor   = relationship("Professor",  back_populates="lotacoes")
    turma       = relationship("Turma",      back_populates="lotacoes")
    disciplina  = relationship("Disciplina", back_populates="lotacoes")
    slots       = relationship("SlotAlocado", back_populates="lotacao", cascade="all, delete")


class ConfigGrid(Base):
    __tablename__ = "config_grid"
    __table_args__ = (
        UniqueConstraint("escola_id", "turno", "ano_letivo", name="uq_config"),
    )
    id                   = Column(Integer, primary_key=True, autoincrement=True)
    escola_id            = Column(Integer, ForeignKey("escola.id", ondelete="CASCADE"), nullable=False)
    turno                = Column(String(20), nullable=False)
    ano_letivo           = Column(Integer, nullable=False)
    dias_letivos         = Column(String(20), default="0,1,2,3,4")
    num_tempos_dia       = Column(Integer, nullable=False, default=5)
    duracao_tempo_min    = Column(Integer, default=50)
    intervalo_apos_tempo = Column(Integer, default=2)
    horario_inicio       = Column(Time)
    ativo                = Column(Boolean, default=True)

    escola   = relationship("Escola",  back_populates="configs")
    horarios = relationship("Horario", back_populates="config_grid")


class RestricaoHorario(Base):
    __tablename__ = "restricao_horario"
    id        = Column(Integer, primary_key=True, autoincrement=True)
    escola_id = Column(Integer, ForeignKey("escola.id", ondelete="CASCADE"), nullable=False)
    tipo      = Column(String(60), nullable=False)
    parametros = Column(Text, default="{}")
    hard      = Column(Boolean, default=True)
    peso      = Column(Integer, default=1)
    ativo     = Column(Boolean, default=True)
    descricao = Column(Text)

    escola = relationship("Escola", back_populates="restricoes")


class Horario(Base):
    __tablename__ = "horario"
    id               = Column(Integer, primary_key=True, autoincrement=True)
    escola_id        = Column(Integer, ForeignKey("escola.id",      ondelete="CASCADE"), nullable=False)
    config_grid_id   = Column(Integer, ForeignKey("config_grid.id"), nullable=False)
    ano_letivo       = Column(Integer, nullable=False)
    status           = Column(String(20), default="rascunho")
    penalidade_total = Column(Numeric(10, 2))
    tempo_solver_seg = Column(Numeric(8, 3))
    gerado_em        = Column(DateTime, default=func.now())
    publicado_em     = Column(DateTime)

    config_grid = relationship("ConfigGrid", back_populates="horarios")
    slots       = relationship("SlotAlocado", back_populates="horario", cascade="all, delete")


class SlotAlocado(Base):
    __tablename__ = "slot_alocado"
    __table_args__ = (
        UniqueConstraint("horario_id", "lotacao_id", "dia_semana", "tempo_ordem", name="uq_slot"),
    )
    id             = Column(Integer, primary_key=True, autoincrement=True)
    horario_id     = Column(Integer, ForeignKey("horario.id",  ondelete="CASCADE"), nullable=False)
    lotacao_id     = Column(Integer, ForeignKey("lotacao.id"), nullable=False)
    dia_semana     = Column(Integer, nullable=False)
    tempo_ordem    = Column(Integer, nullable=False)
    editado_manual = Column(Boolean, default=False)

    horario = relationship("Horario", back_populates="slots")
    lotacao = relationship("Lotacao", back_populates="slots")


# ═══════════════════════════════════════════════════════════
# schemas.py — Dataclasses intermediárias (DB → Solver)
# Isolam o solver do ORM: o solver nunca toca no banco.
# ═══════════════════════════════════════════════════════════
from dataclasses import dataclass, field

@dataclass
class LotacaoData:
    """Representa uma lotação já carregada do banco."""
    lotacao_id:     int
    professor_id:   int
    professor_nome: str
    turma_id:       int
    turma_nome:     str
    disciplina_id:  int
    disciplina_cod: str
    aulas_semana:   int

@dataclass
class ConfigData:
    """Parâmetros da grade de horários."""
    config_id:           int
    dias:                list[int]          # ex: [0,1,2,3,4]
    num_tempos_dia:      int
    # Disponibilidade: dict[(professor_id, dia, tempo)] = bool
    disponibilidade:     dict = field(default_factory=dict)
    # Restrições extras do banco
    max_aulas_disc_dia:  int = 2
    max_consec_mesma:    int = 2
    restricoes_soft:     list = field(default_factory=list)