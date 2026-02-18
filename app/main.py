from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import Base, engine, get_db
from app.models import (
    Escola, Turma, Disciplina, Professor,
    Lotacao, ConfigGrid, RestricaoHorario,
    Horario, SlotAlocado, DisponibilidadeProfessor,
)
from app.schemas_api import (
    EscolaCreate, EscolaOut,
    TurmaCreate, TurmaOut,
    DisciplinaCreate, DisciplinaOut,
    ProfessorCreate, ProfessorOut,
    LotacaoCreate, LotacaoOut,
    ConfigGridCreate, ConfigGridOut,
    RestricaoCreate, RestricaoOut,
    DisponibilidadeCreate, DisponibilidadeOut,
    GerarHorarioRequest, HorarioOut,
    GradeSlot,
)
from app.solver_runner import gerar_horario

# Cria as tabelas no banco ao iniciar (apenas dev)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="API de Horários Escolares",
    description="Geração automática de horários para EF2 com OR-Tools",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ═══════════════════════════════════════════════════════════
# ESCOLAS
# ═══════════════════════════════════════════════════════════

@app.post("/escolas/", response_model=EscolaOut, status_code=201, tags=["Escolas"])
def criar_escola(payload: EscolaCreate, db: Session = Depends(get_db)):
    try:
        escola = Escola(**payload.model_dump())
        db.add(escola)
        db.commit()
        db.refresh(escola)
        return escola
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="CNPJ já cadastrado.")


@app.get("/escolas/", response_model=list[EscolaOut], tags=["Escolas"])
def listar_escolas(db: Session = Depends(get_db)):
    return db.query(Escola).filter_by(ativo=True).all()


@app.get("/escolas/{escola_id}", response_model=EscolaOut, tags=["Escolas"])
def buscar_escola(escola_id: int, db: Session = Depends(get_db)):
    escola = db.query(Escola).filter_by(id=escola_id).first()
    if not escola:
        raise HTTPException(status_code=404, detail="Escola não encontrada")
    return escola


# ═══════════════════════════════════════════════════════════
# TURMAS
# ═══════════════════════════════════════════════════════════

@app.post("/turmas/", response_model=TurmaOut, status_code=201, tags=["Turmas"])
def criar_turma(payload: TurmaCreate, db: Session = Depends(get_db)):
    turma = Turma(**payload.model_dump())
    db.add(turma)
    db.commit()
    db.refresh(turma)
    return turma


@app.get("/turmas/", response_model=list[TurmaOut], tags=["Turmas"])
def listar_turmas(escola_id: int, db: Session = Depends(get_db)):
    return db.query(Turma).filter_by(escola_id=escola_id, ativo=True).all()


@app.get("/turmas/{turma_id}", response_model=TurmaOut, tags=["Turmas"])
def buscar_turma(turma_id: int, db: Session = Depends(get_db)):
    turma = db.query(Turma).filter_by(id=turma_id).first()
    if not turma:
        raise HTTPException(status_code=404, detail="Turma não encontrada")
    return turma


# ═══════════════════════════════════════════════════════════
# DISCIPLINAS
# ═══════════════════════════════════════════════════════════

@app.post("/disciplinas/", response_model=DisciplinaOut, status_code=201, tags=["Disciplinas"])
def criar_disciplina(payload: DisciplinaCreate, db: Session = Depends(get_db)):
    disc = Disciplina(**payload.model_dump())
    db.add(disc)
    db.commit()
    db.refresh(disc)
    return disc


@app.get("/disciplinas/", response_model=list[DisciplinaOut], tags=["Disciplinas"])
def listar_disciplinas(escola_id: int, db: Session = Depends(get_db)):
    return db.query(Disciplina).filter_by(escola_id=escola_id).all()


# ═══════════════════════════════════════════════════════════
# PROFESSORES
# ═══════════════════════════════════════════════════════════

@app.post("/professores/", response_model=ProfessorOut, status_code=201, tags=["Professores"])
def criar_professor(payload: ProfessorCreate, db: Session = Depends(get_db)):
    prof = Professor(**payload.model_dump())
    db.add(prof)
    db.commit()
    db.refresh(prof)
    return prof


