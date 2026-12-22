"""Transforma títulos livres em uma forma padronizada.

"Aux. Adm. III" -> titulo "auxiliar administrativo", nivel "III"
"""

import re
import unicodedata
from dataclasses import dataclass

# Uma abreviação só entra aqui se tiver um único sentido provável em cargos.
# As ambíguas ("emp", "conf", "merc") ficam de fora: melhor revisar que errar.
ABREVIACOES = {
    "adm": "administrativo", "admin": "administrativo", "administ": "administrativo",
    "adv": "advogado", "agric": "agricola", "ajud": "ajudante", "almox": "almoxarifado",
    "anal": "analista", "assist": "assistente", "asst": "assistente", "aux": "auxiliar",
    "contab": "contabilidade", "coord": "coordenador", "coz": "cozinha",
    "dep": "departamento", "depto": "departamento", "desenv": "desenvolvimento",
    "dev": "desenvolvedor", "dir": "diretor", "dp": "departamento pessoal",
    "eletric": "eletricista", "enc": "encarregado", "encarreg": "encarregado",
    "enf": "enfermagem", "eng": "engenheiro", "exped": "expedicao", "ger": "gerente",
    "insp": "inspetor", "limp": "limpeza", "lubrif": "lubrificador",
    "manut": "manutencao", "maq": "maquinas", "mec": "mecanico", "mot": "motorista",
    "op": "operador", "oper": "operador", "pgto": "pagamento", "prod": "producao",
    "recep": "recepcionista", "rh": "recursos humanos", "seg": "seguranca",
    "serv": "servicos", "sist": "sistemas", "sup": "supervisor", "superv": "supervisor",
    "tec": "tecnico", "ti": "tecnologia da informacao", "trab": "trabalho",
    "vend": "vendedor",
}

NIVEIS = {
    "i": "I", "ii": "II", "iii": "III", "iv": "IV", "v": "V",
    "1": "I", "2": "II", "3": "III", "4": "IV", "5": "V",
    "jr": "JUNIOR", "junior": "JUNIOR", "pl": "PLENO", "pleno": "PLENO",
    "sr": "SENIOR", "senior": "SENIOR",
}

# Palavras de ligação: ignoradas só na comparação, não no título exibido.
LIGACOES = {"a", "as", "ao", "o", "os", "de", "da", "das", "do", "dos", "e", "em", "na", "no", "para"}


@dataclass(frozen=True)
class TituloNormalizado:
    titulo: str
    nivel: str | None = None


def limpar(texto: str) -> str:
    """Minúsculas, sem acento, sem pontuação e sem espaço repetido."""
    decomposto = unicodedata.normalize("NFKD", texto.lower())
    sem_acento = "".join(c for c in decomposto if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", sem_acento).split())


def normalizar(texto: str) -> TituloNormalizado:
    palavras = limpar(texto).split()
    # O nível só vale no fim e nunca é o título inteiro.
    nivel = None
    if len(palavras) > 1 and palavras[-1] in NIVEIS:
        nivel = NIVEIS[palavras.pop()]
    # "trab rural" é trabalhador; em "seg trab" continua sendo trabalho.
    if palavras and palavras[0] == "trab":
        palavras[0] = "trabalhador"
    return TituloNormalizado(" ".join(ABREVIACOES.get(p, p) for p in palavras), nivel)


def chave(texto: str) -> str:
    """Forma usada para comparar: "auxiliar de escritorio" == "auxiliar escritorio"."""
    return " ".join(p for p in limpar(texto).split() if p not in LIGACOES)


def chave_titulo(texto: str) -> str:
    """Identifica um título: "Aux. Adm. II" e "auxiliar administrativo" têm a mesma chave."""
    return chave(normalizar(texto).titulo)
