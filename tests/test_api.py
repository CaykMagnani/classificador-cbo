import pytest
from fastapi.testclient import TestClient

from cbo import api
from cbo.autenticacao import calcular_hash
from test_classificador import BASE, CONFIANCA, embedder_falso
from cbo.busca import BuscaHibrida
from cbo.classificador import Classificador


@pytest.fixture
def cliente(monkeypatch, tmp_path):
    monkeypatch.setenv("CBO_DB", str(tmp_path / "revisao.db"))
    monkeypatch.setenv("CBO_CHAVES", f"app:cliente:{calcular_hash('chave-cliente')},"
                                     f"rh:revisor:{calcular_hash('chave-revisor')}")
    falso = Classificador(BASE, BuscaHibrida(BASE, embedder_falso), CONFIANCA)
    monkeypatch.setattr(api, "carregar_classificador", lambda _: falso)
    with TestClient(api.app) as c:
        c.headers["Authorization"] = "Bearer chave-revisor"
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


def classificar(cliente, titulo, **extra):
    r = cliente.post("/v1/classificar", json={"itens": [{"id": "1", "titulo": titulo, **extra}]})
    assert r.status_code == 200
    return r.json()["resultados"][0]


def test_decisao_ensina_o_titulo(cliente):
    antes = classificar(cliente, "bituqueiro")
    assert antes["cbo"] is None
    assert [i["id"] for i in cliente.get("/v1/revisao").json()] == [antes["revisao_id"]]

    assert cliente.post(f"/v1/revisao/{antes['revisao_id']}", json={"cbo": "641005"}).status_code == 204
    depois = classificar(cliente, "Bituqueiro II")
    assert (depois["cbo"], depois["status"], depois["metodo"]) == ("641005", "auto", "aprendido")
    assert depois["revisao_id"] is None
    assert cliente.get("/v1/revisao").json() == []


def test_cargo_repetido_nao_duplica_a_fila(cliente):
    assert classificar(cliente, "xyz")["revisao_id"] == classificar(cliente, "xyz")["revisao_id"]
    assert len(cliente.get("/v1/revisao").json()) == 1


def test_automatico_nao_entra_na_fila(cliente):
    assert classificar(cliente, "soldador")["revisao_id"] is None
    assert cliente.get("/v1/revisao").json() == []


def test_descartado_nao_volta_nem_ensina(cliente):
    item = classificar(cliente, "xyz")["revisao_id"]
    cliente.post(f"/v1/revisao/{item}", json={"cbo": None})
    r = classificar(cliente, "xyz")
    assert (r["status"], r["revisao_id"]) == ("sem_match", None)


def test_decisoes_divergentes_voltam_para_revisao(cliente):
    a = classificar(cliente, "xyz", setor="A")["revisao_id"]
    b = classificar(cliente, "xyz", setor="B")["revisao_id"]
    cliente.post(f"/v1/revisao/{a}", json={"cbo": "641005"})
    cliente.post(f"/v1/revisao/{b}", json={"cbo": "724315"})
    r = classificar(cliente, "xyz")
    assert (r["status"], r["confianca"]) == ("revisar", 0.5)

    cliente.post("/v1/feedback", json={"titulo": "xyz", "cbo": "724315"})
    r = classificar(cliente, "xyz")
    assert (r["cbo"], r["status"]) == ("724315", "auto")


def test_feedback_corrige_automatico(cliente):
    assert classificar(cliente, "soldador")["cbo"] == "724315"
    cliente.post("/v1/feedback", json={"titulo": "soldador", "cbo": "411005"})
    assert classificar(cliente, "soldador")["cbo"] == "411005"


def test_erros_da_revisao(cliente):
    item = classificar(cliente, "xyz")["revisao_id"]
    assert cliente.post(f"/v1/revisao/{item}", json={"cbo": "999999"}).status_code == 422
    assert cliente.post(f"/v1/revisao/{item}", json={}).status_code == 422
    assert cliente.post("/v1/revisao/999", json={"cbo": "724315"}).status_code == 404
    cliente.post(f"/v1/revisao/{item}", json={"cbo": "724315"})
    assert cliente.post(f"/v1/revisao/{item}", json={"cbo": "724315"}).status_code == 409
    assert cliente.post("/v1/feedback", json={"titulo": "...", "cbo": "724315"}).status_code == 422
