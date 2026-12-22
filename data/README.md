# Dados

Para preencher `raw/` e o modelo em `processed/`, rode `python scripts/baixar_dados.py`.
As duas pastas ficam fora do git, porque também podem receber dados de clientes.

| Pasta | Conteúdo |
|---|---|
| `exemplos/cargos_ficticios.csv` | 100 cargos **inventados**, com o CBO esperado |
| `exemplos/titulos_sem_cbo.csv` | 30 textos que não são cargos, para a confiança aprender a recusar |
| `raw/cbo_ocupacao.csv` | 2.719 ocupações da CBO 2002 (`codigo;titulo`) |
| `raw/cbo_sinonimo.csv` | 7.804 sinônimos (`codigo;titulo`) |
| `processed/` | modelo, vetores da tabela CBO e fila de revisão |

As tabelas são de 2025 e vêm de cópias públicas ([ocupações](https://github.com/cartaproale/cbo-csv),
[sinônimos](https://github.com/GravetoGeek/cbo)), porque o CSV do site do MTE estava mais antigo.

Ao usar cargos reais, retire antes nomes de empresas e pessoas, CPF, CNPJ e matrícula.
