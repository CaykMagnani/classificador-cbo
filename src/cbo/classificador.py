"""Junta tudo: normaliza, busca, calcula a confiança e decide o status."""

import json
import math
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from cbo.base import BaseCBO
from cbo.busca import BuscaHibrida
from cbo.modelos import CargoClassificado, CargoEntrada, Candidato, Status
from cbo.normalizacao import chave_titulo, normalizar

ARQUIVO_CONFIANCA = Path(__file__).with_name("confianca.json")


@dataclass(frozen=True)
class Confianca:
    """Regressão logística: transforma os sinais em probabilidade de acerto."""

    pesos: tuple[float, ...]
    intercepto: float
    limiar_auto: float
    limiar_revisar: float

    @classmethod
    def carregar(cls, caminho: Path = ARQUIVO_CONFIANCA) -> "Confianca":
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        return cls(tuple(dados["pesos"]), dados["intercepto"],
                   dados["limiar_auto"], dados["limiar_revisar"])

    def calcular(self, sinais: list[float]) -> float:
        z = self.intercepto + sum(p * s for p, s in zip(self.pesos, sinais, strict=True))
        return 1 / (1 + math.exp(-z))

    def status(self, valor: float) -> Status:
        if valor >= self.limiar_auto:
            return Status.AUTO
        return Status.REVISAR if valor >= self.limiar_revisar else Status.SEM_MATCH


@dataclass(frozen=True)
class Analise:
    codigos: list[str]    # melhores CBOs, do mais ao menos provável
    notas: list[float]
    exato: bool           # o título é idêntico a um título ou sinônimo do 1º CBO
    sinais: list[float]   # entrada da Confianca


class Classificador:
    def __init__(self, base: BaseCBO, busca: BuscaHibrida, confianca: Confianca | None = None):
        self.base = base
        self.busca = busca
        self.confianca = confianca

    def analisar_lote(self, cargos: list[CargoEntrada], k: int = 3) -> list[Analise]:
        titulos = [normalizar(c.titulo).titulo for c in cargos]
        contextos = [" ".join(p for p in (t, c.setor, c.descricao) if p)
                     for t, c in zip(titulos, cargos)]
        # Vetorizar tudo de uma vez, sem repetir textos, é bem mais rápido que um a um.
        unicos = list(dict.fromkeys([*titulos, *contextos]))
        vetores = dict(zip(unicos, self.busca.vetorizar(unicos))) if unicos else {}
        return [self._analisar(t, vetores[t], vetores[c], k) for t, c in zip(titulos, contextos)]

    def _analisar(self, titulo: str, vetor_titulo: np.ndarray, vetor_contexto: np.ndarray, k: int) -> Analise:
        so_titulo = self.busca.semantica_vetor(vetor_titulo)
        notas = (so_titulo + self.busca.semantica_vetor(vetor_contexto)) / 2

        ordem = np.argsort(-notas, kind="stable")[: max(k, 2)]
        codigos = [self.busca.codigos[i] for i in ordem]
        primeiro = ordem[0]
        exato = codigos[0] in self.base.buscar_exato(titulo)
        margem = notas[ordem[0]] - notas[ordem[1]]
        # A margem varia em centésimos; x10 a deixa na escala dos outros sinais.
        sinais = [float(so_titulo[primeiro]), float(margem * 10),
                  float(self.busca.lexica(titulo)[primeiro])]
        return Analise(codigos[:k], [float(notas[i]) for i in ordem[:k]], exato, sinais)

    def classificar_lote(self, cargos: list[CargoEntrada], top_k: int = 3,
                         aprendidos: Mapping[str, Counter[str]] | None = None) -> list[CargoClassificado]:
        """aprendidos: escolhas humanas por título; valem mais que o modelo."""
        if self.confianca is None:
            raise ValueError("classificar exige uma Confianca")
        # Título só com pontuação não tem o que buscar.
        validos = [c for c in cargos if normalizar(c.titulo).titulo]
        analises = iter(self.analisar_lote(validos, top_k))
        aprendidos = aprendidos or {}
        return [self._montar(c, next(analises) if normalizar(c.titulo).titulo else None,
                             aprendidos.get(chave_titulo(c.titulo))) for c in cargos]

    def classificar(self, cargo: CargoEntrada, top_k: int = 3) -> CargoClassificado:
        return self.classificar_lote([cargo], top_k)[0]

    def _montar(self, cargo: CargoEntrada, analise: Analise | None, votos: Counter[str] | None) -> CargoClassificado:
        normalizado = normalizar(cargo.titulo)
        comum = {"id": cargo.id, "titulo": cargo.titulo,
                 "titulo_normalizado": normalizado.titulo, "nivel": normalizado.nivel}
        if analise is None:
            return CargoClassificado(**comum, confianca=0, status=Status.SEM_MATCH, metodo="nenhum")

        if votos:
            cbo, quantos = votos.most_common(1)[0]
            valor = quantos / votos.total()
            # Se as pessoas discordaram, o título depende do contexto: revisar.
            status = Status.AUTO if len(votos) == 1 else Status.REVISAR
            metodo = "aprendido"
        else:
            valor = self.confianca.calcular(analise.sinais)
            status = self.confianca.status(valor)
            # Sem confiança mínima não sugerimos código, só mostramos os candidatos.
            cbo = None if status is Status.SEM_MATCH else analise.codigos[0]
            metodo = "exato" if analise.exato else "semantico"
        return CargoClassificado(
            **comum,
            cbo=cbo,
            descricao_cbo=self.base.ocupacoes[cbo] if cbo else None,
            confianca=round(valor, 3),
            status=status,
            metodo=metodo,
            candidatos=[
                Candidato(cbo=c, descricao=self.base.ocupacoes[c], score=round(min(max(n, 0), 1), 3))
                for c, n in zip(analise.codigos, analise.notas)
            ],
        )
