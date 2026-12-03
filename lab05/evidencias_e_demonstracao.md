# Catálogo de Evidências, Materiais Técnicos e Roteiro de Demonstração

**Experimento:** Comparação de desempenho e consumo de recursos entre PostgreSQL 17 e PostgreSQL 18  
**Issue:** `#71` — `[ LAB05S03 ] Preparar documento e apresentação dos resultados`  
**Data de revisão:** 02/12/2026  

Este documento organiza todos os scripts, infraestrutura, conjuntos de dados, logs, relatórios, gráficos e evidências externas versionados em `lab05/`, além de fornecer o roteiro verificado para demonstração técnica durante a apresentação.

---

## 1. Inventário Completo dos Materiais Técnicos Versionados

### 1.1 Documentação por Sprint e Entregas Finais

| Arquivo | Sprint / Issue | Papel no Projeto |
| :--- | :---: | :--- |
| [README.md](README.md) | Base | Enunciado oficial da disciplina (`LAB05`). |
| [contextualizacao_lab05_postgresql.md](contextualizacao_lab05_postgresql.md) | Base | Contexto permanente, tema, escopo e regras de governança. |
| [planejamento_metodologico.md](planejamento_metodologico.md) | S01 / `#63` | Critérios do PostgreSQL, RQ, 7 categorias (v1), GQM, hipóteses e ameaças (v1). |
| [planejamento_coleta_ambiente.md](planejamento_coleta_ambiente.md) | S01 / `#64` | Requisitos técnicos, Docker, definição das métricas, ética e resultados do piloto. |
| [planejamento_analise_estatistica.md](planejamento_analise_estatistica.md) | S01 / `#65` | Escalas de medição, árvore de testes estatísticos, Bonferroni, efeito e checklist gráfico. |
| [execucao_validacao_coleta.md](execucao_validacao_coleta.md) | S02 / `#66` | Registro da coleta definitiva, adaptação nativa, auditoria `pg_settings` e validação. |
| [metodologia_e_ameacas_validade.md](metodologia_e_ameacas_validade.md) | S02 / `#67` | Revisão metodológica pós-execução, 7 categorias definitivas e 4 domínios de ameaças. |
| [analise_estatistica.md](analise_estatistica.md) | S02 / `#68` | Estatística descritiva, testes inferenciais, sensibilidade, correlações e gráficos `01`–`06`. |
| [relatorio_impacto_resultados.md](relatorio_impacto_resultados.md) | S03 / `#69` | Significância vs. relevância prática, fontes públicas, cenários de frota/OOMKill e gráficos `07`–`10`. |
| [documentacao_metodologica_consolidada.md](documentacao_metodologica_consolidada.md) | S03 / `#70` | Consolidação metodológica S01–S03, 7 categorias definitivas, conceitos teóricos, conclusões e limitações. |
| [documento_final.md](documento_final.md) | S03 / `#71` | **Documento final consolidado** cobrindo todos os requisitos de entrega do LAB05. |
| [apresentacao_resultados.md](apresentacao_resultados.md) | S03 / `#71` | **Roteiro cronometrado da apresentação (10 min)** com slides, falas e Q&A da banca. |
| [evidencias_e_demonstracao.md](evidencias_e_demonstracao.md) | S03 / `#71` | **Este catálogo** de organização técnica, evidências e demonstração verificada. |

### 1.2 Infraestrutura, Scripts e Testes Automatizados

