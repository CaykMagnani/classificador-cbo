"""Base de conhecimento: ocupações e sinônimos da CBO, com busca exata."""

import csv
from collections import defaultdict
from pathlib import Path

from cbo.normalizacao import chave


def ler_csv(caminho: Path) -> list[dict[str, str]]:
    with open(caminho, encoding="utf-8-sig", newline="") as arquivo:
        return list(csv.DictReader(arquivo, delimiter=";"))


class BaseCBO:
    def __init__(self, ocupacoes: dict[str, str], sinonimos: list[tuple[str, str]]):
        self.ocupacoes = ocupacoes
        self.sinonimos = sinonimos
        self._indice: dict[str, set[str]] = defaultdict(set)
        for codigo, titulo in [*ocupacoes.items(), *sinonimos]:
            self._indice[chave(titulo)].add(codigo)

    @classmethod
    def carregar(cls, pasta: Path) -> "BaseCBO":
        ocupacoes = {r["codigo"]: r["titulo"] for r in ler_csv(pasta / "cbo_ocupacao.csv")}
        sinonimos = [(r["codigo"], r["titulo"]) for r in ler_csv(pasta / "cbo_sinonimo.csv")]
        return cls(ocupacoes, sinonimos)

    def buscar_exato(self, titulo: str) -> list[str]:
        """Códigos cujo título ou sinônimo é igual. Mais de um significa ambiguidade."""
        return sorted(self._indice.get(chave(titulo), ()))
