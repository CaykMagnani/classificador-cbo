"""Junta tudo: normaliza, busca, calcula a confiança e decide o status."""

import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from cbo.base import BaseCBO
from cbo.busca import BuscaHibrida
from cbo.modelos import CargoClassificado, CargoEntrada, Candidato, Status
from cbo.normalizacao import normalizar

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

    def analisar(self, cargo: CargoEntrada, k: int = 3) -> Analise:
        titulo = normalizar(cargo.titulo).titulo
        so_titulo = self.busca.semantica(titulo)
        contexto = " ".join(p for p in (titulo, cargo.setor, cargo.descricao) if p)
        notas = so_titulo if contexto == titulo else (so_titulo + self.busca.semantica(contexto)) / 2

        ordem = np.argsort(-notas, kind="stable")[: max(k, 2)]
        codigos = [self.busca.codigos[i] for i in ordem]
        primeiro = ordem[0]
        exato = codigos[0] in self.base.buscar_exato(titulo)
        margem = notas[ordem[0]] - notas[ordem[1]]
        # A margem varia em centésimos; x10 a deixa na escala dos outros sinais.
        sinais = [float(so_titulo[primeiro]), float(margem * 10),
                  float(self.busca.lexica(titulo)[primeiro])]
        return Analise(codigos[:k], [float(notas[i]) for i in ordem[:k]], exato, sinais)

    def classificar(self, cargo: CargoEntrada, top_k: int = 3) -> CargoClassificado:
        if self.confianca is None:
            raise ValueError("classificar exige uma Confianca")
        normalizado = normalizar(cargo.titulo)
        comum = {"id": cargo.id, "titulo": cargo.titulo,
                 "titulo_normalizado": normalizado.titulo, "nivel": normalizado.nivel}
        if not normalizado.titulo:
            return CargoClassificado(**comum, confianca=0, status=Status.SEM_MATCH, metodo="nenhum")

        analise = self.analisar(cargo, top_k)
        valor = self.confianca.calcular(analise.sinais)
        status = self.confianca.status(valor)
        # Sem confiança mínima não sugerimos código, só mostramos os candidatos.
        cbo = None if status is Status.SEM_MATCH else analise.codigos[0]
        return CargoClassificado(
            **comum,
            cbo=cbo,
            descricao_cbo=self.base.ocupacoes[cbo] if cbo else None,
            confianca=round(valor, 3),
            status=status,
            metodo="exato" if analise.exato else "semantico",
            candidatos=[
                Candidato(cbo=c, descricao=self.base.ocupacoes[c], score=round(min(max(n, 0), 1), 3))
                for c, n in zip(analise.codigos, analise.notas)
            ],
        )