| Caminho | Descrição Técnica |
| :--- | :--- |
| [requirements.txt](requirements.txt) | Dependências Python: `pandas`, `numpy`, `scipy`, `matplotlib`, `psutil`, `pytest`. |
| [docker/docker-compose.yml](docker/docker-compose.yml) | Orquestração isolada de `postgres:17.12-bookworm` (`5432`) e `postgres:18.7-bookworm` (`5433`), com `4.0 CPUs` e `2 GiB` de RAM. |
| [docker/postgresql-baseline.conf](docker/postgresql-baseline.conf) | Parâmetros *baseline* compartilhados entre as duas versões. |
| [src/coleta_piloto.py](src/coleta_piloto.py) | Executa a coleta piloto (`#64`, `12` rodadas ABBA) isolada em `data/pilot/`. |
| [src/executar_coleta.py](src/executar_coleta.py) | Orquestrador da coleta definitiva (`#66`, modos `--backend native` e `--backend docker`, `12` blocos ABBA). |
| [src/validar_dados.py](src/validar_dados.py) | Auditoria de integridade, separação `raw` × `processed` e sinalização IQR não destrutiva. |
| [src/analise_estatistica.py](src/analise_estatistica.py) | Estatística descritiva, Shapiro-Wilk, Levene, Student *t* / Mann-Whitney U, Bonferroni, efeito e gráficos `01`–`06`. |
| [src/impacto_resultados.py](src/impacto_resultados.py) | Projeções parametrizadas de memória, custos RDS, saturação de TPS e gráficos `07`–`10`. |
| [tests/test_coleta_piloto.py](tests/test_coleta_piloto.py) | `4` testes unitários da preparação Docker e agendamento ABBA do piloto. |
| [tests/test_validacao_dados.py](tests/test_validacao_dados.py) | `6` testes de parsing do `pgbench`, ABBA, `pg_settings` e validação integral do dataset real. |
| [tests/test_analise_estatistica.py](tests/test_analise_estatistica.py) | `3` testes de tamanho do efeito, seleção automática de testes e execução sobre dados reais. |
| [tests/test_impacto_resultados.py](tests/test_impacto_resultados.py) | `2` testes de consistência dos indicadores públicos e cálculos de cenários/gráficos. |
| [tests/test_documentacao_consolidada.py](tests/test_documentacao_consolidada.py) | `3` testes de cobertura das seções, links relativos e correspondência numérica da consolidação metodológica (`#70`). |
| [tests/test_consistencia_entrega.py](tests/test_consistencia_entrega.py) | Auditoria automatizada da entrega final (`#71`): presença de todos os artefatos, ausência de links locais quebrados e correspondência numérica com os JSONs versionados. |

### 1.3 Conjuntos de Dados, Logs Brutos e Resultados Versionados

| Diretório / Arquivo | Conteúdo Verificado |
| :--- | :--- |
| `data/pilot/raw/` e `data/pilot/processed/` | Dados brutos (`12` rodadas, `95` amostras, `12` arquivos `.log` em `logs_pgbench/`) e validados (`8` medidas válidas, `75` amostras, `"aprovado": true`) da coleta piloto. |
| [data/raw/benchmark_raw.csv](data/raw/benchmark_raw.csv) | `72` execuções definitivas (`60` medidas + `12` warm-ups), `1.657.378` transações SQL, `0` falhas. |
| [data/raw/resource_timeseries_raw.csv](data/raw/resource_timeseries_raw.csv) | `507` amostras de CPU, memória RSS e contagem de processos (`1,0 s`). |
| [data/raw/metadata_ambiente.json](data/raw/metadata_ambiente.json) | Hardware, SO, agenda ABBA de `12` blocos e dicionário completo + *diff* de `pg_settings` (`380` vs. `400` parâmetros). |
| `data/raw/logs_pgbench/` | `72` arquivos `.log` integrais (`RUN_001` a `RUN_072`) com comando exato, `stdout` e `stderr` do `pgbench`. |
| [data/processed/benchmark_validado.csv](data/processed/benchmark_validado.csv) | `60` execuções válidas (`30` PG17 + `30` PG18) com flags booleanas não destrutivas de outliers. |
| [data/processed/resource_timeseries_validado.csv](data/processed/resource_timeseries_validado.csv) | `459` amostras vinculadas às `60` execuções válidas. |
| [data/processed/relatorio_validacao.json](data/processed/relatorio_validacao.json) | Relatório de auditoria (`"aprovado": true`, `0` erros, `0` avisos, balanceamento `6.5` vs. `6.5`). |
| [results/estatisticas_descritivas.csv](results/estatisticas_descritivas.csv) · [testes_hipotese_efeito.csv](results/testes_hipotese_efeito.csv) · [analise_sensibilidade_outliers.csv](results/analise_sensibilidade_outliers.csv) · [correlacoes_metricas.csv](results/correlacoes_metricas.csv) · [resumo_analise_estatistica.json](results/resumo_analise_estatistica.json) | Tabelas e JSON consolidados da análise estatística (`#68`). |
| [results/estimativas_impacto_cenarios.csv](results/estimativas_impacto_cenarios.csv) · [resumo_impacto_resultados.json](results/resumo_impacto_resultados.json) | Cenários parametrizados de escala/carga e JSON consolidado de impacto (`#69`). |
| `results/graficos/01_*.png` .. `10_*.png` | `10` gráficos em alta resolução (`01`–`06` estatísticos e `07`–`10` de impacto prático). |

---

## 2. Evidências Externas Utilizadas na Pesquisa (Verificadas)

