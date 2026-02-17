# ═══════════════════════════════════════════════════════════
# solver.py — Motor OR-Tools que consome as dataclasses
# ═══════════════════════════════════════════════════════════
from ortools.sat.python import cp_model

def executar_solver(
    lotacoes: list[LotacaoData],
    config: ConfigData,
    timeout_segundos: float = 60.0,
    num_workers: int = 4,
) -> dict:
    """
    Executa o solver CP-SAT.
    Retorna dict com status, penalidade, tempo e os slots alocados.
    """
    model  = cp_model.CpModel()
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = timeout_segundos
    solver.parameters.num_search_workers  = num_workers

    DIAS   = config.dias
    TEMPOS = list(range(config.num_tempos_dia))
    SLOTS  = [(d, t) for d in DIAS for t in TEMPOS]

    # ── Variáveis booleanas ───────────────────────────────
    # aula[lotacao_id, dia, tempo] ∈ {0,1}
    aula = {}
    for lot in lotacoes:
        for (dia, tempo) in SLOTS:
            aula[(lot.lotacao_id, dia, tempo)] = model.NewBoolVar(
                f"a_{lot.lotacao_id}_{dia}_{tempo}"
            )

    # ── HC1: Total de aulas por lotação na semana ─────────
    for lot in lotacoes:
        model.Add(
            sum(aula[(lot.lotacao_id, dia, tempo)] for (dia, tempo) in SLOTS)
            == lot.aulas_semana
        )

    # ── HC2: Professor não leciona em 2 lugares ao mesmo tempo
    prof_ids = list({l.professor_id for l in lotacoes})
    for pid in prof_ids:
        lotes_prof = [l for l in lotacoes if l.professor_id == pid]
        for (dia, tempo) in SLOTS:
            model.Add(
                sum(aula[(l.lotacao_id, dia, tempo)] for l in lotes_prof) <= 1
            )

    # ── HC3: Turma não tem 2 disciplinas no mesmo slot ────
    turma_ids = list({l.turma_id for l in lotacoes})
    for tid in turma_ids:
        lotes_turma = [l for l in lotacoes if l.turma_id == tid]
        for (dia, tempo) in SLOTS:
            model.Add(
                sum(aula[(l.lotacao_id, dia, tempo)] for l in lotes_turma) <= 1
            )

    # ── HC4: Máximo de aulas da mesma disciplina por dia ─
    MAX_DIA = config.max_aulas_disc_dia
    for lot in lotacoes:
        for dia in DIAS:
            model.Add(
                sum(aula[(lot.lotacao_id, dia, t)] for t in TEMPOS) <= MAX_DIA
            )

    # ── HC5: Máximo de tempos consecutivos mesma disciplina
    MAX_CONSEC = config.max_consec_mesma
    janela = MAX_CONSEC + 1  # ex: MAX_CONSEC=2 → janela de 3
    for lot in lotacoes:
        for dia in DIAS:
            for t in range(len(TEMPOS) - MAX_CONSEC):
                model.Add(
                    sum(aula[(lot.lotacao_id, dia, t + k)]
                        for k in range(janela)) <= MAX_CONSEC
                )

    # ── HC6: Disponibilidade dos professores ─────────────
    for lot in lotacoes:
        for (dia, tempo) in SLOTS:
            key = (lot.professor_id, dia, tempo)
            if not config.disponibilidade.get(key, True):
                model.Add(aula[(lot.lotacao_id, dia, tempo)] == 0)

    # ── Soft constraints (penalidades) ───────────────────
    penalidades = []

    for sc in config.restricoes_soft:
        if sc["tipo"] == "DISC_PRIORIDADE_CEDO":
            discs_cod  = sc["params"].get("disciplinas", [])
            tempos_ruins = sc["params"].get("tempos_ruins", [len(TEMPOS)-1, len(TEMPOS)-2])
            peso = sc["peso"]
            for lot in lotacoes:
                if lot.disciplina_cod in discs_cod:
                    for dia in DIAS:
                        for t in tempos_ruins:
                            if t < len(TEMPOS):
                                pen = model.NewBoolVar(
                                    f"pen_cedo_{lot.lotacao_id}_{dia}_{t}"
                                )
                                model.Add(pen == aula[(lot.lotacao_id, dia, t)])
                                penalidades.append(pen * peso)

    model.Minimize(sum(penalidades) if penalidades else 0)

    # ── Resolver ──────────────────────────────────────────
    import time
    t0     = time.time()
    status = solver.Solve(model)
    elapsed = time.time() - t0

    STATUS_MAP = {
        cp_model.OPTIMAL:   "otimo",
        cp_model.FEASIBLE:  "viavel",
        cp_model.INFEASIBLE:"sem_solucao",
        cp_model.UNKNOWN:   "sem_solucao",
    }

    resultado = {
        "status":           STATUS_MAP.get(status, "sem_solucao"),
        "penalidade_total": float(solver.ObjectiveValue()) if status in
                            (cp_model.OPTIMAL, cp_model.FEASIBLE) else None,
        "tempo_solver_seg": round(elapsed, 3),
        "slots": [],
    }

    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        for lot in lotacoes:
            for (dia, tempo) in SLOTS:
                if solver.Value(aula[(lot.lotacao_id, dia, tempo)]) == 1:
                    resultado["slots"].append({
                        "lotacao_id": lot.lotacao_id,
                        "dia_semana": dia,
                        "tempo_ordem": tempo,
                    })

    return resultado