@app.get("/professores/", response_model=list[ProfessorOut], tags=["Professores"])
def listar_professores(escola_id: int, db: Session = Depends(get_db)):
    return db.query(Professor).filter_by(escola_id=escola_id, ativo=True).all()


@app.get("/professores/{prof_id}", response_model=ProfessorOut, tags=["Professores"])
def buscar_professor(prof_id: int, db: Session = Depends(get_db)):
    prof = db.query(Professor).filter_by(id=prof_id).first()
    if not prof:
        raise HTTPException(status_code=404, detail="Professor não encontrado")
    return prof


@app.post("/professores/{prof_id}/disponibilidade/",
          response_model=DisponibilidadeOut, status_code=201, tags=["Professores"])
def salvar_disponibilidade(
    prof_id: int,
    payload: DisponibilidadeCreate,
    db: Session = Depends(get_db),
):
    # Upsert: atualiza se já existir
    reg = (
        db.query(DisponibilidadeProfessor)
        .filter_by(professor_id=prof_id,
                   dia_semana=payload.dia_semana,
                   tempo_ordem=payload.tempo_ordem)
        .first()
    )
    if reg:
        reg.disponivel = payload.disponivel
    else:
        reg = DisponibilidadeProfessor(
            professor_id=prof_id,
            **payload.model_dump(),
        )
        db.add(reg)
    db.commit()
    db.refresh(reg)
    return reg


# ═══════════════════════════════════════════════════════════
# LOTAÇÕES
# ═══════════════════════════════════════════════════════════

@app.post("/lotacoes/", response_model=LotacaoOut, status_code=201, tags=["Lotações"])
def criar_lotacao(payload: LotacaoCreate, db: Session = Depends(get_db)):
    lot = Lotacao(**payload.model_dump())
    db.add(lot)
    db.commit()
    db.refresh(lot)
    return lot


@app.get("/lotacoes/", response_model=list[LotacaoOut], tags=["Lotações"])
def listar_lotacoes(escola_id: int, ano_letivo: int, db: Session = Depends(get_db)):
    return (
        db.query(Lotacao)
        .filter_by(escola_id=escola_id, ano_letivo=ano_letivo, ativo=True)
        .all()
    )


@app.delete("/lotacoes/{lotacao_id}", status_code=204, tags=["Lotações"])
def remover_lotacao(lotacao_id: int, db: Session = Depends(get_db)):
    lot = db.query(Lotacao).filter_by(id=lotacao_id).first()
    if not lot:
        raise HTTPException(status_code=404, detail="Lotação não encontrada")
    lot.ativo = False
    db.commit()


# ═══════════════════════════════════════════════════════════
# CONFIGURAÇÃO DA GRADE
# ═══════════════════════════════════════════════════════════

@app.post("/config-grid/", response_model=ConfigGridOut, status_code=201, tags=["Config Grid"])
def criar_config_grid(payload: ConfigGridCreate, db: Session = Depends(get_db)):
    cfg = ConfigGrid(**payload.model_dump())
    db.add(cfg)
    db.commit()
    db.refresh(cfg)
    return cfg


@app.get("/config-grid/", response_model=list[ConfigGridOut], tags=["Config Grid"])
def listar_configs(escola_id: int, db: Session = Depends(get_db)):
    return db.query(ConfigGrid).filter_by(escola_id=escola_id, ativo=True).all()


# ═══════════════════════════════════════════════════════════
# RESTRIÇÕES
# ═══════════════════════════════════════════════════════════

@app.post("/restricoes/", response_model=RestricaoOut, status_code=201, tags=["Restrições"])
def criar_restricao(payload: RestricaoCreate, db: Session = Depends(get_db)):
    r = RestricaoHorario(**payload.model_dump())
    db.add(r)
    db.commit()
    db.refresh(r)
    return r


@app.get("/restricoes/", response_model=list[RestricaoOut], tags=["Restrições"])
def listar_restricoes(escola_id: int, db: Session = Depends(get_db)):
    return db.query(RestricaoHorario).filter_by(escola_id=escola_id, ativo=True).all()


