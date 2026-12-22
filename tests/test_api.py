import pytest
from fastapi.testclient import TestClient

from cbo import api
from test_classificador import BASE, CONFIANCA, embedder_falso
from cbo.busca import BuscaHibrida
from cbo.classificador import Classificador


@pytest.fixture
def cliente(monkeypatch):
    falso = Classificador(BASE, BuscaHibrida(BASE, embedder_falso), CONFIANCA)
    monkeypatch.setattr(api, "carregar_classificador", lambda _: falso)
    with TestClient(api.app) as c:
        yield c


def test_saude(cliente):
    assert cliente.get("/saude").json() == {"status": "ok"}


def test_classifica_lote_na_ordem(cliente):
    itens = [{"id": "a", "titulo": "soldador"}, {"id": "b", "titulo": "..."},
             {"id": "c", "titulo": "aux adm"}]
    resposta = cliente.post("/v1/classificar", json={"itens": itens})
    assert resposta.status_code == 200
    assert [(r["id"], r["cbo"]) for r in resposta.json()["resultados"]] == [
        ("a", "724315"), ("b", None), ("c", "411005")]


@pytest.mark.parametrize("corpo", [{}, {"itens": []}, {"itens": [{"id": "1"}]}])
def test_entrada_invalida(cliente, corpo):
    assert cliente.post("/v1/classificar", json=corpo).status_code == 422
