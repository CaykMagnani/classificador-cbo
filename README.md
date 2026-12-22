# classificador-cbo

[![CI](https://github.com/CaykMagnani/classificador-cbo/actions/workflows/ci.yml/badge.svg)](https://github.com/CaykMagnani/classificador-cbo/actions/workflows/ci.yml)

API que recebe títulos de cargo como as empresas escrevem (`"aux. adm. III"`, `"operador colhedora"`) e devolve o código **CBO** (Classificação Brasileira de Ocupações), com nível de confiança e revisão humana para os casos duvidosos.

**O problema:** o eSocial exige um CBO para cada cargo, mas os cadastros usam abreviações, gírias e grafias variadas. Classificar à mão é lento e sujeito a erro.

| Título recebido | CBO sugerido | Confiança | Status |
|---|---|---|---|
| aux. adm. III | 411005 – Auxiliar de escritório | 0,99 | `auto` |
| operador colhedora | 641005 – Operador de colheitadeira | 0,83 | `revisar` |
| asdf | – | 0,01 | `sem_match` |

## Como funciona

```mermaid
flowchart TD
    A[Título, setor e descrição] --> B[Normalização<br>abreviações, níveis, acentos]
    B --> C{Título já decidido<br>por uma pessoa?}
    C -- sim --> H[Usa a decisão]
    C -- não --> D[Busca por significado<br>em 10,5 mil títulos e sinônimos da CBO]
    D --> E[Confiança<br>regressão logística]
    E -- 0,90 ou mais --> F[auto]
    E -- 0,30 a 0,89 --> G[revisar]
    E -- menos de 0,30 --> I[sem_match]
    G --> J[Fila de revisão humana]
    I --> J
    J -- decisão --> C
```

- **Busca:** embeddings do [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small), um modelo pronto que roda em CPU com ONNX.
- **Confiança:** combina a semelhança de significado, a distância para o segundo candidato e a semelhança de escrita.
- **Revisão:** cada decisão passa a valer para o mesmo título. Se as pessoas discordarem, ele volta para revisão.

## Resultados

> **Atenção:** medidos em **100 cargos fictícios**, criados junto com o dicionário de abreviações. São otimistas e servem para comparar métodos, não para prever o acerto em produção. Falta validar com cargos reais.

| Método | CBO certo em 1º lugar | Entre os 3 primeiros |
|---|---|---|
| Texto idêntico, sem normalizar | 7% | – |
| Texto idêntico, normalizado | 47% | – |
| Semelhança de escrita (TF-IDF de pedaços de palavras) | 75% | 92% |
| Híbrida (escrita + significado) | 79% | 93% |
| Significado (embeddings) | 84% | 93% |
| **Significado + setor e descrição (usado na API)** | **89%** | **96%** |

A busca híbrida era o plano inicial, mas perdeu para os embeddings sozinhos e ficou de fora.

Com validação cruzada, 65 dos 100 cargos teriam status `auto`, 63 deles certos. Nenhum dos 30 textos que não são cargos ("a contratar", "xyz") passou como `auto`.

### Onde erra
- **Gírias e siglas:** "bituqueiro" e "ASG" recebem sugestões ruins e dependem da revisão humana.
- **Sinônimos da própria CBO:** "retireiro" consta na tabela só para búfalos, então a ordenha de vacas sai errada e com confiança alta.

## Rodando

Precisa de Python 3.11 ou mais novo.

```bash
git clone https://github.com/CaykMagnani/classificador-cbo.git
cd classificador-cbo
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python scripts/baixar_dados.py   # tabelas CBO e modelo, cerca de 510 MB
```

Crie uma chave de API. O comando mostra a chave e o item para `CBO_CHAVES`:

```bash
python -m cbo.autenticacao minha-maquina revisor
```

```bash
export CBO_CHAVES="minha-maquina:revisor:<hash>"
uvicorn cbo.api:app
```

A primeira partida leva mais tempo, porque calcula os vetores da tabela CBO. Depois, abra `http://127.0.0.1:8000/docs` e informe a chave em *Authorize*, ou use o terminal:

```bash
curl -X POST http://127.0.0.1:8000/v1/classificar \
  -H "Authorization: Bearer <chave>" \
  -H "Content-Type: application/json" \
  -d '{"itens": [{"id": "1", "titulo": "aux. adm. III"}], "top_k": 2}'
```

```json
{
  "resultados": [
    {
      "id": "1",
      "titulo": "aux. adm. III",
      "titulo_normalizado": "auxiliar administrativo",
      "nivel": "III",
      "cbo": "411005",
      "descricao_cbo": "Auxiliar de escritório",
      "confianca": 0.993,
      "status": "auto",
      "metodo": "exato",
      "candidatos": [
        {"cbo": "411005", "descricao": "Auxiliar de escritório", "score": 1.0},
        {"cbo": "252305", "descricao": "Secretária(o) executiva(o)", "score": 0.968}
      ],
      "revisao_id": null
    }
  ]
}
```

### Com Docker

Depois de baixar os dados, crie a chave, salve o item em um arquivo `.env` (`CBO_CHAVES=minha-maquina:revisor:<hash>`) e inicie:

```bash
docker compose run --rm api python -m cbo.autenticacao minha-maquina revisor
docker compose up
```

No Linux, se o seu usuário não for o 1000 (`id -u`), defina também `CBO_UID` e `CBO_GID` no `.env`.

## Endpoints

| Endpoint | Papel | Para quê |
|---|---|---|
| `POST /v1/classificar` | cliente ou revisor | Classifica até 1000 cargos; só `id` e `titulo` são obrigatórios |
| `GET /v1/revisao` | revisor | Lista os cargos pendentes |
| `POST /v1/revisao/{id}` | revisor | Decide: `{"cbo": "622110"}`, ou `{"cbo": null}` se não é um cargo |
| `POST /v1/feedback` | revisor | Fixa um título: `{"titulo": "retireiro", "cbo": "623115"}` |
| `GET /saude` | público | Verifica se a API está no ar |

## Testes e avaliação

```bash
pytest                               # não precisa dos dados
python scripts/avaliar_exato.py      # texto idêntico, com e sem normalização
python scripts/avaliar_busca.py      # compara os métodos de busca
python scripts/treinar_confianca.py  # mede e recalcula a confiança
```

## Limitações
- Ainda não validado com cargos reais. Até lá, trate também os `auto` como sugestão.
- A tabela CBO é de 2025 e não inclui as ocupações criadas em 2026.
- Uma decisão da revisão vale para todos os que usam a mesma API, e não fica registrado quem a tomou.
- Fora da sua máquina, publique atrás de HTTPS: sem ele, a chave trafega em texto aberto.
- A fila guarda dados dos clientes em `data/processed/revisao.db`, fora do git.
