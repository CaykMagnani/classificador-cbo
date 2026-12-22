"""Mede quanto o match exato resolve, com e sem normalização.

Uso: python scripts/avaliar_exato.py
"""

from pathlib import Path

from cbo.base import BaseCBO, ler_csv
from cbo.normalizacao import normalizar

DATA = Path(__file__).resolve().parent.parent / "data"


def medir(nome, base, cargos, preparar):
    certos, errados, ambiguos = [], [], []
    for cargo in cargos:
        codigos = base.buscar_exato(preparar(cargo["titulo"]))
        if len(codigos) > 1:
            ambiguos.append(cargo)
        elif codigos:
            (certos if codigos[0] == cargo["cbo"] else errados).append((cargo, codigos[0]))
    sem = len(cargos) - len(certos) - len(errados) - len(ambiguos)
    print(f"{nome}: {len(certos)} certos, {len(errados)} errados, "
          f"{len(ambiguos)} ambíguos, {sem} sem match (de {len(cargos)})")
    for cargo, codigo in errados:
        print(f"  errado: {cargo['titulo']!r} -> {codigo} {base.ocupacoes[codigo]} "
              f"(esperado {cargo['cbo']} {base.ocupacoes[cargo['cbo']]})")


def main():
    base = BaseCBO.carregar(DATA / "raw")
    cargos = ler_csv(DATA / "exemplos" / "cargos_ficticios.csv")
    invalidos = [c["id"] for c in cargos if c["cbo"] not in base.ocupacoes]
    if invalidos:
        raise SystemExit(f"CBO inexistente nos cargos: {invalidos}")
    medir("Título original", base, cargos, lambda t: t)
    medir("Normalizado", base, cargos, lambda t: normalizar(t).titulo)


if __name__ == "__main__":
    main()
