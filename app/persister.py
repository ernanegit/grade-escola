from decimal import Decimal
from sqlalchemy.orm import Session

from app.models import Horario, SlotAlocado
from app.schemas import ConfigData


def salvar_horario(
    db: Session,
    escola_id: int,
    ano_letivo: int,
    config: ConfigData,
    resultado: dict,
) -> Horario:
    """
    Persiste o horário gerado pelo solver no banco.
    Cria um registro em `horario` e N registros em `slot_alocado`.
    """

    # ── Cria o cabeçalho do horário ───────────────────────
    horario_obj = Horario(
        escola_id=escola_id,
        config_grid_id=config.config_id,
        ano_letivo=ano_letivo,
        status=resultado["status"],
        penalidade_total=(
            Decimal(str(resultado["penalidade_total"]))
            if resultado["penalidade_total"] is not None
            else None
        ),
        tempo_solver_seg=Decimal(str(resultado["tempo_solver_seg"])),
    )
    db.add(horario_obj)
    db.flush()  # obtém o ID sem fazer commit ainda

    # ── Insere os slots em lote ───────────────────────────
    slots_orm = [
        SlotAlocado(
            horario_id=horario_obj.id,
            lotacao_id=slot["lotacao_id"],
            dia_semana=slot["dia_semana"],
            tempo_ordem=slot["tempo_ordem"],
            editado_manual=False,
        )
        for slot in resultado["slots"]
    ]

    db.bulk_save_objects(slots_orm)
    db.commit()
    db.refresh(horario_obj)

    print(
        f"✅ Horário #{horario_obj.id} salvo — "
        f"{len(slots_orm)} slots | status: {horario_obj.status}"
    )
    return horario_obj