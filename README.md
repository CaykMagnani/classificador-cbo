# classificador-cbo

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
- [ ] **Etapa 3** — busca híbrida: BM25 + embeddings
- [ ] **Etapa 4** — avaliação e calibração da confiança
- [ ] **Etapa 5** — API FastAPI
- [ ] **Etapa 6** — revisão humana e feedback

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
