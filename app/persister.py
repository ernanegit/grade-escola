# ═══════════════════════════════════════════════════════════
# persister.py — Salva o resultado do solver no banco
# ═══════════════════════════════════════════════════════════

def salvar_horario(
    db: Session,
    escola_id: int,
    ano_letivo: int,
    config: ConfigData,
    resultado: dict,
) -> Horario:
    """
    Persiste o horário gerado pelo solver no banco de dados.
    Cria um registro em `horario` e N registros em `slot_alocado`.
    """
    from decimal import Decimal

    # Cria o cabeçalho do horário
    horario_obj = Horario(
        escola_id=escola_id,
        config_grid_id=config.config_id,
        ano_letivo=ano_letivo,
        status=resultado["status"],
        penalidade_total=(
            Decimal(str(resultado["penalidade_total"]))
            if resultado["penalidade_total"] is not None else None
        ),
        tempo_solver_seg=(
            Decimal(str(resultado["tempo_solver_seg"]))
        ),
    )
    db.add(horario_obj)
    db.flush()  # obtém o ID sem fazer commit ainda

    # Insere os slots em lote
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

    print(f"✅ Horário #{horario_obj.id} salvo — "
          f"{len(slots_orm)} slots | status: {horario_obj.status}")
    return horario_obj


# ═══════════════════════════════════════════════════════════
# PONTO DE ENTRADA — orquestra tudo
# ═══════════════════════════════════════════════════════════

def gerar_horario(
    escola_id:  int,
    ano_letivo: int,
    turno:      str = "manha",
    timeout:    float = 60.0,
):
    """
    Função principal: carrega → resolve → persiste.
    Pode ser chamada diretamente ou por um worker Celery.
    """
    db = SessionLocal()
    try:
        print(f"📥 Carregando dados: escola={escola_id} "
              f"ano={ano_letivo} turno={turno}")
        lotacoes, config = carregar_dados_solver(db, escola_id, ano_letivo, turno)
        print(f"   {len(lotacoes)} lotações carregadas | "
              f"{len(config.dias)} dias × {config.num_tempos_dia} tempos")

        print("🧠 Executando solver OR-Tools...")
        resultado = executar_solver(lotacoes, config, timeout_segundos=timeout)
        print(f"   Status: {resultado['status']} | "
              f"Penalidade: {resultado['penalidade_total']} | "
              f"Tempo: {resultado['tempo_solver_seg']}s")

        if resultado["status"] == "sem_solucao":
            print("❌ Solver não encontrou solução. Verifique as restrições.")
            return None

        print("💾 Salvando no banco...")
        horario = salvar_horario(db, escola_id, ano_letivo, config, resultado)
        return horario.id

    except Exception as e:
        db.rollback()
        print(f"❌ Erro: {e}")
        raise
    finally:
        db.close()


# ── Exemplo de uso direto ────────────────────────────────
if __name__ == "__main__":
    # Cria as tabelas se não existirem (apenas para dev/teste)
    Base.metadata.create_all(bind=engine)

    horario_id = gerar_horario(
        escola_id=1,
        ano_letivo=2026,
        turno="manha",
        timeout=60.0,
    )
    print(f"\n🎉 Horário gerado com ID: {horario_id}")