from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


# ═══════════════════════════════════════════════════════════
# ESCOLA
# ═══════════════════════════════════════════════════════════
class EscolaCreate(BaseModel):
    nome:     str
    cnpj:     Optional[str] = None
    endereco: Optional[str] = None

class EscolaOut(BaseModel):
    id:    int
    nome:  str
    cnpj:  Optional[str]
    ativo: bool
    model_config = {"from_attributes": True}


# ═══════════════════════════════════════════════════════════
# TURMA
# ═══════════════════════════════════════════════════════════
class TurmaCreate(BaseModel):
    escola_id:   int
    ano_serie:   int = Field(..., ge=6, le=9)
    complemento: str
    turno:       str = Field(..., pattern="^(manha|tarde|noite)$")
    num_alunos:  Optional[int] = None

class TurmaOut(BaseModel):
    id:          int
    escola_id:   int
    ano_serie:   int
    complemento: str
    turno:       str
    num_alunos:  Optional[int]
    ativo:       bool
    model_config = {"from_attributes": True}


# ═══════════════════════════════════════════════════════════
# DISCIPLINA
# ═══════════════════════════════════════════════════════════
class DisciplinaCreate(BaseModel):
    escola_id: int
    nome:      str
    codigo:    Optional[str] = None
    area:      Optional[str] = None
    cor_hex:   Optional[str] = "#4A90D9"

class DisciplinaOut(BaseModel):
    id:        int
    escola_id: int
    nome:      str
    codigo:    Optional[str]
    area:      Optional[str]
    cor_hex:   Optional[str]
    model_config = {"from_attributes": True}


# ═══════════════════════════════════════════════════════════
# PROFESSOR
# ═══════════════════════════════════════════════════════════
class ProfessorCreate(BaseModel):
    escola_id:     int
    nome:          str
    cpf:           Optional[str] = None
    email:         Optional[str] = None
    ch_mensal_max: float = Field(..., gt=0, le=200)
    ch_aula_pct:   float = Field(default=80.0, ge=0, le=100)
    ch_plan_pct:   float = Field(default=20.0, ge=0, le=100)

class ProfessorOut(BaseModel):
    id:            int
    escola_id:     int
    nome:          str
    cpf:           Optional[str]
    email:         Optional[str]
    ch_mensal_max: float
    ch_aula_pct:   float
    ch_plan_pct:   float
    ativo:         bool
    model_config = {"from_attributes": True}


# ═══════════════════════════════════════════════════════════
# DISPONIBILIDADE DO PROFESSOR
# ═══════════════════════════════════════════════════════════
class DisponibilidadeCreate(BaseModel):
    dia_semana:  int = Field(..., ge=0, le=4)
    tempo_ordem: int = Field(..., ge=0)
    disponivel:  bool = True

class DisponibilidadeOut(BaseModel):
    id:           int
    professor_id: int
    dia_semana:   int
    tempo_ordem:  int
    disponivel:   bool
    model_config = {"from_attributes": True}


# ═══════════════════════════════════════════════════════════
# LOTAÇÃO
# ═══════════════════════════════════════════════════════════
class LotacaoCreate(BaseModel):
    escola_id:     int
    professor_id:  int
    turma_id:      int
    disciplina_id: int
    aulas_semana:  int = Field(..., ge=1, le=10)
    ano_letivo:    int

class LotacaoOut(BaseModel):
    id:            int
    escola_id:     int
    professor_id:  int
    turma_id:      int
    disciplina_id: int
    aulas_semana:  int
    ano_letivo:    int
    ativo:         bool
    model_config = {"from_attributes": True}


# ═══════════════════════════════════════════════════════════
# CONFIG GRID
# ═══════════════════════════════════════════════════════════
class ConfigGridCreate(BaseModel):
    escola_id:            int
    turno:                str = Field(..., pattern="^(manha|tarde|noite)$")
    ano_letivo:           int
    dias_letivos:         str  = "0,1,2,3,4"
    num_tempos_dia:       int  = Field(default=5, ge=4, le=8)
    duracao_tempo_min:    int  = 50
    intervalo_apos_tempo: int  = 2
    horario_inicio:       Optional[str] = "07:00:00"

class ConfigGridOut(BaseModel):
    id:                   int
    escola_id:            int
    turno:                str
    ano_letivo:           int
    dias_letivos:         str
    num_tempos_dia:       int
    duracao_tempo_min:    int
    intervalo_apos_tempo: int
    model_config = {"from_attributes": True}


# ═══════════════════════════════════════════════════════════
# RESTRIÇÃO
# ═══════════════════════════════════════════════════════════
class RestricaoCreate(BaseModel):
    escola_id:  int
    tipo:       str
    parametros: Optional[str] = "{}"
    hard:       bool = True
    peso:       int  = 1
    descricao:  Optional[str] = None

class RestricaoOut(BaseModel):
    id:        int
    escola_id: int
    tipo:      str
    hard:      bool
    peso:      int
    descricao: Optional[str]
    model_config = {"from_attributes": True}


# ═══════════════════════════════════════════════════════════
# GERAÇÃO DE HORÁRIO
# ═══════════════════════════════════════════════════════════
class GerarHorarioRequest(BaseModel):
    escola_id:         int
    ano_letivo:        int
    turno:             str   = Field(default="manha", pattern="^(manha|tarde|noite)$")
    timeout_segundos:  float = Field(default=60.0, gt=0, le=300)

class HorarioOut(BaseModel):
    id:               int
    escola_id:        int
    ano_letivo:       int
    status:           str
    penalidade_total: Optional[float]
    tempo_solver_seg: Optional[float]
    gerado_em:        Optional[datetime]
    model_config = {"from_attributes": True}


# ═══════════════════════════════════════════════════════════
# GRADE FORMATADA (resposta dos endpoints /grade)
# ═══════════════════════════════════════════════════════════
class GradeSlot(BaseModel):
    dia_semana:        int
    dia_nome:          str
    tempo_ordem:       int
    disciplina_nome:   str
    disciplina_codigo: Optional[str]
    professor_nome:    str
    editado_manual:    bool