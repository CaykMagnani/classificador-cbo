"""Carrega a base CBO, o modelo e os vetores a partir da pasta de dados."""

import hashlib
from pathlib import Path

import numpy as np

from cbo.base import BaseCBO
from cbo.busca import BuscaHibrida
from cbo.classificador import Classificador, Confianca
from cbo.embeddings import Embedder


def carregar_busca(base: BaseCBO, data: Path) -> BuscaHibrida:
    """Reaproveita os vetores enquanto a tabela CBO não mudar."""
    conteudo = repr([*base.ocupacoes.items(), *base.sinonimos]).encode()
    cache = data / "processed" / f"vetores_{hashlib.sha256(conteudo).hexdigest()[:12]}.npy"
    embedder = Embedder(data / "processed" / "modelo")
    busca = BuscaHibrida(base, embedder, np.load(cache) if cache.exists() else None)
    if not cache.exists():
        np.save(cache, busca.vetores)
    return busca


def carregar_classificador(data: Path) -> Classificador:
    base = BaseCBO.carregar(data / "raw")
    return Classificador(base, carregar_busca(base, data), Confianca.carregar())
