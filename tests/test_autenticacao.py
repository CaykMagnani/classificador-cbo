import pytest

from cbo import api
from cbo.autenticacao import calcular_hash, ler_chaves
from test_api import cliente  # noqa: F401 (fixture)

CORPO = {"itens": [{"id": "1", "titulo": "xyz"}]}
ROTAS = [("POST", "/v1/classificar"), ("GET", "/v1/revisao"), ("POST", "/v1/revisao/1"), ("POST", "/v1/feedback")]


def test_toda_rota_v1_esta_na_lista():
    """Se alguém criar uma rota nova, este teste lembra de protegê-la."""
    rotas = {(m.upper(), c.replace("{revisao_id}", "1"))
             for c, metodos in api.app.openapi()["paths"].items() if c.startswith("/v1/") for m in metodos}
    assert rotas == set(ROTAS)


@pytest.mark.parametrize("cabecalho", ["", "Bearer errada", "Basic chave-revisor"])
@pytest.mark.parametrize(("metodo", "rota"), ROTAS)
def test_sem_chave_valida(cliente, metodo, rota, cabecalho):  # noqa: F811
    r = cliente.request(metodo, rota, headers={"Authorization": cabecalho}, json={})
    assert r.status_code == 401


def test_cliente_classifica_mas_nao_revisa(cliente):  # noqa: F811
    cliente.headers["Authorization"] = "Bearer chave-cliente"
    assert cliente.post("/v1/classificar", json=CORPO).status_code == 200
    for metodo, rota in ROTAS[1:]:
        assert cliente.request(metodo, rota, json={}).status_code == 403


def test_saude_e_publica(cliente):  # noqa: F811
    assert cliente.get("/saude", headers={"Authorization": ""}).status_code == 200


@pytest.mark.parametrize("texto", ["", " , ", "app:cliente:cbo_segredo", f"app:admin:{'a' * 64}", f":cliente:{'a' * 64}"])
def test_configuracao_invalida_impede_a_partida(texto):
    with pytest.raises(ValueError) as erro:
        ler_chaves(texto)
    assert "cbo_segredo" not in str(erro.value)


def test_le_varias_chaves():
    assert [c.nome for c in ler_chaves(f"a:cliente:{calcular_hash('1')}, b:revisor:{calcular_hash('2')}")] == ["a", "b"]
