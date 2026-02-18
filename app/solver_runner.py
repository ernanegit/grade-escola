from app.database import SessionLocal, Base, engine
from app.loader import carregar_dados_solver
from app.solver import executar_solver
from app.persister import salvar_horario


def gerar_horario(
    escola_id:  int,
    ano_letivo: int,
    turno:      str   = "manha",
    timeout:    float = 60.0,
):
    """
    Orquestra o pipeline completo:
    carrega dados → executa solver → persiste resultado.
    Pode ser chamado diretamente ou por um worker Celery.
    """
    db = SessionLocal()
    try:
        print(f"📥 Carregando dados: escola={escola_id} ano={ano_letivo} turno={turno}")
        lotacoes, config = carregar_dados_solver(db, escola_id, ano_letivo, turno)
        print(f"   {len(lotacoes)} lotações | "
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


if __name__ == "__main__":
    # Cria as tabelas se não existirem (apenas para dev/teste)
    Base.metadata.create_all(bind=engine)

    horario_id = gerar_horario(escola_id=1, ano_letivo=2026, turno="manha")
    print(f"\n🎉 Horário gerado com ID: {horario_id}")