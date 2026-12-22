"""Baixa as tabelas CBO e o modelo de embeddings para data/ (cerca de 510 MB).

Uso: python scripts/baixar_dados.py

As tabelas vêm de cópias públicas de 2025, mais completas que o CSV do site do
MTE. As versões são fixas para que os resultados do README possam ser repetidos.
"""

import csv
import hashlib
import re
import urllib.request
from pathlib import Path
from urllib.parse import quote

DATA = Path(__file__).resolve().parent.parent / "data"
OCUPACOES = "https://raw.githubusercontent.com/cartaproale/cbo-csv/0bd9b9f2584912ea1bb41311fe4365e88c9efefd/"
DEMAIS = "https://raw.githubusercontent.com/GravetoGeek/cbo/7c85df225f01328f4c3ee86c7dbf1feff9ed5484/"
MODELO = "https://huggingface.co/intfloat/multilingual-e5-small/resolve/614241f622f53c4eeff9890bdc4f31cfecc418b3/"
ARQUIVOS_MODELO = {
    "tokenizer.json": "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
    "onnx/model.onnx": "ca456c06b3a9505ddfd9131408916dd79290368331e7d76bb621f1cba6bc8665",
}
# As cópias trazem sinônimos e famílias como código: {'codigo': '10105', 'titulo': 'Brigadeiro'}
REGISTRO = re.compile(r"""'codigo':\s*'(\d+)',\s*'titulo':\s*(?:'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)")""")


def baixar(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=60) as resposta:
        return resposta.read()


def texto(dados: bytes) -> str:
    try:
        return dados.decode("utf-8-sig")
    except UnicodeDecodeError:
        return dados.decode("cp1252")


def ler_registros(nome: str, digitos: int) -> list[tuple[str, str]]:
    conteudo = texto(baixar(f"{DEMAIS}src/{nome}/infrastructure/driven/persistence/seed/{nome}.ts"))
    # A origem perdeu os zeros à esquerda: "10105" é "010105".
    registros = [(codigo.zfill(digitos), re.sub(r"\\(.)", r"\1", a or b).strip())
                 for codigo, a, b in REGISTRO.findall(conteudo)]
    if len(registros) != conteudo.count("'codigo':"):
        raise SystemExit(f"Formato inesperado na tabela {nome}")
    return registros


def gravar(nome: str, registros: list[tuple[str, str]]) -> None:
    with open(DATA / "raw" / f"cbo_{nome}.csv", "w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.writer(arquivo, delimiter=";")
        escritor.writerow(["codigo", "titulo"])
        escritor.writerows(registros)
    print(f"cbo_{nome}.csv: {len(registros)} linhas")


def baixar_tabelas() -> None:
    linhas = csv.reader(texto(baixar(OCUPACOES + quote("CBO2002 - Ocupacao.csv"))).splitlines(), delimiter=";")
    next(linhas)  # cabeçalho
    gravar("ocupacao", [(r[0].strip().zfill(6), r[1].strip()) for r in linhas if len(r) > 1])
    gravar("sinonimo", ler_registros("sinonimo", 6))


def baixar_modelo() -> None:
    pasta = DATA / "processed" / "modelo"
    pasta.mkdir(parents=True, exist_ok=True)
    for origem, esperado in ARQUIVOS_MODELO.items():
        destino = pasta / Path(origem).name
        if destino.exists() and sha256(destino) == esperado:
            print(f"{destino.name}: já baixado")
            continue
        print(f"{destino.name}: baixando...")
        # Só recebe o nome final depois de conferido, para não deixar arquivo pela metade.
        parcial = destino.with_suffix(".parcial")
        with urllib.request.urlopen(MODELO + origem, timeout=60) as resposta, open(parcial, "wb") as arquivo:
            while bloco := resposta.read(1 << 20):
                arquivo.write(bloco)
        if sha256(parcial) != esperado:
            parcial.unlink()
            raise SystemExit(f"{destino.name}: download corrompido, rode de novo")
        parcial.replace(destino)


def sha256(caminho: Path) -> str:
    with open(caminho, "rb") as arquivo:
        return hashlib.file_digest(arquivo, "sha256").hexdigest()


if __name__ == "__main__":
    baixar_tabelas()
    baixar_modelo()
    print("Pronto.")
