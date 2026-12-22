# Dados

`raw/` e `processed/` não são versionados (veja `.gitignore`): dados de clientes ficam só na sua máquina.

## `exemplos/` — versionado
`cargos_ficticios.csv`: 100 cargos **inventados** para desenvolvimento, com o CBO esperado.
`titulos_sem_cbo.csv`: textos que não são cargo, para a confiança aprender a recusar.
Não servem para medir o acerto no uso real.

## `raw/` — arquivos como chegam

| Arquivo | Origem | Conteúdo esperado |
|---|---|---|
| `cbo_ocupacao.csv` | CBO 2002 | `codigo;titulo` (6 dígitos) |
| `cbo_sinonimo.csv` | CBO 2002 | `codigo;titulo` (6 dígitos) |
| `cbo_familia.csv` | CBO 2002 | `codigo;titulo` (4 dígitos) |
| `cbo_perfil.csv` | CBO 2002 | atividades por ocupação |
| `cargos_rotulados.json` | Seu sistema, cargos **com** CBO | id, titulo, setor, descricao, cbo |
| `cargos_sem_cbo.json` | Seu sistema, cargos **sem** CBO | id, titulo, setor, descricao |

As tabelas CBO usam `;` e UTF-8. Versão atual: 2025, de cópias públicas
([ocupações](https://github.com/cartaproale/cbo-csv), [demais](https://github.com/GravetoGeek/cbo)),
porque o CSV do site do MTE estava mais antigo. Faltam as ocupações criadas em 2026.

Anonimize antes de copiar: sem nome de empresa, de cliente ou de pessoa.

## `processed/` — gerado pelos scripts
Bases limpas e índices criados a partir de `raw/`.
