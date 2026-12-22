"""Fila de revisão humana e títulos aprendidos com ela, em SQLite."""

import json
import sqlite3
from collections import Counter, defaultdict
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from cbo.modelos import CargoClassificado, CargoEntrada, ItemRevisao, Status
from cbo.normalizacao import chave_titulo

ESQUEMA = """
CREATE TABLE IF NOT EXISTS revisao (
    id INTEGER PRIMARY KEY,
    chave TEXT NOT NULL,
    titulo TEXT NOT NULL,
    setor TEXT NOT NULL,
    descricao TEXT NOT NULL,
    cbo_sugerido TEXT,
    confianca REAL NOT NULL,
    candidatos TEXT NOT NULL,
    situacao TEXT NOT NULL DEFAULT 'pendente',  -- pendente, resolvida ou descartada
    cbo_final TEXT,
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    resolvido_em TEXT
);
-- O mesmo cargo reenviado não entra duas vezes na fila.
CREATE UNIQUE INDEX IF NOT EXISTS revisao_aberta
    ON revisao (chave, setor, descricao) WHERE situacao != 'resolvida';
CREATE TABLE IF NOT EXISTS decisao (
    id INTEGER PRIMARY KEY,
    chave TEXT NOT NULL,
    cbo TEXT NOT NULL,
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS decisao_chave ON decisao (chave);
"""


class RevisaoInexistente(Exception):
    pass


class RevisaoEncerrada(Exception):
    pass


class Revisoes:
    def __init__(self, caminho: Path):
        self._caminho = caminho
        with self._conexao() as con:
            con.executescript(ESQUEMA)

    @contextmanager
    def _conexao(self) -> Iterator[sqlite3.Connection]:
        """Uma conexão por operação: a API atende em várias threads."""
        con = sqlite3.connect(self._caminho, timeout=10)
        con.row_factory = sqlite3.Row
        try:
            with con:  # confirma no fim ou desfaz se der erro
                yield con
        finally:
            con.close()

    def aprendidos(self) -> dict[str, Counter[str]]:
        """Para cada título, quantas vezes cada CBO foi escolhido por uma pessoa."""
        votos: dict[str, Counter[str]] = defaultdict(Counter)
        with self._conexao() as con:
            for r in con.execute("SELECT chave, cbo, COUNT(*) AS n FROM decisao GROUP BY chave, cbo"):
                votos[r["chave"]][r["cbo"]] = r["n"]
        return dict(votos)

    def enfileirar(self, cargos: list[CargoEntrada], resultados: list[CargoClassificado]) -> None:
        """Põe na fila o que não é automático e preenche revisao_id nos resultados."""
        with self._conexao() as con:
            for cargo, r in zip(cargos, resultados, strict=True):
                if r.status is Status.AUTO or not r.titulo_normalizado:
                    continue
                identidade = (chave_titulo(cargo.titulo), cargo.setor or "", cargo.descricao or "")
                con.execute(
                    "INSERT INTO revisao (chave, setor, descricao, titulo, cbo_sugerido, confianca, candidatos)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT DO NOTHING",
                    (*identidade, cargo.titulo, r.cbo, r.confianca,
                     json.dumps([c.model_dump() for c in r.candidatos], ensure_ascii=False)),
                )
                linha = con.execute(
                    "SELECT id, situacao FROM revisao WHERE chave = ? AND setor = ? AND descricao = ?"
                    " AND situacao != 'resolvida'", identidade).fetchone()
                # Já descartado por uma pessoa: não volta para a fila.
                r.revisao_id = linha["id"] if linha["situacao"] == "pendente" else None

    def pendentes(self, limite: int, depois_de: int) -> list[ItemRevisao]:
        with self._conexao() as con:
            linhas = con.execute(
                "SELECT * FROM revisao WHERE situacao = 'pendente' AND id > ? ORDER BY id LIMIT ?",
                (depois_de, limite)).fetchall()
        return [ItemRevisao(id=r["id"], titulo=r["titulo"], setor=r["setor"] or None,
                            descricao=r["descricao"] or None, cbo_sugerido=r["cbo_sugerido"],
                            confianca=r["confianca"], candidatos=json.loads(r["candidatos"]))
                for r in linhas]

    def decidir(self, revisao_id: int, cbo: str | None) -> None:
        """Encerra um item. Sem CBO, o texto é descartado e nada é aprendido."""
        with self._conexao() as con:
            # A condição no UPDATE impede que duas pessoas decidam o mesmo item.
            mudou = con.execute(
                "UPDATE revisao SET situacao = ?, cbo_final = ?, resolvido_em = CURRENT_TIMESTAMP"
                " WHERE id = ? AND situacao = 'pendente'",
                ("resolvida" if cbo else "descartada", cbo, revisao_id)).rowcount
            if not mudou:
                existe = con.execute("SELECT 1 FROM revisao WHERE id = ?", (revisao_id,)).fetchone()
                raise RevisaoEncerrada if existe else RevisaoInexistente
            if cbo:
                con.execute("INSERT INTO decisao (chave, cbo) SELECT chave, ? FROM revisao WHERE id = ?",
                            (cbo, revisao_id))

    def definir(self, titulo: str, cbo: str) -> None:
        """Fixa o CBO de um título, substituindo as decisões anteriores."""
        chave = chave_titulo(titulo)
        with self._conexao() as con:
            con.execute("DELETE FROM decisao WHERE chave = ?", (chave,))
            con.execute("INSERT INTO decisao (chave, cbo) VALUES (?, ?)", (chave, cbo))
