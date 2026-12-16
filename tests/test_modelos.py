import pytest
from pydantic import ValidationError

from cbo.modelos import CargoClassificado, RequisicaoClassificacao, Status


def test_aceita_requisicao_minima():
    req = RequisicaoClassificacao.model_validate(
        {"itens": [{"id": "1", "titulo": "aux. adm. III"}]}
    )
    assert req.itens[0].setor is None
    assert req.top_k == 3


def test_aceita_setor_e_descricao():
    req = RequisicaoClassificacao.model_validate(
        {"itens": [{"id": "1", "titulo": "operador colhedora",
                    "setor": "Agrícola", "descricao": "Opera colhedora de cana"}]}
    )
    assert req.itens[0].setor == "Agrícola"


@pytest.mark.parametrize("titulo", ["", "   "])
def test_rejeita_titulo_vazio(titulo):
    with pytest.raises(ValidationError):
        RequisicaoClassificacao.model_validate({"itens": [{"id": "1", "titulo": titulo}]})


def test_rejeita_lista_vazia():
    with pytest.raises(ValidationError):
        RequisicaoClassificacao.model_validate({"itens": []})


def test_cbo_precisa_ter_6_digitos():
    with pytest.raises(ValidationError):
        CargoClassificado(id="1", titulo="x", titulo_normalizado="x", cbo="4110",
                          confianca=0.9, status=Status.AUTO, metodo="teste")
