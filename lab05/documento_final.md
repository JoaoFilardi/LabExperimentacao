# Documento Final — Comparação Empírica de Desempenho e Consumo de Recursos entre PostgreSQL 17 e PostgreSQL 18

**Disciplina:** Laboratório de Experimentação de Software (6º Período — Noite)  
**Curso:** Engenharia de Software — PUC Minas  
**Professor:** Danilo Maia  
**Laboratório:** LAB05 — Experimento em Software Real: Medindo o que Importa em Produção  
**Grupo / Responsáveis por Papel:**
- **Planejamento e Método / Execução e Validação da Coleta:** João Victor Filardi Souza Pinto (`JoaoFilardi`)
- **Infraestrutura e Piloto / Análise Estatística e Consolidação Final:** Kayque Allan (`kayqueallan`)
- **Estratégia Estatística / Revisão Metodológica / Avaliação de Impacto:** Tiago Boaventura (`TiagoBoavAmaral`)

**Data de consolidação:** 02/12/2026  

---

## Resumo Executivo

Este estudo experimental compara o comportamento operacional do **PostgreSQL 17 (`17.12`)** e do **PostgreSQL 18 (`18.7`)** sob uma carga transacional OLTP controlada (`pgbench` TPC-B-like), avaliando quatro variáveis dependentes em escala de razão: **latência média por transação (ms)**, **vazão em transações por segundo (TPS)**, **consumo de CPU (%)** e **consumo de memória RAM residente (MiB)**.

Para mitigar deriva temporal e efeitos de ordem, executou-se um protocolo contrabalanceado em **12 blocos ABBA** (`60` repetições válidas medidas — `30` por versão — além de `12` execuções de *warm-up* registradas e isoladas nos dados brutos), processando **1.657.378 transações SQL reais** com **0 transações falhas** e **459 amostras** de série temporal de recursos em ambiente Windows 11 com binários oficiais portáteis.

**O que o estudo mostrou?**
- **Memória RAM (achado principal):** o PostgreSQL 18.7 consumiu em média **`+40,35 MiB` (`+8,13%`)** mais memória RSS do que o PostgreSQL 17.12 (`536,93` vs. `496,58 MiB`; Mann-Whitney $U = 837{,}0$, $p = 1{,}10 \times 10^{-8}$, tamanho de efeito **grande** $r = 0{,}8600$), alcançando **`727,06 MiB` de pico máximo** contra `656,50 MiB` no PG17 (`+70,56 MiB`).
- **Desempenho transacional (latência e TPS):** sob a carga residente em memória testada, o PG18.7 apresentou latência **`+1,74%` maior** (`2,8848` vs. `2,8355 ms`; $+0{,}0493\text{ ms}$, $t = 2{,}6091$, $p = 0{,}0115$, $p_{\text{bonf}} = 0{,}0461$, Cohen $d = 0{,}6737$ médio) e vazão **`-1,70%` menor** (`2.772,61` vs. `2.820,48 tx/s`; $-47{,}87\text{ tx/s}$, $t = -2{,}6427$, $p = 0{,}0106$, $p_{\text{bonf}} = 0{,}0422$, Cohen $d = -0{,}6823$ médio).
- **Consumo de CPU:** não houve diferença estatisticamente significativa (`493,97%` vs. `489,18%`, $+0{,}98\%$, Mann-Whitney $U = 559{,}0$, $p = 0{,}1087$, $r = 0{,}2422$ pequeno).
- **Causa arquitetural verificada (`pg_settings`):** a auditoria completa dos parâmetros efetivos (`380` no PG17 vs. `400` no PG18) explicou os resultados pelo comportamento *out-of-the-box* da nova versão: o PG18 ativa **`data_checksums = on`** por padrão (proteção contra corrupção silenciosa, ausente por padrão no PG17) e inicializa o subsistema nativo de I/O Assíncrono (**`io_method = worker`**, **`io_workers = 3`**), adicionando exatamente **`+3` processos ativos** (`17` vs. `14` na mediana) e elevando `shared_memory_size` (`286 MB` vs. `279 MB`).

**O que isso significa para quem usa PostgreSQL?**
1. Para usuários finais de sistemas web e APIs típicas, **`+0,0493 ms` (`49,3 µs`)** equivalem a **`0,049%`** do limiar de instantaneidade perceptiva humana (`100 ms`), sendo totalmente imperceptíveis; abaixo de `~95%` de ocupação do banco, a vazão entregue à aplicação permanece inalterada (`0` perda).
2. Para equipes DevOps/SRE, DBAs e arquitetos de nuvem, o **impacto prático relevante está na memória e no planejamento de migração**: containers enxutos dimensionados no limite (`700 MiB`) podem atingir **`103,87%`** de uso no pico e sofrer encerramento abrupto (**`OOMKill`**), frotas de **1.000 instâncias** acumulam **`+39,40 GiB` de RAM** e **`+3.000` processos**, e a mudança padrão para `data_checksums = on` exige verificação prévia em migrações via `pg_upgrade`.

