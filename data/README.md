# Dados

Nada aqui dentro é versionado (veja `.gitignore`): dados de clientes ficam só na sua máquina.

## `raw/` — arquivos como chegam

| Arquivo | Origem | Conteúdo esperado |
|---|---|---|
| `cbo_ocupacao.csv` | Tabela oficial CBO 2002 (MTE) | código (6 dígitos), título da ocupação |
| `cbo_sinonimo.csv` | Tabela oficial CBO 2002 (MTE) | código (6 dígitos), sinônimo |
| `cbo_familia.csv` | Tabela oficial CBO 2002 (MTE) | código (4 dígitos), título da família |
| `cargos_rotulados.json` | Seu sistema, cargos **com** CBO | id, titulo, setor, descricao, cbo |
| `cargos_sem_cbo.json` | Seu sistema, cargos **sem** CBO | id, titulo, setor, descricao |

Anonimize antes de copiar: sem nome de empresa, de cliente ou de pessoa.

## `processed/` — gerado pelos scripts
Bases limpas e índices criados a partir de `raw/`.
