import pytest

from cbo.normalizacao import TituloNormalizado, chave, normalizar


@pytest.mark.parametrize(
    ("entrada", "titulo", "nivel"),
    [
        ("aux. adm. III", "auxiliar administrativo", "III"),
        ("AUX.ADM.", "auxiliar administrativo", None),
        ("Téc. Segurança do Trabalho Pl", "tecnico seguranca do trabalho", "PLENO"),
        ("  Soldador   2 ", "soldador", "II"),
        ("operador colhedora", "operador colhedora", None),
        ("trab rural", "trabalhador rural", None),
        ("tec seg trab", "tecnico seguranca trabalho", None),
        ("V", "v", None),  # sozinho não é nível
        ("...", "", None),
    ],
)
def test_normalizar(entrada, titulo, nivel):
    assert normalizar(entrada) == TituloNormalizado(titulo, nivel)


def test_chave_ignora_palavras_de_ligacao():
    assert chave("Auxiliar de Escritório") == chave("auxiliar escritorio")
