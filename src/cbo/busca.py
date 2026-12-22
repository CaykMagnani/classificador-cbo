"""Busca híbrida: junta semelhança de escrita com semelhança de significado."""

from collections.abc import Callable

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from cbo.base import BaseCBO
from cbo.normalizacao import limpar

K_RRF = 60  # valor usual do Reciprocal Rank Fusion


class BuscaHibrida:
    def __init__(self, base: BaseCBO, embedder: Callable, vetores: np.ndarray | None = None):
        pares = [*base.ocupacoes.items(), *base.sinonimos]
        self._textos = [limpar(titulo) for _, titulo in pares]
        self.codigos = sorted(base.ocupacoes)
        posicao = {c: i for i, c in enumerate(self.codigos)}
        self._dono = np.array([posicao[c] for c, _ in pares])
        self._embedder = embedder
        # Pedaços de 2 a 4 letras toleram abreviação e erro de digitação.
        self._tfidf = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True)
        self._lexico = self._tfidf.fit_transform(self._textos)
        self.vetores = embedder(self._textos) if vetores is None else vetores
        if len(self.vetores) != len(self._textos):
            raise ValueError("vetores não correspondem à base CBO; gere o índice de novo")

    def _por_codigo(self, notas: np.ndarray) -> np.ndarray:
        """A nota de um CBO é a do seu título ou sinônimo mais parecido."""
        melhor = np.full(len(self.codigos), -1.0)
        np.maximum.at(melhor, self._dono, notas)
        return melhor

    def lexica(self, titulo: str) -> np.ndarray:
        return self._por_codigo((self._lexico @ self._tfidf.transform([limpar(titulo)]).T).toarray().ravel())

    def vetorizar(self, textos: list[str]) -> np.ndarray:
        return self._embedder([limpar(t) for t in textos])

    def semantica(self, titulo: str) -> np.ndarray:
        return self.semantica_vetor(self.vetorizar([titulo])[0])

    def semantica_vetor(self, vetor: np.ndarray) -> np.ndarray:
        return self._por_codigo(self.vetores @ vetor)

    def hibrida(self, titulo: str) -> np.ndarray:
        """Soma por posição no ranking, porque as duas notas têm escalas diferentes."""
        total = np.zeros(len(self.codigos))
        for notas in (self.lexica(titulo), self.semantica(titulo)):
            posicoes = np.empty(len(notas))
            posicoes[np.argsort(-notas, kind="stable")] = np.arange(1, len(notas) + 1)
            total += 1 / (K_RRF + posicoes)
        return total

    def melhores(self, notas: np.ndarray, k: int) -> list[str]:
        return [self.codigos[i] for i in np.argsort(-notas, kind="stable")[:k]]
