# classificador-cbo

[![CI](https://github.com/CaykMagnani/classificador-cbo/actions/workflows/ci.yml/badge.svg)](https://github.com/CaykMagnani/classificador-cbo/actions/workflows/ci.yml)

Classifica títulos de cargo livres (`"aux. adm. III"`, `"operador colhedora"`) no código **CBO** (Classificação Brasileira de Ocupações), com nível de confiança e fila de revisão humana.

**Problema:** no eSocial, todo cargo precisa de um CBO, mas os cadastros das empresas usam títulos abreviados e despadronizados. Classificar à mão é lento e cheio de erros.

## Como funciona (planejado)

```
título livre ──► normalização + regras ──► busca híbrida (BM25 + embeddings) ──► confiança calibrada
                                                                                   ├─ auto
                                                                                   ├─ revisar ──► revisão humana ──► vira sinônimo
                                                                                   └─ sem_match
```

## Roteiro

- [x] **Etapa 0** — estrutura do projeto e contrato da API (`src/cbo/modelos.py`)
- [x] **Etapa 1** — dados: tabela CBO + 100 cargos fictícios (cargos reais pendentes)
- [x] **Etapa 2** — normalização (abreviações, níveis, acentos) e match exato
- [x] **Etapa 3** — busca léxica (pedaços de palavras), semântica (embeddings) e híbrida
- [x] **Etapa 4** — setor e descrição na busca, confiança e status (recalibrar com cargos reais)
- [x] **Etapa 5** — API FastAPI
- [x] **Etapa 6** — revisão humana e feedback

## Rodando

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

Com as tabelas CBO em `data/raw/` (veja `data/README.md`), meça o match exato:

```bash
python scripts/avaliar_exato.py
```

Para a busca, baixe o modelo pronto [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) (cerca de 490 MB):

```bash
mkdir -p data/processed/modelo
curl -fL -o data/processed/modelo/tokenizer.json https://huggingface.co/intfloat/multilingual-e5-small/resolve/main/tokenizer.json
curl -fL -o data/processed/modelo/model.onnx https://huggingface.co/intfloat/multilingual-e5-small/resolve/main/onnx/model.onnx
python scripts/avaliar_busca.py
```

Para recalcular a confiança depois de mudar a busca ou os exemplos:

```bash
python scripts/treinar_confianca.py
```

## Usando a API

Com as tabelas CBO e o modelo nas pastas acima, crie uma chave. O papel `cliente` só classifica; `revisor` também usa a fila de revisão.

```bash
python -m cbo.autenticacao minha-maquina revisor
```

O comando mostra a chave e o item para `CBO_CHAVES`. Separe vários itens com vírgula; para revogar uma chave, remova o item e reinicie.

```bash
export CBO_CHAVES="minha-maquina:revisor:<hash>"
uvicorn cbo.api:app
```

```bash
curl -X POST http://127.0.0.1:8000/v1/classificar \
  -H "Authorization: Bearer <chave>" \
  -H "Content-Type: application/json" \
  -d '{"itens": [{"id": "1", "titulo": "aux. adm. III", "setor": "Financeiro", "descricao": "Arquiva documentos"}]}'
```

Só `id` e `titulo` são obrigatórios, com até 1000 cargos por chamada. A documentação interativa fica em `/docs` (botão *Authorize* para informar a chave).
Fora da sua máquina, publique a API atrás de HTTPS: sem ele, a chave trafega em texto aberto.

### Com Docker

As tabelas CBO e o modelo continuam em `data/`, fora da imagem. Crie uma chave:

```bash
docker compose run --rm api python -m cbo.autenticacao minha-maquina revisor
```

Coloque o item mostrado em um arquivo `.env` (`CBO_CHAVES=minha-maquina:revisor:<hash>`) e inicie:

```bash
docker compose up
```

No Linux, se o seu usuário não for o 1000 (`id -u`), defina também `CBO_UID` e `CBO_GID` no `.env`.

### Revisão humana

| Endpoint | Para quê |
|---|---|
| `GET /v1/revisao` | Lista os cargos pendentes (`revisar` e `sem_match`) |
| `POST /v1/revisao/{id}` | Decide: `{"cbo": "622110"}`, ou `{"cbo": null}` se não é um cargo |
| `POST /v1/feedback` | Fixa um título: `{"titulo": "retireiro", "cbo": "623115"}` |

Um título decidido passa a ser automático (`metodo: "aprendido"`) para todos que usam a mesma API.
Se as decisões divergirem, ele volta para revisão; o `feedback` substitui as decisões anteriores.
A fila guarda títulos, setores e descrições dos clientes em `data/processed/revisao.db`, fora do git.
