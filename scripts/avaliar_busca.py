"""Compara busca léxica, semântica e híbrida nos cargos fictícios.

Uso: python scripts/avaliar_busca.py
"""

from pathlib import Path

from cbo.base import BaseCBO, ler_csv
from cbo.carregamento import carregar_busca
from cbo.normalizacao import normalizar

DATA = Path(__file__).resolve().parent.parent / "data"


def main():
    base = BaseCBO.carregar(DATA / "raw")
    busca = carregar_busca(base, DATA)
    cargos = ler_csv(DATA / "exemplos" / "cargos_ficticios.csv")
    print(f"{len(cargos)} cargos | top-1 | top-3 | top-10 | família top-1")
    for nome in ("lexica", "semantica", "hibrida", "exato + hibrida", "exato + semantica"):
        listas = []
        for cargo in cargos:
            titulo = normalizar(cargo["titulo"]).titulo
            exatos = base.buscar_exato(titulo) if nome.startswith("exato") else []
            metodo = getattr(busca, nome.split()[-1])
            lista = busca.melhores(metodo(titulo), 10)
            listas.append((exatos + [c for c in lista if c not in exatos])[:10])
        certo = [c["cbo"] for c in cargos]
        top = [sum(e in l[:k] for e, l in zip(certo, listas)) for k in (1, 3, 10)]
        familia = sum(e[:4] == l[0][:4] for e, l in zip(certo, listas))
        print(f"{nome}: {top[0]} | {top[1]} | {top[2]} | {familia}")
    print("\nErros de exato + semântica:")
    for cargo, lista in zip(cargos, listas):
        if lista[0] != cargo["cbo"]:
            posicao = lista.index(cargo["cbo"]) + 1 if cargo["cbo"] in lista else ">10"
            print(f"  {cargo['titulo']} -> {base.ocupacoes[lista[0]]} "
                  f"| esperado: {base.ocupacoes[cargo['cbo']]} (posição {posicao})")


if __name__ == "__main__":
    main()