---

## 1. Software Escolhido e Comprovação dos Critérios

O objeto de estudo é o **PostgreSQL**, SGBD objeto-relacional de código aberto mantido pelo *PostgreSQL Global Development Group*, avaliado em funcionamento real nas versões principais **PostgreSQL 17 (`17.12`)** e **PostgreSQL 18 (`18.7`)**. Em estrita observância às regras do LAB05, **não** foi realizada mineração de repositório do GitHub (commits, issues ou pull requests); investigou-se exclusivamente o comportamento do SGBD executando transações SQL.

| Critério | Evidência Objetiva e Números Verificados | Fontes Públicas e Data de Acesso |
| :--- | :--- | :--- |
| **Real** | SGBD objeto-relacional com mais de **40 anos de evolução** (origem em 1986 no projeto POSTGRES, UC Berkeley), conformidade ACID desde 2001, documentação oficial abrangente e utilitário oficial de carga (`pgbench`). Usuários públicos documentados incluem OpenAI (ChatGPT: `800 milhões` de usuários e milhões de QPS), GitLab.com (`60.000` a `80.000` TPS em picos), Apple, Spotify, Instagram, Reddit e NASA. | [PostgreSQL About](https://www.postgresql.org/about/), [Documentação oficial](https://www.postgresql.org/docs/), [pgbench](https://www.postgresql.org/docs/current/pgbench.html), [OpenAI Engineering](https://openai.com/index/scaling-postgresql/), [GitLab Blog](https://about.gitlab.com/blog/) *(25/11/2026 e 02/12/2026)* |
| **Em operação** | Ciclo formal de **5 anos de suporte** por versão principal: **PG17** lançado em `26/09/2024` (atual `17.12` em `12/11/2026`, suporte até `08/11/2029`); **PG18** lançado em `25/09/2025` (atual `18.7` em `12/11/2026`, suporte até `14/11/2030`). Imagem oficial no Docker Hub atualizada em `24/11/2026`. Em pesquisa da Datadog, **60%** das organizações monitoradas operam ao menos uma instância PostgreSQL em produção (`65%` gerenciadas em nuvem e `44,6%` *self-hosted*). | [PostgreSQL Versioning Policy](https://www.postgresql.org/support/versioning/), [Docker Hub postgres](https://hub.docker.com/_/postgres), [Datadog — State of Postgres](https://www.datadoghq.com/state-of-postgres/) *(25/11/2026 e 02/12/2026)* |
| **Alto impacto** | **1º lugar geral** no *Stack Overflow Developer Survey 2026* (**`57,9%`** entre `6.984` respondentes, alta ante `55,6%` em 2025, à frente de SQLite `42,1%` e MySQL `35,1%`). **4º lugar global** no *DB-Engines Ranking* (score **`689,69`**, `+38,32` pts em 12 meses; 5× *DBMS of the Year*). Na API do Docker Hub (`library/postgres`), saltou de `12.728.966.579` pulls (`25/11/2026`) para **`12.899.426.545` pulls** e `15.066` estrelas (`02/12/2026`), um ritmo empírico de **`+170.459.966` pulls em 7 dias (~`24,35 milhões`/dia)**. | [Stack Overflow Survey 2026](https://survey.stackoverflow.co/2026/technology/), [Survey 2025](https://survey.stackoverflow.co/2025/technology/), [DB-Engines Ranking](https://db-engines.com/en/ranking), [Docker Hub API](https://hub.docker.com/v2/repositories/library/postgres/) *(25/11/2026 e 02/12/2026)* |

> **Nota sobre o ciclo de lançamentos:** em `19/11/2026` foi lançado o PostgreSQL `19.0`. A equipe manteve a comparação **17.12 × 18.7** por serem versões consolidadas em produção, com múltiplos ciclos de correções menores e foco específico nas mudanças arquiteturais introduzidas pelo PG18 (I/O Assíncrono e checksums habilitados por padrão).

---

## 2. Pergunta de Pesquisa, Modelo GQM e Escalas de Medição

### 2.1 Pergunta principal (RQ) e subperguntas operacionais

> **RQ:** *A versão 18 do PostgreSQL apresenta diferenças de desempenho e eficiência no uso de recursos computacionais em comparação com a versão 17, sob uma carga de trabalho controlada?*

A formulação é **neutra e bilateral**, sem pressupor superioridade prévia do PG18. Ela se desdobra em quatro subperguntas:
- **RQ1 (Latência):** Há diferença na latência média por transação (`ms`) entre PG17 e PG18?
- **RQ2 (Vazão / TPS):** Há diferença na vazão em transações por segundo (`tx/s`, excluindo estabelecimento de conexão) entre PG17 e PG18?
- **RQ3 (Consumo de CPU):** Há diferença no percentual de uso de CPU multi-core (`%`) entre PG17 e PG18?
- **RQ4 (Consumo de memória):** Há diferença no consumo de memória RAM residente (`MiB`) entre PG17 e PG18?

### 2.2 Modelo GQM (Basili et al., 1994) e Escalas

- **Objetivo GQM:** **Analisar** o SGBD PostgreSQL em execução (versões `17.12` e `18.7`), **com o propósito de** comparar e caracterizar, **com respeito a** desempenho transacional e eficiência no uso de recursos computacionais, **do ponto de vista de** engenheiros de software, DBAs e equipes de infraestrutura, **no contexto de** execuções controladas sob carga reproduzível `pgbench`.

| Pergunta | Métrica (`benchmark_validado.csv`) | Entidade / Atributo | Tipo / Escala | Unidade | Instrumento |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **RQ1** | `latencia_media_ms` | Produto (SGBD) / Externo | Direta / **Razão** | `ms` | `pgbench` (`latency average`) |
| **RQ2** | `tps` | Produto (SGBD) / Externo | Direta / **Razão** | `tx/s` | `pgbench` (`without initial connection time`) |
| **RQ3** | `cpu_media_pct` *(e normalizada)* | Recurso (Processo/Container) / Externo | Direta / **Razão** | `%` | `psutil` (`docker stats` equivalente, 1 s) |
| **RQ4** | `memoria_media_mib` *(e pico)* | Recurso (Processo/Container) / Externo | Direta / **Razão** | `MiB` | `psutil` RSS árvore de processos (`1 s`) |

### 2.3 Armadilhas de Medição Consideradas

- **Lei de Goodhart:** avaliar apenas TPS ou apenas latência poderia rotular uma versão como "melhor" ou "pior" ignorando memória ou integridade de dados. Por isso o estudo integra **quatro métricas** mais a auditoria de `pg_settings`.
- **Lei de Campbell:** todas as configurações de *baseline* permaneceram idênticas entre as versões, e nenhuma observação desfavorável (inclusive os outliers IQR) foi removida.
- **Falácia de McNamara:** reconhece-se que um benchmark OLTP sintético não resume toda a qualidade de um SGBD (que inclui replicação, extensões, consultas analíticas e confiabilidade operacional).

---

## 3. Metodologia, Sete Categorias da Pesquisa e Reaproveitamento

### 3.1 Caminho metodológico e desenho experimental

Adotou-se o caminho **"Rodar o software no ambiente do grupo"** (`README.md`, Seção 2b), manipulando um único fator com dois níveis (**Tratamento A:** `PG17.12` × **Tratamento B:** `PG18.7`) sob carga padrão `pgbench` TPC-B-like (`-s 10`, `1.000.000` linhas em `pgbench_accounts`, `-c 8` clientes, `-j 4` threads, `-T 10 s`, `--random-seed = 4200 + repeticao`), com **execução estritamente sequencial** (apenas uma instância ativa por vez) em **12 blocos contrabalanceados ABBA** (`5` repetições/bloco, `5 s` de *warm-up* antes de cada bloco, `2 s` de *cooldown* entre rodadas e `3 s` entre blocos).

As hipóteses bilaterais ($H_{0,\text{métrica}}$: igualdade entre PG17 e PG18; $H_{1,\text{métrica}}$: diferença) foram definidas *a priori* em [planejamento_metodologico.md](planejamento_metodologico.md) com $\alpha = 0{,}05$ e correção conservadora de **Bonferroni** para 4 comparações ($\alpha_{\text{adj}} = 0{,}0125$).

### 3.2 As Sete Categorias da Pesquisa (Versão Revisada Pós-Execução)

Conforme [metodologia_e_ameacas_validade.md](metodologia_e_ameacas_validade.md), após a execução definitiva consolidou-se a classificação revisada:

| # | Categoria | Classificação Definitiva | Justificativa Baseada no Método Executado |
| :-: | :--- | :--- | :--- |
| **1** | **Natureza** | **Aplicada** | Responde a um problema prático real de engenharia de infraestrutura: avaliar o impacto de migrar de PostgreSQL 17 para 18. |
| **2** | **Objetivos** | **Explicativa** *(com base descritiva)* | Além de descrever distribuições (média, mediana, DP, IQR, P95), testa causalmente o efeito do fator versão sobre as 4 métricas com testes de hipótese. |
| **3** | **Abordagem** | **Quantitativa** | Todas as métricas são medidas contínuas em escala de razão analisadas por estatística descritiva, inferencial e tamanho do efeito. |
| **4** | **Procedimentos** | **Experimento controlado** | Manipulação deliberada da versão do PostgreSQL com controle de hardware, `postgresql.conf`, carga `pgbench`, semente e ordem ABBA. |
| **5** | **Tempo** | **Transversal** *(cross-sectional)* | Coleta realizada em janela única de `15 min 14 s` (`25/11/2026`), comparando estados congelados (`17.12` × `18.7`). |
| **6** | **Controle** | **Alto controle** *(ambiente laboratorial Windows)* | Controle rigoroso dos parâmetros do SGBD, execução sequencial e ABBA; revisada para reconhecer ruído residual de serviços do hospedeiro Windows 11. |
| **7** | **Nível de evidência** | **Moderado a alto (validade interna); baixo (validade externa)** | Alta consistência interna (`CV ≤ 3,24%`, `n = 30`, balanceamento `6,5` vs. `6,5`), porém baixa generalização direta fora de Windows 11, binários nativos e carga OLTP sintética em memória. |

### 3.3 Reaproveitamento dos Laboratórios Anteriores vs. Novos Desenvolvimentos

| Laboratório | O que foi reaproveitado no LAB05 | O que foi construído especificamente no LAB05 |
| :--- | :--- | :--- |
| **Lab01** | Organização em sprints/issues no GitHub Projects, separação `raw` × `processed` e automação em Python. | Pipeline completo `pgbench` + monitoramento temporal de recursos (`psutil` / `docker stats`) + auditoria `pg_settings`. |
| **Lab02** | Estrutura formal de desenho experimental (tratamentos, variáveis de controle, protocolo ABBA, *warm-up*/*cooldown* e 4 domínios de ameaças). | Adaptação para experimento sobre SGBD real em execução (sem participação humana, focado em telemetria de sistema). |
| **Lab03** | Cultura de métricas operacionais de produção e rastreabilidade de entregas por sprint. | Tradução de métricas técnicas (`MiB`, `TPS`, `ms`) em risco operacional (`OOMKill`, frotas, `pg_upgrade`). |
| **Lab04** | Fluxo rigoroso de seleção estatística (Shapiro-Wilk, Levene, paramétrico vs. não paramétrico), controle de Erro Tipo I (Bonferroni) e tamanho do efeito. | Aplicação integral sobre dados reais com análise de sensibilidade (sem outliers IQR e pareada por `random_seed`) e módulo parametrizado de impacto (`impacto_resultados.py`). |

---

## 4. Execução, Adaptação de Ambiente, Auditoria `pg_settings` e Validação

### 4.1 Infraestrutura preparada e adaptação transparente de execução

A infraestrutura containerizada foi preparada e testada em código em [docker/docker-compose.yml](docker/docker-compose.yml) (`postgres:17.12-bookworm` na porta `5432` e `postgres:18.7-bookworm` na porta `5433`, ambos limitados a `4.0 CPUs` e `2 GiB` de RAM) e [docker/postgresql-baseline.conf](docker/postgresql-baseline.conf). Contudo, como as estações de trabalho disponíveis na execução do piloto (`#64`) e da coleta definitiva (`#66`) não possuíam Docker Desktop/WSL2 instalados, utilizou-se o modo equivalente `--backend native` em [src/executar_coleta.py](src/executar_coleta.py) e [src/coleta_piloto.py](src/coleta_piloto.py) com **binários oficiais portáteis do PostgreSQL (`postgresql-17.12-2` e `postgresql-18.7-2` do `postgresql.org`/EDB)**.

- **Coleta piloto (`#64`, `26/11/2026`, `data/pilot/`):** `12` execuções (`8` válidas: `4` PG17 + `4` PG18 + `4` warm-ups), `95` amostras brutas (`75` validadas), índice médio de bloco `2,5` vs. `2,5`, `"aprovado": true`. O piloto revelou contenção pontual de disco no Bloco 4 (`PILOT_011` e `PILOT_012`), fundamentando o aumento da amostra para $n = 30$, o fechamento rigoroso de aplicativos em segundo plano e a preservação de outliers sem exclusão.
- **Coleta definitiva (`#66`, `25/11/2026`, `21:56:33` a `22:11:47 UTC`, `data/raw/` e `data/processed/`):** executada em Windows 11 (`10.0.26200-SP0`, processador Intel `Family 6 Model 154 Stepping 4`, `6` núcleos físicos / `8` lógicos, `7,71 GiB` RAM, Python `3.14.0`, `psutil 7.2.2`), gerando **`72` execuções** (`60` válidas + `12` warm-ups), **`1.657.378` transações processadas** (`836.780` no PG17 e `820.598` no PG18), **`0` falhas** e **`459` amostras** validadas de série temporal (`507` brutas).

### 4.2 Auditoria de parâmetros efetivos (`pg_settings`)

Todos os parâmetros explícitos de *baseline* (`shared_buffers=256MB`, `work_mem=4MB`, `maintenance_work_mem=64MB`, `effective_cache_size=1GB`, `max_connections=100`, `checkpoint_timeout=15min`, `max_wal_size=1GB`, `synchronous_commit=on`) foram confirmados idênticos em [metadata_ambiente.json](data/raw/metadata_ambiente.json). Entre os `380` parâmetros do PG17.12 e `400` do PG18.7 (`1` exclusivo do PG17, `21` novos no PG18 e `5` com valores divergentes), destacam-se as mudanças *out-of-the-box* do PG18:

| Parâmetro | PostgreSQL 17.12 | PostgreSQL 18.7 | Papel Técnico na Explicação dos Resultados |
| :--- | :---: | :---: | :--- |
| **`data_checksums`** | `off` | **`on`** | Verificação CRC de páginas ativada de fábrica no `initdb` do PG18; protege contra corrupção silenciosa com leve sobrecarga de CPU/escrita. |
| **`io_method`** *(novo)* | *(inexistente)* | **`worker`** | Novo subsistema de I/O Assíncrono (AIO) do PostgreSQL 18 ativo por padrão no Windows. |
| **`io_workers`** *(novo)* | *(inexistente)* | **`3`** | Três processos *background workers* adicionais alocados pelo subsistema AIO. |
| **`effective_io_concurrency`** / **`maintenance_io_concurrency`** | `0` / `0` | **`16` / `16`** | Novos valores padrão associados ao AIO do PG18. |
| **`shared_memory_size`** | `279 MB` | **`286 MB`** | `+7 MB` de memória compartilhada para estruturas de AIO e novos recursos sob o mesmo `shared_buffers = 256MB`. |

### 4.3 Resultados da validação automatizada (`validar_dados.py`)

O relatório [relatorio_validacao.json](data/processed/relatorio_validacao.json) aprovou integralmente o dataset tratado (`"aprovado": true`, `0` erros, `0` avisos):
- Balanceamento temporal ABBA exato (`6,5` para PG17 e `6,5` para PG18).
- `0` valores ausentes (`NaN`), `0` duplicidades, `0` falhas transacionais (`100%` `status == OK`).
- Diferença relativa máxima entre `tps` reportado e `transacoes / duracao_real_s` igual a `5,00%` (dentro da tolerância de `20%`, compatível com `tempo_conexao_inicial_ms`).
- Consistência cruzada confirmada com as `459` amostras da série temporal (`diff < 0,15`).
- Sinalização **não destrutiva** de outliers ($1{,}5 \times \text{IQR}$ por versão): Latência (`2` no PG18: `RUN_032`, `RUN_056`), TPS (`1` no PG18: `RUN_056`), CPU (`2` no PG17: `RUN_051`, `RUN_052`; `1` no PG18: `RUN_014`) e Memória (`2` no PG17: `RUN_051`, `RUN_052`; `3` no PG18: `RUN_014`, `RUN_018`, `RUN_065`).

---

## 5. Análise Estatística e Resultados Empíricos

Todos os cálculos foram gerados por [src/analise_estatistica.py](src/analise_estatistica.py) e consolidados em [resumo_analise_estatistica.json](results/resumo_analise_estatistica.json).

### 5.1 Estatística descritiva ($n = 30$ por versão)

| RQ | Métrica | Versão | Média | Mediana | DP | CV (%) | Mín – Máx | IQR | P95 |
| :-: | :--- | :---: | ---: | ---: | ---: | ---: | :---: | ---: | ---: |
| **RQ1** | **Latência média (`ms`)** | `PG17` | `2,8355` | `2,8245` | `0,0701` | `2,47%` | `2,7290 – 3,0020` | `0,0935` | `2,9625` |
| **RQ1** | **Latência média (`ms`)** | `PG18` | `2,8848` | `2,8715` | `0,0760` | `2,64%` | `2,7730 – 3,0960` | `0,0850` | `3,0250` |
| **RQ2** | **TPS (`tx/s`)** | `PG17` | `2.820,48` | `2.830,30` | `68,94` | `2,44%` | `2.661,96 – 2.928,42` | `93,38` | `2.914,50` |
| **RQ2** | **TPS (`tx/s`)** | `PG18` | `2.772,61` | `2.783,93` | `71,34` | `2,57%` | `2.581,64 – 2.882,20` | `82,20` | `2.863,00` |
| **RQ3** | **CPU média (`%`)** | `PG17` | `489,18` | `488,27` | `15,38` | `3,14%` | `441,80 – 512,42` | `13,23` | `508,84` |
| **RQ3** | **CPU média (`%`)** | `PG18` | `493,97` | `496,78` | `16,02` | `3,24%` | `439,49 – 521,81` | `14,45` | `513,06` |
| **RQ4** | **Memória RSS (`MiB`)** | `PG17` | `496,58` | `500,33` | `15,86` | `3,19%` | `443,83 – 512,47` | `9,79` | `511,81` |
| **RQ4** | **Memória RSS (`MiB`)** | `PG18` | `536,93` | `541,64` | `15,88` | `2,96%` | `490,75 – 551,18` | `14,05` | `550,49` |

A baixa dispersão (**CV entre `2,44%` e `3,24%`**) confirma elevada estabilidade experimental.

### 5.2 Pressupostos, testes de hipótese, Bonferroni e tamanho do efeito

| RQ | Shapiro-Wilk ($p$ PG17 / PG18) | Levene ($p$) | Teste Bilateral | Estatística | $p$ bruto | $p$ Bonferroni | Rejeita $H_0$ ($\alpha_{\text{adj}}=0{,}0125$)? | Dif. PG18 − PG17 (IC 95%) | Tamanho do Efeito |
| :-: | :---: | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **RQ1** | `0,1887` / `0,0565` | `0,8907` | Student *t* | `t = 2,6091` | `0,0115` | `0,0461` | **Sim** | `+0,0493 ms` (`+1,74%`) `[+0,0115; +0,0871]` | `d = 0,6737` (**médio**) |
| **RQ2** | `0,2693` / `0,1307` | `0,7327` | Student *t* | `t = -2,6427` | `0,0106` | `0,0422` | **Sim** | `-47,87 tx/s` (`-1,70%`) `[-84,13; -11,61]` | `d = -0,6823` (**médio**) |
| **RQ3** | `0,00012` / `0,00968` | `0,6778` | Mann-Whitney U | `U = 559,0` | `0,1087` | `0,4348` | **Não** | `+4,79 pp` (`+0,98%`) `[-3,33; +12,91]` | `r = 0,2422` (**pequeno**) |
| **RQ4** | `1,50e-6` / `5,57e-6` | `0,7628` | Mann-Whitney U | `U = 837,0` | `1,10e-8` | `4,41e-8` | **Sim** | `+40,35 MiB` (`+8,13%`) `[+32,15; +48,55]` | `r = 0,8600` (**grande**) |

- **Correlação de Spearman:** `latencia_media_ms` × `tps` exibiu $\rho = -0{,}9997$ (relação inversa quase determinística sob concorrência fixa); `cpu_media_pct` × `memoria_media_mib` apresentou $\rho = +0{,}4155$. Essa dependência entre métricas justifica a aplicação da correção conservadora de Bonferroni.
- **Análise de sensibilidade:**
  - *Sem outliers IQR:* **CPU** (`p = 0,1314`) e **Memória** (`+8,26%`, passa na normalidade, Student $p = 1{,}50 \times 10^{-27}$, $d = 5{,}7178$ **grande**) mantêm exatamente as mesmas decisões; **Latência** (`+1,26%`, $p = 0{,}0392$) e **TPS** (`-1,46%`, $p = 0{,}0195$) permanecem significativas a $\alpha = 0{,}05$, embora acima de $\alpha_{\text{adj}} = 0{,}0125$.
  - *Testes pareados por `random_seed` (`4201..4230`):* Latência ($t$ pareado, $p = 0{,}00091$), TPS ($t$ pareado, $p = 0{,}00075$) e Memória (Wilcoxon pareado, $p = 9{,}31 \times 10^{-9}$) mostram elevada robustez; CPU (Wilcoxon pareado, $p = 0{,}1909$) confirma ausência de diferença significativa.

### 5.3 Síntese Visual dos Resultados Estatísticos

![Boxplots e pontos individuais das quatro métricas](results/graficos/01_boxplots_strip_metricas.png)

![Diferença percentual PG18 vs PG17 e série temporal de recursos](results/graficos/05_diferenca_percentual.png)

![Série temporal de CPU e Memória durante as execuções de 10 s](results/graficos/06_serie_temporal_recursos.png)

*(Os demais gráficos diagnósticos — histogramas `02`, Q-Q plots `03` e barras média ± DP `04` — estão disponíveis em `results/graficos/` e descritos em [analise_estatistica.md](analise_estatistica.md).)*

---

## 6. Ameaças à Validade e Mitigações (Wohlin et al., 2012)

Resumo consolidado de [metodologia_e_ameacas_validade.md](metodologia_e_ameacas_validade.md):

| Domínio | Principais Ameaças | Status Pós-Execução | Mitigação / Tratamento |
| :--- | :--- | :---: | :--- |
| **Conclusão** | Poder amostral (`C1`), violação de pressupostos (`C2`), múltiplas comparações (`C3`), variabilidade (`C4`) e autovacuum (`C5`). | `C1–C4` ✅ Mitigadas; `C5` ⚠️ Parcial | `n = 30` por versão, `CV ≤ 3,24%`, Shapiro-Wilk/Levene antes do teste, Bonferroni ($\alpha_{\text{adj}} = 0{,}0125$), warm-ups e preservação integral de outliers com análise de sensibilidade. |
| **Interna** | Ruído de processos do Windows (`I1`), efeito de ordem (`I2`), aquecimento de cache (`I3`), mudanças padrão `pg_settings` (`I4`), competição entre bancos (`I5`). | `I2, I3, I5` ✅ Mitigadas; `I1` ⚠️ Parcial; `I4` ⚠️ Parte do tratamento | Delineamento ABBA (`6,5` vs. `6,5`), warm-up `5 s` descartado, execução sequencial estrita, auditoria completa de `pg_settings` distinguindo evolução padrão do PG18 (`data_checksums`, `io_method`, `io_workers`). |
| **Construto** | Visão unidimensional/Goodhart (`Co1`), carga TPC-B sintética (`Co2`), medição via `psutil` vs. `docker stats` (`Co3`), `tps` sem handshake (`Co4`). | `Co1, Co4` ✅ Mitigadas; `Co2` ⚠️ Limitação; `Co3` ⚠️ Parcial | 4 métricas complementares, registro separado de `tempo_conexao_inicial_ms`, mesmo instrumento `psutil` aplicado identicamente nas duas versões (`14` vs. `17` processos). |
| **Externa** | Hardware único Windows 11 sem `io_uring` (`E1`), substituição do Docker (`E2`), extrapolação para produção (`E3`), carga apenas OLTP em memória (`E4`). | `E3` ✅ Mitigada por delimitação; `E1, E2, E4` ⚠️ Limitações | Conclusões estritamente delimitadas ao hardware, Windows 11, binários nativos e carga `pgbench` `scale=10` em memória; impacto apresentado como projeção condicional. |

---

## 7. Impacto Prático para Empresas e Usuários

A avaliação completa encontra-se em [relatorio_impacto_resultados.md](relatorio_impacto_resultados.md) e nos artefatos [impacto_resultados.py](src/impacto_resultados.py), [estimativas_impacto_cenarios.csv](results/estimativas_impacto_cenarios.csv) e [resumo_impacto_resultados.json](results/resumo_impacto_resultados.json).

### 7.1 Significância estatística vs. relevância prática

![Significância estatística vs relevância prática e risco de OOMKill](results/graficos/07_significancia_estatistica_vs_pratica.png)

1. **Estabilidade de containers (`OOMKill`):** em um container enxuto com limite de **`700 MiB`**, o pico máximo observado subiu de **`656,50 MiB` (`93,79%`)** no PG17 para **`727,06 MiB` (`103,87%`)** no PG18 — ultrapassando o teto de memória e expondo o serviço a encerramento por `OOMKilled` (`Exit Code 137`). Em instâncias de `1 GiB` (`1.024 MiB`), o pico passa de `64,11%` para `71,00%`. **Recomendação prática:** adicionar ao menos **`+64 MiB` a `+128 MiB`** de folga ao atualizar containers restritos mantendo `io_method = worker`.
2. **Escala em frotas multi-instância (microsserviços, SaaS e DBaaS):**

| Porte / Cenário | Instâncias | RAM Média Extra (IC 95%) | Processos OS Extras (`io_workers`) | Custo Equiv. Anual AWS RDS (`db.t4g` – `db.m6i`) |
| :--- | :---: | :---: | :---: | :---: |
| Aplicação única | `1` | `+0,04 GiB` (`[0,03; 0,05]`) | `+3` | `US$ 5,56 – US$ 7,68` |
| Pequena empresa | `10` | `+0,39 GiB` (`[0,31; 0,47]`) | `+30` | `US$ 55,56 – US$ 76,79` |
| Médio porte (microsserviços) | `50` | `+1,97 GiB` (`[1,57; 2,37]`) | `+150` | `US$ 277,79 – US$ 383,94` |
| Fintech / SaaS multi-serviço | `250` | `+9,85 GiB` (`[7,85; 11,85]`) | `+750` | `US$ 1.388,96 – US$ 1.919,72` |
| Grande plataforma / DBaaS | `1.000` | **`+39,40 GiB`** (`[31,39; 47,41]`) | **`+3.000`** | **`US$ 5.555,83 – US$ 7.678,86`** |

![Projeção de memória adicional e custo equivalente por escala de frota](results/graficos/08_impacto_memoria_escala_instancias.png)

3. **Vazão (TPS) e latência por regime de carga:** abaixo de `~95%` da capacidade (regimes de `10%`, `30%` e `70%` de carga), **nenhuma transação por hora é perdida** (`0 tx/h`). Apenas em saturação contínua de `100%` observa-se diferença de `-172.326 tx/h` (`-1,70%`). Já os `+49,3 µs` de latência representam `1 / 3.043` de um piscar de olhos (`150 ms`) e exigem `2.028` transações SQL estritamente sequenciais em um único clique para atingir o limiar de `100 ms` de Jakob Nielsen.
4. **Confiabilidade e migração (`data_checksums = on`):** o PG18 entrega proteção ativa contra corrupção silenciosa de disco ao custo marginal de `~1,7%` de teto de TPS em carga 100% em memória. Porém, clusters PG17 com `data_checksums = off` exigem atenção operacional (habilitar checksums antes ou usar dump/restore/replicação lógica) para evitar bloqueio no `pg_upgrade`.

![Perspectiva humana da latência e vazão por regime operacional](results/graficos/09_impacto_vazao_latencia_cenarios.png)

### 7.2 O que podemos afirmar vs. o que NÃO é possível afirmar

| O que o estudo sustenta empiricamente | O que NÃO é possível afirmar |
| :--- | :--- |
| Sob carga OLTP sintética residente em memória (`scale = 10`, `8` clientes) no Windows 11 *out-of-the-box*, o PG18.7 consumiu **`+40,35 MiB` (`+8,13%`)** mais RAM e manteve **`+3` processos** ativos devido a `io_workers = 3` e maior `shared_memory_size`. | Que o PostgreSQL 18 seja "mais lento" em produção real: bancos maiores que a RAM em servidores Linux (`io_method = io_uring`) podem obter ganhos expressivos de leitura assíncrona não exercitados nesta base de `~150 MB`. |
| A diferença de latência (`+0,0493 ms`) é imperceptível a usuários humanos e o teto de TPS (`-1,70%`) reflete o custo esperado de `data_checksums = on`. | Que o PG18 aumente o consumo de CPU: a variação de `+0,98%` (`p = 0,1087`) não foi estatisticamente significativa. |
| Containers com teto próximo a `700 MiB` têm risco concreto de `OOMKill` sem reajuste de *headroom*. | Que toda empresa pagará exatamente `US$ 0,46–0,64/mês` extras por banco: planos em nuvem variam em degraus discretos de instância. |

---

## 8. Conclusões, Limitações e Trabalhos Futuros

1. **Conclusão principal:** a migração padrão do PostgreSQL 17.12 para o PostgreSQL 18.7 envolve um **trade-off arquitetural explícito**: troca-se **`+40,35 MiB` de RAM por instância** (`+3` processos *workers*) e **`~1,7%` de vazão máxima em carga sintética em memória** por **integridade de páginas ativa de fábrica (`data_checksums = on`)** e **infraestrutura nativa de I/O Assíncrono (`io_method = worker`)**.
2. **Principais limitações:** execução em estação única Windows 11 (sem `io_uring`), substituição do Docker Desktop por binários portáteis nativos na coleta definitiva, base pequena (`scale = 10` < `shared_buffers = 256MB`) e perfil exclusivo OLTP curto (`pgbench`).
3. **Trabalhos futuros:** (a) reexecutar `src/executar_coleta.py --backend docker` sobre [docker/docker-compose.yml](docker/docker-compose.yml) em Linux/WSL2 comparando `io_method = io_uring` vs. `worker`; (b) testar base maior que a RAM (`scale >= 500`, I/O-bound) para isolar o benefício real do AIO do PG18; (c) igualar `data_checksums = on` em ambas as versões para separar o efeito do código do executor do custo de checksum.

---

## 9. Mapa de Artefatos e Documentos do Estudo

- **Planejamento (Sprint 1):** [contextualizacao_lab05_postgresql.md](contextualizacao_lab05_postgresql.md) · [planejamento_metodologico.md](planejamento_metodologico.md) · [planejamento_coleta_ambiente.md](planejamento_coleta_ambiente.md) · [planejamento_analise_estatistica.md](planejamento_analise_estatistica.md)
- **Execução, Metodologia e Análise (Sprint 2):** [execucao_validacao_coleta.md](execucao_validacao_coleta.md) · [metodologia_e_ameacas_validade.md](metodologia_e_ameacas_validade.md) · [analise_estatistica.md](analise_estatistica.md)
- **Impacto, Consolidação, Evidências e Apresentação (Sprint 3):** [relatorio_impacto_resultados.md](relatorio_impacto_resultados.md) · [documentacao_metodologica_consolidada.md](documentacao_metodologica_consolidada.md) · [apresentacao_resultados.md](apresentacao_resultados.md) · [evidencias_e_demonstracao.md](evidencias_e_demonstracao.md)
- **Código, Infraestrutura, Dados e Resultados:** `docker/`, `src/`, `tests/`, `data/pilot/`, `data/raw/`, `data/processed/`, `results/` (ver inventário completo e comandos de reprodução em [evidencias_e_demonstracao.md](evidencias_e_demonstracao.md)).