| Tema / Evidência | Fonte Oficial | Data de Acesso |
| :--- | :--- | :---: |
| Documentação oficial do PostgreSQL e do `pgbench` | [postgresql.org/docs](https://www.postgresql.org/docs/) · [pgbench.html](https://www.postgresql.org/docs/current/pgbench.html) | `25/11/2026` |
| Política de versionamento (ciclo de 5 anos, PG17/18/19) | [postgresql.org/support/versioning](https://www.postgresql.org/support/versioning/) | `25/11/2026` |
| Liderança entre desenvolvedores (`57,9%` em 2026; `55,6%` em 2025) | [Stack Overflow Survey 2026](https://survey.stackoverflow.co/2026/technology/) · [2025](https://survey.stackoverflow.co/2025/technology/) | `25/11/2026` e `02/12/2026` |
| Ranking global de SGBDs (`4º`, score `689,69`) | [DB-Engines Ranking](https://db-engines.com/en/ranking) | `25/11/2026` |
| Adoção corporativa em produção (`60%` das orgs; `65%` cloud) | [Datadog — State of Postgres](https://www.datadoghq.com/state-of-postgres/) | `02/12/2026` |
| Pulls reais em containers (`12,73 bi` → `12,90 bi`; `+24,35M`/dia) | [Docker Hub API — library/postgres](https://hub.docker.com/v2/repositories/library/postgres/) | `25/11/2026` e `02/12/2026` |
| Casos de escala em produção (OpenAI e GitLab) | [OpenAI Engineering](https://openai.com/index/scaling-postgresql/) · [GitLab Blog](https://about.gitlab.com/blog/) | `02/12/2026` |
| Preços públicos AWS RDS (`db.t4g` e `db.m6i`, `us-east-1`) | [AWS RDS PostgreSQL Pricing](https://aws.amazon.com/rds/postgresql/pricing/) | `02/12/2026` |
| Limiar de percepção humana de latência (`100 ms`) | [Nielsen Norman Group](https://www.nngroup.com/articles/response-times-3-important-limits/) | `02/12/2026` |

---

## 3. Roteiro de Demonstração Técnica Verificada (Para a Apresentação)

Todos os comandos abaixo devem ser executados a partir da raiz do repositório `LabExperimentacao/` e foram **testados sem alteração destrutiva** sobre os dados versionados.

### Passo 1 — Verificar toda a suíte automatizada de testes (Demo Principal · ~20 s)
```powershell
python -m pytest lab05/tests -v
```
*O que comprova:* integridade dos dados brutos/validados, consistência cruzada com logs e série temporal, corretude das fórmulas estatísticas (`d` de Cohen, `r` rank-biserial, seletor de testes), reprodução das projeções de impacto e correspondência numérica dos documentos finais.

### Passo 2 — Reexecutar a validação dos dados versionados (`validar_dados.py` · ~2 s)
```powershell
python lab05/src/validar_dados.py
```
*O que comprova:* gera ao vivo o JSON de auditoria (`"aprovado": true`, `60` execuções válidas, `459` amostras, balanceamento `6.5` vs. `6.5` e resumo por versão).

### Passo 3 — Inspecionar evidências brutas reais (logs e `pg_settings` · ~15 s)
Abrir lado a lado para mostrar à banca:
1. Um par pareado pela mesma semente (`--random-seed=4201`): [RUN_002_PG17_rep01.log](data/raw/logs_pgbench/RUN_002_PG17_rep01.log) (`2.712,45 TPS`, `2,946 ms`) × [RUN_008_PG18_rep01.log](data/raw/logs_pgbench/RUN_008_PG18_rep01.log) (`2.671,92 TPS`, `2,992 ms`).
2. A seção `"auditoria_pg_settings"` em [data/raw/metadata_ambiente.json](data/raw/metadata_ambiente.json) evidenciando `data_checksums: off → on`, `io_method: worker`, `io_workers: 3` e `shared_memory_size: 279 MB → 286 MB`.

### Passo 4 — (Opcional, se Docker Desktop estiver disponível no local) Subir os containers da Issue `#64`
```powershell
docker compose -f lab05/docker/docker-compose.yml config
# Para subir e testar localmente:
# docker compose -f lab05/docker/docker-compose.yml up -d
# docker ps --filter "name=postgres_1"
# python lab05/src/coleta_piloto.py --backend docker
# docker compose -f lab05/docker/docker-compose.yml down
```
*Nota de contingência:* em máquinas sem Docker Desktop instalado, utilizar os Passos 1 a 3 (100% funcionais apenas com Python + dependências de `requirements.txt`).

### Passo 5 — Reexecutar análise estatística e módulo de impacto em modo somente leitura / reprodução completa
```powershell
python lab05/src/analise_estatistica.py
python lab05/src/impacto_resultados.py
```
*O que comprova:* regenera deterministicamente todos os CSVs, JSONs e os 10 gráficos PNG em `lab05/results/`.
