"""Contrato da API: o que entra e o que sai.

Definir o contrato antes do algoritmo deixa claro o objetivo e permite
trocar a lógica interna (regras, embeddings, LLM) sem quebrar quem usa a API.
"""

from enum import Enum

from pydantic import BaseModel, Field, field_validator


class CargoEntrada(BaseModel):
    """Um cargo como chega do cliente: sem CBO."""

    id: str = Field(description="Identificador do cargo no sistema de origem.")
    titulo: str = Field(min_length=1, max_length=300, description='Título livre, ex.: "aux. adm. III".')
    setor: str | None = Field(default=None, max_length=300, description="Setor ou departamento, se houver.")
    descricao: str | None = Field(default=None, max_length=5000, description="Descrição das atividades, se houver.")

    @field_validator("titulo")
    @classmethod
    def titulo_nao_vazio(cls, valor: str) -> str:
        if not valor.strip():
            raise ValueError("titulo não pode ser só espaços")
        return valor


class RequisicaoClassificacao(BaseModel):
    itens: list[CargoEntrada] = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=3, ge=1, le=10, description="Quantos candidatos devolver.")


class Status(str, Enum):
    AUTO = "auto"            # confiança alta: pode gravar direto
    REVISAR = "revisar"      # confiança média: precisa de uma pessoa
    SEM_MATCH = "sem_match"  # nenhum candidato bom o suficiente


class Candidato(BaseModel):
    cbo: str = Field(pattern=r"^\d{6}$", description="Código CBO de 6 dígitos.")
    descricao: str
    score: float = Field(ge=0, le=1)


class CargoClassificado(BaseModel):
    id: str
    titulo: str
    titulo_normalizado: str
    nivel: str | None = None
    cbo: str | None = Field(default=None, pattern=r"^\d{6}$")
    descricao_cbo: str | None = None
    confianca: float = Field(ge=0, le=1)
    status: Status
    metodo: str = Field(description='Como chegou ao resultado, "aprendido", "exato", "semantico" ou "nenhum".')
    candidatos: list[Candidato] = []
    revisao_id: int | None = Field(default=None, description="Item na fila de revisão, se houver.")


class RespostaClassificacao(BaseModel):
    resultados: list[CargoClassificado]


class ItemRevisao(BaseModel):
    """Um cargo esperando a decisão de uma pessoa."""

    id: int
    titulo: str
    setor: str | None
    descricao: str | None
    cbo_sugerido: str | None
    confianca: float
    candidatos: list[Candidato]


class Decisao(BaseModel):
    cbo: str | None = Field(pattern=r"^\d{6}$", description="CBO correto, ou null se o texto não é um cargo.")


class Feedback(BaseModel):
    titulo: str = Field(min_length=1, max_length=300)
    cbo: str = Field(pattern=r"^\d{6}$")
