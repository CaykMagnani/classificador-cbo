from cbo.base import BaseCBO

BASE = BaseCBO(
    {"411005": "Auxiliar de escritório", "514320": "Faxineiro", "512115": "Empregado doméstico faxineiro"},
    [("411005", "Auxiliar administrativo"), ("514320", "Limpador"), ("512115", "Limpador")],
)


def test_encontra_por_titulo_e_por_sinonimo():
    assert BASE.buscar_exato("AUXILIAR ESCRITORIO") == ["411005"]
    assert BASE.buscar_exato("auxiliar administrativo") == ["411005"]


def test_devolve_todos_quando_ambiguo():
    assert BASE.buscar_exato("limpador") == ["512115", "514320"]


def test_sem_match():
    assert BASE.buscar_exato("astronauta") == []
    assert BASE.buscar_exato("") == []
