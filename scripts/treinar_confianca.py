"""Ajusta e mede a confiança, e grava src/cbo/confianca.json.

Uso: python scripts/treinar_confianca.py
"""

import json
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from cbo.base import BaseCBO, ler_csv
from cbo.carregamento import carregar_busca
from cbo.classificador import ARQUIVO_CONFIANCA, Classificador
from cbo.modelos import CargoEntrada

DATA = Path(__file__).resolve().parent.parent / "data"
LIMIAR_AUTO = 0.90
LIMIAR_REVISAR = 0.30


def criar_modelo():
    return make_pipeline(StandardScaler(), LogisticRegression())


def main():
    base = BaseCBO.carregar(DATA / "raw")
    classificador = Classificador(base, carregar_busca(base, DATA))
    cargos = ler_csv(DATA / "exemplos" / "cargos_ficticios.csv")
    # Textos que não são cargo: qualquer CBO sugerido para eles está errado.
    invalidos = [{"id": "-", "titulo": r["titulo"], "setor": "", "descricao": "", "cbo": ""}
                 for r in ler_csv(DATA / "exemplos" / "titulos_sem_cbo.csv")]
    validos = np.array([True] * len(cargos) + [False] * len(invalidos))
    cargos += invalidos
    analises = classificador.analisar_lote([CargoEntrada(**{k: c[k] for k in ("id", "titulo", "setor", "descricao")})
                                           for c in cargos])
    X = np.array([a.sinais for a in analises])
    y = np.array([a.codigos[0] == c["cbo"] for a, c in zip(analises, cargos)])
    print(f"top-1: {y[validos].sum()} de {validos.sum()} cargos válidos")

    # Cada cargo recebe a nota de um modelo que não o viu no ajuste.
    dobras = StratifiedKFold(5, shuffle=True, random_state=0)
    p = cross_val_predict(criar_modelo(), X, y, cv=dobras, method="predict_proba")[:, 1]
    print("\nlimiar | cargos válidos acima | certos entre eles | inválidos acima")
    for limiar in (0.2, 0.3, 0.4, 0.5, 0.7, 0.8, 0.85, 0.9, 0.95):
        acima = p >= limiar
        print(f"{limiar:.2f} | {(acima & validos).sum()} | {y[acima & validos].sum()} | {(acima & ~validos).sum()}")
    print("\nconfiança prevista x acerto real")
    for grupo in np.array_split(np.argsort(p), 4):
        print(f"{p[grupo].mean():.2f} x {y[grupo].mean():.2f}")
    print("\nerros:")
    for i in np.flatnonzero(~y & validos):
        print(f"  {p[i]:.2f} {cargos[i]['titulo']} -> {base.ocupacoes[analises[i].codigos[0]]}")

    escala, regressao = (passo for _, passo in criar_modelo().fit(X, y).steps)
    # Embute a escala nos pesos para a API não precisar dela.
    pesos = regressao.coef_[0] / escala.scale_
    intercepto = regressao.intercept_[0] - (pesos * escala.mean_).sum()
    ARQUIVO_CONFIANCA.write_text(json.dumps({
        "sinais": ["similaridade_titulo", "margem_x10", "similaridade_escrita"],
        "pesos": [round(float(v), 4) for v in pesos],
        "intercepto": round(float(intercepto), 4),
        "limiar_auto": LIMIAR_AUTO,
        "limiar_revisar": LIMIAR_REVISAR,
        "origem": f"{validos.sum()} cargos fictícios e {len(invalidos)} textos sem cargo",
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("\npesos:", pesos.round(2), intercepto.round(2))


if __name__ == "__main__":
    main()
