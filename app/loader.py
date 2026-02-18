import json
from sqlalchemy.orm import Session

from app.models import (
    ConfigGrid,
    Professor,
    DisponibilidadeProfessor,
    RestricaoHorario,
    Lotacao,
    Turma,
    Disciplina,
)
from app.schemas import LotacaoData, ConfigData


def carregar_dados_solver(
    db: Session,
    escola_id: int,
    ano_letivo: int,
    turno: str,
) -> tuple:
    """
    Consulta o banco e retorna (lotacoes, config) prontos para o solver.
    """

    # ── 1. Config da grade ────────────────────────────────────
    config_orm = (
        db.query(ConfigGrid)
        .filter_by(escola_id=escola_id, ano_letivo=ano_letivo, turno=turno, ativo=True)
        .first()
    )
    if not config_orm:
        raise ValueError(
            f"ConfigGrid não encontrada: escola={escola_id} ano={ano_letivo} turno={turno}"
        )

    dias   = [int(d) for d in config_orm.dias_letivos.split(",")]
    tempos = list(range(config_orm.num_tempos_dia))

    # ── 2. Disponibilidade dos professores ────────────────────
    professores = (
        db.query(Professor)
        .filter_by(escola_id=escola_id, ativo=True)
        .all()
    )
    prof_ids = [p.id for p in professores]

    # Padrão: todos disponíveis
    disponib = {
        (pid, dia, tempo): True
        for pid in prof_ids
        for dia in dias
        for tempo in tempos
    }

    # Sobrescreve com registros do banco
    registros = (
        db.query(DisponibilidadeProfessor)
        .filter(DisponibilidadeProfessor.professor_id.in_(prof_ids))
        .all()
    )
    for r in registros:
        key = (r.professor_id, r.dia_semana, r.tempo_ordem)
        if key in disponib:
            disponib[key] = bool(r.disponivel)

    # ── 3. Restrições configuradas no banco ───────────────────
    restricoes_orm = (
        db.query(RestricaoHorario)
        .filter_by(escola_id=escola_id, ativo=True)
        .all()
    )

    max_aulas_dia   = 2
    max_consec      = 2
    restricoes_soft = []

    for r in restricoes_orm:
        params = json.loads(r.parametros or "{}")
        if r.tipo == "MAX_AULAS_DISC_DIA" and r.hard:
            max_aulas_dia = params.get("max", 2)
        elif r.tipo == "MAX_CONSEC_MESMA_DISC" and r.hard:
            max_consec = params.get("max_consecutivos", 2)
        elif not r.hard:
            restricoes_soft.append({
                "tipo":   r.tipo,
                "params": params,
                "peso":   r.peso,
            })

    config = ConfigData(
        config_id=config_orm.id,
        dias=dias,
        num_tempos_dia=config_orm.num_tempos_dia,
        disponibilidade=disponib,
        max_aulas_disc_dia=max_aulas_dia,
        max_consec_mesma=max_consec,
        restricoes_soft=restricoes_soft,
    )

    # ── 4. Lotações ───────────────────────────────────────────
    lotacoes_orm = (
        db.query(Lotacao)
        .join(Turma,      Lotacao.turma_id      == Turma.id)
        .join(Professor,  Lotacao.professor_id  == Professor.id)
        .join(Disciplina, Lotacao.disciplina_id == Disciplina.id)
        .filter(
            Lotacao.escola_id  == escola_id,
            Lotacao.ano_letivo == ano_letivo,
            Lotacao.ativo      == True,
            Turma.turno        == turno,
            Turma.ativo        == True,
            Professor.ativo    == True,
        )
        .all()
    )

    if not lotacoes_orm:
        raise ValueError("Nenhuma lotação ativa encontrada para os filtros fornecidos.")

    lotacoes = [
        LotacaoData(
            lotacao_id=l.id,
            professor_id=l.professor_id,
            professor_nome=l.professor.nome,
            turma_id=l.turma_id,
            turma_nome=f"{l.turma.ano_serie}{l.turma.complemento}",
            disciplina_id=l.disciplina_id,
            disciplina_cod=l.disciplina.codigo or l.disciplina.nome[:3].upper(),
            aulas_semana=l.aulas_semana,
        )
        for l in lotacoes_orm
    ]

    return lotacoes, config