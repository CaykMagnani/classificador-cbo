"""API HTTP do classificador.

Uso: uvicorn cbo.api:app
A pasta de dados vem de CBO_DATA (padrão: ./data).
"""

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request

from cbo import __version__
from cbo.carregamento import carregar_classificador
from cbo.modelos import RequisicaoClassificacao, RespostaClassificacao


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    # Uma vez só, na partida: o modelo leva segundos para carregar.
    app.state.classificador = carregar_classificador(Path(os.environ.get("CBO_DATA", "data")))
    yield


app = FastAPI(title="Classificador CBO", version=__version__, lifespan=ciclo_de_vida)


@app.get("/saude")
def saude() -> dict[str, str]:
    return {"status": "ok"}


# "def" comum, e não "async def": o cálculo roda em outra thread e não trava a API.
@app.post("/v1/classificar")
def classificar(requisicao: RequisicaoClassificacao, request: Request) -> RespostaClassificacao:
    """Classifica até 1000 cargos. A resposta mantém a ordem da entrada."""
    classificador = request.app.state.classificador
    return RespostaClassificacao(
        resultados=classificador.classificar_lote(requisicao.itens, requisicao.top_k)
    )
