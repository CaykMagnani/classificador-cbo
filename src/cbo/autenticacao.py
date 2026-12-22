"""Chaves de API com dois papéis: cliente (classifica) e revisor (também revisa).

O servidor só conhece o hash das chaves, na variável CBO_CHAVES:
    nome:papel:sha256,nome:papel:sha256
Para criar uma chave: python -m cbo.autenticacao NOME PAPEL
"""

import argparse
import hashlib
import hmac
import re
import secrets
from dataclasses import dataclass
from enum import Enum
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer


class Papel(str, Enum):
    CLIENTE = "cliente"
    REVISOR = "revisor"


@dataclass(frozen=True)
class Chave:
    nome: str
    papel: Papel
    hash: str


def calcular_hash(chave: str) -> str:
    # SHA-256 simples basta porque a chave é aleatória e longa, não uma senha.
    return hashlib.sha256(chave.encode()).hexdigest()


def ler_chaves(texto: str) -> list[Chave]:
    """Falha se não houver chave válida: a API nunca sobe aberta por engano."""
    chaves = []
    for posicao, item in enumerate((i.strip() for i in texto.split(",") if i.strip()), start=1):
        partes = item.split(":")
        if (len(partes) != 3 or not partes[0] or partes[1] not in {p.value for p in Papel}
                or not re.fullmatch(r"[0-9a-f]{64}", partes[2])):
            # Sem mostrar o item: alguém pode ter colado a chave no lugar do hash.
            raise ValueError(f"CBO_CHAVES: item {posicao} inválido, use nome:papel:sha256")
        chaves.append(Chave(partes[0], Papel(partes[1]), partes[2]))
    if not chaves:
        raise ValueError("Defina CBO_CHAVES. Crie uma chave com: python -m cbo.autenticacao NOME PAPEL")
    return chaves


esquema = HTTPBearer(auto_error=False, description="Chave de API")


def autenticar(request: Request,
               credencial: Annotated[HTTPAuthorizationCredentials | None, Depends(esquema)]) -> Chave:
    if credencial:
        recebido = calcular_hash(credencial.credentials)
        for chave in request.app.state.chaves:
            if hmac.compare_digest(chave.hash, recebido):
                return chave
    raise HTTPException(401, "Chave de API ausente ou inválida", headers={"WWW-Authenticate": "Bearer"})


def exigir_revisor(chave: Annotated[Chave, Depends(autenticar)]) -> Chave:
    if chave.papel is not Papel.REVISOR:
        raise HTTPException(403, "Esta chave não permite revisar")
    return chave


def main() -> None:
    parser = argparse.ArgumentParser(description="Cria uma chave de API.")
    parser.add_argument("nome", help="quem vai usar, ex.: folha-pagamento")
    parser.add_argument("papel", choices=[p.value for p in Papel])
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", args.nome):
        parser.error("no nome, use só letras sem acento, números, ponto, hífen e _")
    chave = f"cbo_{secrets.token_urlsafe(32)}"
    print(f"Chave (entregue a quem vai usar; não será mostrada de novo):\n  {chave}")
    print(f"Item para CBO_CHAVES no servidor:\n  {args.nome}:{args.papel}:{calcular_hash(chave)}")


if __name__ == "__main__":
    main()
