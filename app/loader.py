# ═══════════════════════════════════════════════════════════
# loader.py — Carrega dados do DB e monta as dataclasses
# ═══════════════════════════════════════════════════════════
import json
from sqlalchemy.orm import Session

def carregar_dados_solver(
    db: Session,
    escola_id: int,
    ano_letivo: int,
    turno: str
) -> tuple[list[LotacaoData], ConfigData]:
    """
    Consulta o banco e retorna os dados prontos para o solver.
    Retorna (lotacoes, config).
    """

    # ── 1. Config da grade ────────────────────────────────
    config_orm = (
        db.query(ConfigGrid)
        .filter_by(escola_id=escola_id, ano_letivo=ano_letivo,
                   turno=turno, ativo=True)
        .first()
    )
    if not config_orm:
        raise ValueError(f"ConfigGrid não encontrada para escola={escola_id} "
                         f"ano={ano_letivo} turno={turno}")

    dias = [int(d) for d in config_orm.dias_letivos.split(",")]
    tempos = list(range(config_orm.num_tempos_dia))

    # ── 2. Disponibilidade dos professores ────────────────
    # Carrega todos os professores ativos da escola
    professores = (
        db.query(Professor)
        .filter_by(escola_id=escola_id, ativo=True)
        .all()
    )
    prof_ids = [p.id for p in professores]

    # Monta dict de disponibilidade — padrão: todos disponíveis
    disponib = {
        (pid, dia, tempo): True
        for pid in prof_ids
        for dia in dias
        for tempo in tempos
    }

    # Sobrescreve com os registros do banco
    registros_disp = (
        db.query(DisponibilidadeProfessor)
        .filter(DisponibilidadeProfessor.professor_id.in_(prof_ids))
        .all()
    )
    for reg in registros_disp:
        key = (reg.professor_id, reg.dia_semana, reg.tempo_ordem)
        if key in disponib:
            disponib[key] = bool(reg.disponivel)

    # ── 3. Restrições configuradas no banco ───────────────
    restricoes_orm = (
        db.query(RestricaoHorario)
        .filter_by(escola_id=escola_id, ativo=True)
        .all()
    )

    max_aulas_dia = 2   # padrão
    max_consec    = 2   # padrão
    restricoes_soft = []

    for r in restricoes_orm:
        params = json.loads(r.parametros or "{}")
        if r.tipo == "MAX_AULAS_DISC_DIA" and r.hard:
            max_aulas_dia = params.get("max", 2)
        elif r.tipo == "MAX_CONSEC_MESMA_DISC" and r.hard:
            max_consec = params.get("max_consecutivos", 2)
        elif not r.hard:
            restricoes_soft.append({
                "tipo": r.tipo,
                "params": params,
                "peso": r.peso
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

    # ── 4. Lotações ───────────────────────────────────────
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

    if not lotacoes:
        raise ValueError("Nenhuma lotação ativa encontrada para os filtros fornecidos.")

    return lotacoes, config