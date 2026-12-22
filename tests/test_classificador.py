import numpy as np
import pytest

from cbo.base import BaseCBO
from cbo.busca import BuscaHibrida
from cbo.classificador import Classificador, Confianca
from cbo.modelos import CargoEntrada, Status

BASE = BaseCBO(
    {"411005": "Auxiliar de escritório", "641005": "Operador de colheitadeira", "724315": "Soldador"},
    [("411005", "Auxiliar administrativo")],
)
CONFIANCA = Confianca(pesos=(10, 0, 0), intercepto=-5, limiar_auto=0.9, limiar_revisar=0.3)


def embedder_falso(textos):
    return np.array([[float(a in t) for a in ("auxiliar", "colh", "sold")] for t in textos], dtype=np.float32)


@pytest.fixture
def classificador():
    return Classificador(BASE, BuscaHibrida(BASE, embedder_falso), CONFIANCA)


def test_titulo_conhecido_e_automatico(classificador):
    r = classificador.classificar(CargoEntrada(id="1", titulo="aux. adm. III"))
    assert (r.cbo, r.status, r.metodo, r.nivel) == ("411005", Status.AUTO, "exato", "III")
    assert r.descricao_cbo == "Auxiliar de escritório"


@pytest.mark.parametrize("titulo", ["xyz", "..."])
def test_sem_match_nao_sugere_cbo(classificador, titulo):
    r = classificador.classificar(CargoEntrada(id="1", titulo=titulo))
    assert (r.cbo, r.status) == (None, Status.SEM_MATCH)


def test_descricao_ajuda_quando_titulo_e_vago(classificador):
    r = classificador.classificar(CargoEntrada(id="1", titulo="operador", descricao="solda chapas"))
    assert r.candidatos[0].cbo == "724315"


def test_top_k_limita_candidatos(classificador):
    assert len(classificador.classificar(CargoEntrada(id="1", titulo="soldador"), top_k=1).candidatos) == 1


@pytest.mark.parametrize(
    ("valor", "status"),
    [(0.9, Status.AUTO), (0.89, Status.REVISAR), (0.3, Status.REVISAR), (0.29, Status.SEM_MATCH)],
)
def test_limiares(valor, status):
    assert CONFIANCA.status(valor) is status


def test_arquivo_publicado_combina_com_os_sinais(classificador):
    sinais = classificador.analisar_lote([CargoEntrada(id="1", titulo="soldador")])[0].sinais
    assert 0 <= Confianca.carregar().calcular(sinais) <= 1