@app.delete("/restricoes/{restricao_id}", status_code=204, tags=["Restrições"])
def remover_restricao(restricao_id: int, db: Session = Depends(get_db)):
    r = db.query(RestricaoHorario).filter_by(id=restricao_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Restrição não encontrada")
    r.ativo = False
    db.commit()


# ═══════════════════════════════════════════════════════════
# HORÁRIOS — GERAÇÃO E CONSULTA
# ═══════════════════════════════════════════════════════════

@app.post("/horarios/gerar", response_model=HorarioOut, status_code=201, tags=["Horários"])
def gerar(payload: GerarHorarioRequest, db: Session = Depends(get_db)):
    """
    Dispara o solver OR-Tools de forma síncrona.
    Para produção, substituir por tarefa Celery assíncrona.
    """
    try:
        horario_id = gerar_horario(
            escola_id=payload.escola_id,
            ano_letivo=payload.ano_letivo,
            turno=payload.turno,
            timeout=payload.timeout_segundos,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if horario_id is None:
        raise HTTPException(
            status_code=422,
            detail="Solver não encontrou solução. Verifique as restrições e lotações."
        )

    horario = db.query(Horario).filter_by(id=horario_id).first()
    return horario


@app.get("/horarios/{horario_id}", response_model=HorarioOut, tags=["Horários"])
def buscar_horario(horario_id: int, db: Session = Depends(get_db)):
    horario = db.query(Horario).filter_by(id=horario_id).first()
    if not horario:
        raise HTTPException(status_code=404, detail="Horário não encontrado")
    return horario


@app.get("/horarios/{horario_id}/turmas/{turma_id}/grade",
         response_model=list[GradeSlot], tags=["Horários"])
def grade_turma(horario_id: int, turma_id: int, db: Session = Depends(get_db)):
    """
    Retorna a grade formatada de uma turma:
    lista de slots com dia, tempo, disciplina e professor.
    """
    slots = (
        db.query(SlotAlocado)
        .join(Lotacao, SlotAlocado.lotacao_id == Lotacao.id)
        .filter(
            SlotAlocado.horario_id == horario_id,
            Lotacao.turma_id == turma_id,
        )
        .order_by(SlotAlocado.dia_semana, SlotAlocado.tempo_ordem)
        .all()
    )
    if not slots:
        raise HTTPException(status_code=404, detail="Nenhum slot encontrado")

    DIAS = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta"]
    return [
        GradeSlot(
            dia_semana=s.dia_semana,
            dia_nome=DIAS[s.dia_semana],
            tempo_ordem=s.tempo_ordem,
            disciplina_nome=s.lotacao.disciplina.nome,
            disciplina_codigo=s.lotacao.disciplina.codigo,
            professor_nome=s.lotacao.professor.nome,
            editado_manual=s.editado_manual,
        )
        for s in slots
    ]


@app.get("/horarios/{horario_id}/professores/{prof_id}/grade",
         response_model=list[GradeSlot], tags=["Horários"])
def grade_professor(horario_id: int, prof_id: int, db: Session = Depends(get_db)):
    """Retorna a grade formatada de um professor."""
    slots = (
        db.query(SlotAlocado)
        .join(Lotacao, SlotAlocado.lotacao_id == Lotacao.id)
        .filter(
            SlotAlocado.horario_id == horario_id,
            Lotacao.professor_id == prof_id,
        )
        .order_by(SlotAlocado.dia_semana, SlotAlocado.tempo_ordem)
        .all()
    )
    if not slots:
        raise HTTPException(status_code=404, detail="Nenhum slot encontrado")

    DIAS = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta"]
    return [
        GradeSlot(
            dia_semana=s.dia_semana,
            dia_nome=DIAS[s.dia_semana],
            tempo_ordem=s.tempo_ordem,
            disciplina_nome=s.lotacao.disciplina.nome,
            disciplina_codigo=s.lotacao.disciplina.codigo,
            professor_nome=s.lotacao.professor.nome,
            editado_manual=s.editado_manual,
        )
        for s in slots
    ]