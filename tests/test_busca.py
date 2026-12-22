import numpy as np
import pytest

from cbo.base import BaseCBO
from cbo.busca import BuscaHibrida

BASE = BaseCBO(
    {"411005": "Auxiliar de escritório", "641005": "Operador de colheitadeira", "724315": "Soldador"},
    [("411005", "Auxiliar administrativo")],
)


def embedder_falso(textos):
    """Um eixo por assunto, para testar sem baixar o modelo."""
    assuntos = ("auxiliar", "colh", "sold")
    return np.array([[float(a in t) for a in assuntos] for t in textos], dtype=np.float32)


@pytest.fixture
def busca():
    return BuscaHibrida(BASE, embedder_falso)


@pytest.mark.parametrize("metodo", ["lexica", "semantica", "hibrida"])
def test_encontra_o_mais_parecido(busca, metodo):
    notas = getattr(busca, metodo)("operador colhedora")
    assert busca.melhores(notas, 1) == ["641005"]


def test_sinonimo_conta_para_a_ocupacao(busca):
    assert busca.melhores(busca.lexica("auxiliar administrativo"), 1) == ["411005"]


def test_recusa_vetores_de_outra_base():
    with pytest.raises(ValueError):
        BuscaHibrida(BASE, embedder_falso, np.zeros((1, 3)))
