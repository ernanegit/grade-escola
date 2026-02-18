from dataclasses import dataclass, field


@dataclass
class LotacaoData:
    """Representa uma lotação carregada do banco — entrada do solver."""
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
    """Parâmetros da grade de horários — entrada do solver."""
    config_id:          int
    dias:               list
    num_tempos_dia:     int
    disponibilidade:    dict  = field(default_factory=dict)
    max_aulas_disc_dia: int   = 2
    max_consec_mesma:   int   = 2
    restricoes_soft:    list  = field(default_factory=list)