"""API HTTP do classificador.

Uso: uvicorn cbo.api:app
A pasta de dados vem de CBO_DATA (padrão: ./data) e a fila de revisão fica
em CBO_DB (padrão: revisao.db dentro de processed/). CBO_CHAVES é obrigatória:
veja cbo/autenticacao.py.
"""

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Request

from cbo import __version__
from cbo.autenticacao import autenticar, exigir_revisor, ler_chaves
from cbo.carregamento import carregar_classificador
from cbo.modelos import Decisao, Feedback, ItemRevisao, RequisicaoClassificacao, RespostaClassificacao
from cbo.normalizacao import chave_titulo
from cbo.revisao import RevisaoEncerrada, RevisaoInexistente, Revisoes


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    app.state.chaves = ler_chaves(os.environ.get("CBO_CHAVES", ""))
    # Uma vez só, na partida: o modelo leva segundos para carregar.
    data = Path(os.environ.get("CBO_DATA", "data"))
    app.state.classificador = carregar_classificador(data)
    app.state.revisoes = Revisoes(Path(os.environ.get("CBO_DB", data / "processed" / "revisao.db")))
    yield


app = FastAPI(title="Classificador CBO", version=__version__, lifespan=ciclo_de_vida)


@app.get("/saude")
def saude() -> dict[str, str]:
    return {"status": "ok"}


# "def" comum, e não "async def": o cálculo roda em outra thread e não trava a API.
@app.post("/v1/classificar", dependencies=[Depends(autenticar)])
def classificar(requisicao: RequisicaoClassificacao, request: Request) -> RespostaClassificacao:
    """Classifica até 1000 cargos. A resposta mantém a ordem da entrada."""
    revisoes = request.app.state.revisoes
    resultados = request.app.state.classificador.classificar_lote(
        requisicao.itens, requisicao.top_k, revisoes.aprendidos())
    revisoes.enfileirar(requisicao.itens, resultados)
    return RespostaClassificacao(resultados=resultados)


def exigir_cbo(request: Request, cbo: str) -> None:
    if cbo not in request.app.state.classificador.base.ocupacoes:
        raise HTTPException(422, f"CBO {cbo} não existe na tabela")


@app.get("/v1/revisao", dependencies=[Depends(exigir_revisor)])
def listar_revisao(request: Request, limite: int = Query(50, ge=1, le=200),
                   depois_de: int = Query(0, ge=0)) -> list[ItemRevisao]:
    """Itens pendentes, do mais antigo ao mais novo. Pagine com o último id em depois_de."""
    return request.app.state.revisoes.pendentes(limite, depois_de)


@app.post("/v1/revisao/{revisao_id}", status_code=204, dependencies=[Depends(exigir_revisor)])
def decidir_revisao(revisao_id: int, decisao: Decisao, request: Request) -> None:
    """Confirma ou corrige o CBO de um item. O título passa a ser conhecido."""
    if decisao.cbo:
        exigir_cbo(request, decisao.cbo)
    try:
        request.app.state.revisoes.decidir(revisao_id, decisao.cbo)
    except RevisaoInexistente:
        raise HTTPException(404, "Revisão não encontrada") from None
    except RevisaoEncerrada:
        raise HTTPException(409, "Revisão já encerrada") from None


@app.post("/v1/feedback", status_code=204, dependencies=[Depends(exigir_revisor)])
def enviar_feedback(feedback: Feedback, request: Request) -> None:
    """Fixa o CBO de um título, inclusive para corrigir um resultado automático."""
    exigir_cbo(request, feedback.cbo)
    if not chave_titulo(feedback.titulo):
        raise HTTPException(422, "Título sem texto")
    request.app.state.revisoes.definir(feedback.titulo, feedback.cbo)
