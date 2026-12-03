# Documentação Metodológica Consolidada, Conclusões e Limitações

**Experimento:** Análise comparativa de desempenho e consumo de recursos entre PostgreSQL 17 e PostgreSQL 18  
**Issue:** `#70` — `[ LAB05S03 ] Consolidar conclusões e documentação metodológica`  
**Responsável:** Integrante A — Planejamento e Método (João Victor Filardi Souza Pinto — `JoaoFilardi`)  
**Sprint:** 3 (`LAB05S03`)  
**Data de consolidação:** 02/12/2026  

**Artefatos consolidados das Sprints 1, 2 e 3:**
- [README.md](README.md) *(enunciado oficial do LAB05)*
- [contextualizacao_lab05_postgresql.md](contextualizacao_lab05_postgresql.md) *(contexto permanente da equipe)*
- [planejamento_metodologico.md](planejamento_metodologico.md) *(Issue `#63` — S01)*
- [planejamento_coleta_ambiente.md](planejamento_coleta_ambiente.md) *(Issue `#64` — S01)*
- [planejamento_analise_estatistica.md](planejamento_analise_estatistica.md) *(Issue `#65` — S01)*
- [execucao_validacao_coleta.md](execucao_validacao_coleta.md) *(Issue `#66` — S02)*
- [metodologia_e_ameacas_validade.md](metodologia_e_ameacas_validade.md) *(Issue `#67` — S02)*
- [analise_estatistica.md](analise_estatistica.md) *(Issue `#68` — S02)*
- [relatorio_impacto_resultados.md](relatorio_impacto_resultados.md) *(Issue `#69` — S03)*

---

## Síntese Executiva

Este documento consolida a metodologia final, os conceitos teóricos aplicados, a coerência ponta a ponta entre planejamento e evidências empíricas, as ameaças à validade, as conclusões gerais e as limitações do experimento **PostgreSQL 17.12 × PostgreSQL 18.7**, respondendo diretamente às duas perguntas centrais do LAB05:

1. **O que o estudo mostrou?** Sob uma carga transacional OLTP controlada (`pgbench` TPC-B-like, `scale = 10`, `8` clientes, `4` threads, `n = 30` repetições válidas por versão em 12 blocos contrabalanceados ABBA, totalizando **1.657.378 transações SQL reais**), o **PostgreSQL 18.7** apresentou em relação ao **PostgreSQL 17.12**:
   - **Memória RAM RSS significativamente maior (`+8,13%` / `+40,35 MiB` médios; pico máximo `+70,56 MiB`; $p = 1{,}10 \times 10^{-8}$; efeito grande $r = 0{,}86$)**, acompanhada de exatamente **`+3` processos ativos** (`17` vs `14` na mediana);
   - **Latência média levemente maior (`+1,74%` / `+0,0493 ms`; $p = 0{,}0115$; efeito médio $d = 0{,}67$)** e **vazão (TPS) levemente menor (`-1,70%` / `-47,87 tx/s`; $p = 0{,}0106$; efeito médio $d = -0{,}68$)**;
   - **Consumo de CPU estatisticamente indistinguível (`+0,98%` / `+4,79 pp`; $p = 0{,}1087$; $H_0$ não rejeitada)**.
2. **O que isso significa para quem usa o PostgreSQL?** Os achados refletem um ***trade-off* arquitetural intencional *out-of-the-box*** revelado pela auditoria de `pg_settings`: o PostgreSQL 18 ativa por padrão a integridade de páginas (**`data_checksums = on`**) e o novo subsistema de I/O Assíncrono (**`io_method = worker`, `io_workers = 3`**). Para usuários finais e aplicações web fora de saturação, `+49,3 µs` por transação são **imperceptíveis** e a perda de vazão sob carga normal é **zero**. O impacto prático real está na **operação e infraestrutura**: containers enxutos dimensionados perto de `650–700 MiB` correm risco de **`OOMKill`** (`103,87%` de ocupação no pico do PG18 contra `93,79%` no PG17), frotas de `250` a `1.000` instâncias acumulam `~9,85` a `39,40 GiB` adicionais de RAM residente, e migrações via `pg_upgrade` exigem atenção prévia à divergência de `data_checksums`.

---

## 1. Revisão do Planejamento Inicial e Evolução das Decisões Metodológicas

### 1.1 Objeto de estudo e comprovação consolidada dos três critérios

O software estudado é o **PostgreSQL** em funcionamento real (versões oficiais mantidas **17.12** e **18.7**), atendendo integralmente à exigência do LAB05 de estudar o **software em operação** — e não a mineração de repositório público do GitHub. As evidências levantadas na Sprint 1 (`#63`, acesso em `25/11/2026`) e ampliadas na Sprint 3 (`#69`, acesso em `02/12/2026`) confirmam os três critérios:

| Critério | Evidências consolidadas e verificáveis | Fontes oficiais / públicas |
| :--- | :--- | :--- |
| **Real** | SGBD objeto-relacional open source com mais de **40 anos de desenvolvimento ativo** (desde 1986, UC Berkeley), compatível com ACID desde 2001, governança comunitária (*PostgreSQL Global Development Group*), documentação pública e ferramenta nativa `pgbench`. | [PostgreSQL — About](https://www.postgresql.org/about/), [Docs](https://www.postgresql.org/docs/), [pgbench](https://www.postgresql.org/docs/current/pgbench.html), [Sponsors](https://www.postgresql.org/about/sponsors/) |
| **Em operação** | Política formal de suporte de **5 anos** por versão principal: **PG 17** (`17.12`, lançado em `26/09/2024`, EOL `08/11/2029`) e **PG 18** (`18.7`, lançado em `25/09/2025`, EOL `14/11/2030`), além do lançamento recente do PG 19 (`19.0`, `19/11/2026`). **60%** das organizações monitoradas pela Datadog operam PostgreSQL em produção (`65%` em nuvem gerenciada; `44,6%` *self-hosted*). | [PostgreSQL — Versioning](https://www.postgresql.org/support/versioning/), [Datadog — State of Postgres](https://www.datadoghq.com/state-of-postgres/) |
| **Alto impacto** | **#1 banco de dados mais utilizado** no *Stack Overflow Developer Survey 2026* (**57,9%**, alta sobre `55,6%` em 2025); **4º lugar global** no *DB-Engines Ranking* (score **689,69**, `+38,32` em 12 meses; **5× DBMS of the Year**); **12.899.426.545 pulls** (`12,90 bilhões`) na imagem oficial `library/postgres` no Docker Hub em `02/12/2026` (crescimento real medido de **`+170,46 milhões` de pulls em 7 dias**, ou ~`24,35 milhões/dia`). | [Stack Overflow Survey 2026](https://survey.stackoverflow.co/2026/technology/), [DB-Engines](https://db-engines.com/en/ranking), [Docker Hub API](https://hub.docker.com/v2/repositories/library/postgres/) |

### 1.2 Caminho metodológico e rastreabilidade das decisões (S01 → S02 → S03)

O caminho metodológico adotado foi **"Rodar o software no ambiente do grupo"** (Seção 2b do [README.md](README.md)), executando localmente as versões oficiais mantidas sob carga controlada com `pgbench`. O quadro abaixo rastreia todas as decisões metodológicas desde o planejamento inicial até a consolidação final:

| Decisão metodológica | Planejado (Sprint 1 — `#63`, `#64`, `#65`) | Executado (Sprint 2 — `#66`, `#68`) | Decisão consolidada (Sprint 3 — `#67`, `#69`, `#70`) |
| :--- | :--- | :--- | :--- |
| **Versões comparadas** | PG17 × PG18 (alinhamento registrado diante do lançamento recente do PG 19.0) | **PostgreSQL 17.12 × PostgreSQL 18.7** (tags/binários explícitos, sem `latest`) | **Mantida.** Comparação madura, reproduzível e altamente relevante para produção atual. |
| **Pergunta e hipóteses** | RQ neutra/bilateral + RQ1–RQ4 + $H_0$/$H_1$ bilaterais ($\alpha = 0{,}05$) definidas *a priori* | Executadas integralmente sem reformulação *post hoc* | **Mantidas.** A neutralidade mostrou-se essencial: PG18 diferiu em direções não favoráveis em 3 métricas e empatou em CPU. |
| **Ambiente de execução** | Containers Docker (`docker-compose.yml` criado na `#64`: `postgres:17.12-bookworm` e `18.7-bookworm`) | **Binários oficiais portáteis EDB** no Windows 11 (`--backend native`, portas `55432`/`55433`, diretórios `PGDATA` isolados) por ausência de Docker Desktop/WSL2 nas estações de coleta | **Consolidada com transparência.** Rigor causal preservado e execução `--backend docker` mantida no código; impacto registrado nas ameaças de validade externa (`E1`/`E2`). |
| **Monitoramento de recursos** | `docker stats` (CPU % e `MEM USAGE` em MiB) em paralelo ao `pgbench` | `psutil` na árvore completa de processos (`postmaster` + filhos) a cada `1,0 s`, com esquema idêntico ao `docker stats` | **Consolidada.** Capturou `459` amostras validadas e permitiu observar diretamente o salto de `+3` processos (`io_workers`) no PG18. |
| **Controle de ordem e amostra** | Alternância/blocos; meta de `20–30` repetições; warm-up descartado; piloto para calibragem | Piloto (`#64`: 4 blocos ABBA, `n=4`/versão) + Coleta definitiva (`#66`: **12 blocos ABBA**, `n=30`/versão, índice médio exato `6,5` vs `6,5`, `5 s` warm-up, `10 s` medida, `scale=10`, `c=8`, `j=4`, `seed=4200+rep`) | **Consolidada.** Alta estabilidade observada ($\text{CV} \le 3{,}24\%$ em todas as métricas). |
| **Equivalência de configuração** | Parâmetros baseline idênticos + auditoria de `pg_settings` | `BASELINE_PG_CONF` idêntico (`shared_buffers=256MB`, etc.) + exportação integral de `380` (PG17) vs `400` (PG18) parâmetros | **Achado central incorporado.** Diferenças nativas *out-of-the-box* (`data_checksums=on`, `io_method=worker`, `io_workers=3`, `shared_memory_size=286MB`) explicam mecanisticamente os resultados. |
| **Tratamento de outliers e testes** | Preservar dados brutos; verificar normalidade antes do teste; avaliar Bonferroni | Flags IQR não destrutivas (`0` linhas apagadas); Shapiro-Wilk + Levene → *t* Student (Latência/TPS) e Mann-Whitney U (CPU/Memória); **Bonferroni ($\alpha_{\text{adj}}=0{,}0125$)** + sensibilidade sem outliers e pareada | **Consolidada.** Fluxo estatístico 100% aderente ao plano pré-registrado na Sprint 1. |

---

## 2. Versão Final Consolidada das Sete Categorias de Pesquisa (Aula 8)

A classificação abaixo consolida a evolução entre a **1ª versão** ([planejamento_metodologico.md](planejamento_metodologico.md), `#63`) e a **revisão pós-execução** ([metodologia_e_ameacas_validade.md](metodologia_e_ameacas_validade.md), `#67`), refletindo fielmente o método efetivamente executado e os resultados obtidos:

| # | Categoria | Classificação Final Consolidada | Justificativa Consolidada (com evolução S01 → S03) |
| :-: | :--- | :--- | :--- |
| **1** | **Natureza** | **Aplicada** | Mantida desde a S01. O estudo investiga uma decisão concreta de Engenharia de Software e operações — atualizar o PostgreSQL 17 para o PostgreSQL 18 — gerando recomendações práticas sobre dimensionamento de memória em containers (`OOMKill`), capacidade transacional e planejamento de `pg_upgrade` (`data_checksums`). |
| **2** | **Objetivos** | **Explicativa** *(com base descritiva)* | Mantida e confirmada pelos resultados. Além de caracterizar descritivamente as distribuições das duas versões (média, mediana, DP, CV, IQR e P95), o estudo testou relações causais entre a mudança de versão (fator manipulado) e as quatro métricas de resposta, rejeitando $H_0$ para Latência, TPS e Memória e vinculando os efeitos às mudanças nativas auditadas em `pg_settings`. |
| **3** | **Abordagem** | **Quantitativa** | Mantida. Todas as variáveis dependentes são numéricas contínuas em escala de razão (`ms`, `tx/s`, `%` e `MiB`), avaliadas via estatística descritiva, testes de pressupostos (Shapiro-Wilk, Levene), testes inferenciais (*t* de Student, Mann-Whitney U, testes pareados), correlações de Spearman, tamanho do efeito (*d* de Cohen, *r* rank-biserial) e modelagem quantitativa de cenários de impacto. |
| **4** | **Procedimentos** | **Experimento controlado** *(benchmark laboratorial)* | Mantida e comprovada pela execução. Houve manipulação deliberada de um fator com dois tratamentos (`PG17.12` × `PG18.7`), controle explícito de hardware, esquema, carga (`--random-seed` determinístico), configuração-base e ordem temporal (12 blocos contrabalanceados ABBA com execução estritamente sequencial e `n = 30` repetições por versão). |
| **5** | **Tempo** | **Transversal** *(cross-sectional / pontual)* | Mantida. A coleta definitiva ocorreu em janela única contínua de **15 min 14 s** (`21:56:33 UTC` a `22:11:47 UTC` de `25/11/2026`), comparando um recorte congelado das versões `17.12` e `18.7`, sem acompanhamento longitudinal de sistemas em produção ao longo de semanas ou meses. |
| **6** | **Controle** | **Alto controle** *(em ambiente laboratorial Windows 11, com ruído residual documentado)* | **Refinada na revisão S02/S03.** O controle sobre parâmetros do SGBD, isolamento de diretórios/portas, carga e sequência temporal foi rigoroso ($\text{CV} \le 3{,}24\%$). Entretanto, a execução nativa em Windows 11 (em vez de containers Linux dedicados) manteve ruído residual inevitável de processos de fundo do SO (como evidenciado no piloto `#64` e nos poucos outliers da cauda inferior na `#66`), tratado sem exclusão e verificado por análise de sensibilidade. |
| **7** | **Nível de evidência** | **Moderado a alto para validade interna; baixo para validade externa** | **Refinada na revisão S02/S03.** A **validade interna** é moderada a alta: delineamento ABBA equilibrado (`6,5` vs `6,5`), 60 execuções válidas, `1,65 milhão` de transações, auditoria de `pg_settings`, pressupostos estatísticos checados, Bonferroni e sensibilidade. A **validade externa** é **baixa** (mais restrita do que o estimado na S01): máquina única Windows 11 sem Docker e sem `io_uring`, base residente em memória (`~150 MB`) e carga sintética TPC-B-like impedem generalização direta para servidores Linux em produção com bases maiores que a RAM. |

---

## 3. Revisão da Aplicação dos Conceitos de Medição e Experimentação

Os conceitos da disciplina teórica (Seção 3 do [README.md](README.md)) não foram apenas citados, mas operacionalizados em cada etapa do projeto:

| Conceito Teórico | Aplicação Concreta no Experimento LAB05 | Artefato de Evidência |
| :--- | :--- | :--- |
| **Modelo GQM (Basili et al., 1994)** | **Goal:** *Analisar* o SGBD PostgreSQL em execução (versões 17.12 e 18.7), *com o propósito de* comparar e caracterizar, *com respeito a* desempenho transacional (latência e vazão) e eficiência computacional (CPU e memória RAM), *do ponto de vista de* engenheiros de software, DBAs e equipes de infraestrutura, *no contexto de* execuções locais controladas com carga reproduzível `pgbench`. **Questions (Q1–Q4)** mapeadas 1:1 às **Metrics (M1–M4)**. | [planejamento_metodologico.md](planejamento_metodologico.md), [analise_estatistica.md](analise_estatistica.md) |
| **Entidades, Atributos e Medidas** | **Entidade Produto** (SGBD PostgreSQL): latência (`ms`) e TPS (`tx/s`) — atributos **externos**, medidas **diretas** via `pgbench`. **Entidade Recurso** (árvore de processos do servidor): CPU (`%`) e memória RSS (`MiB`) — atributos **externos**, medidas **diretas** via `psutil` (e suportadas via `docker stats`). Medidas complementares auditadas: `memoria_pico_mib`, `num_processos_pg` e `tempo_conexao_inicial_ms`. | [planejamento_analise_estatistica.md](planejamento_analise_estatistica.md), [execucao_validacao_coleta.md](execucao_validacao_coleta.md) |
| **Escalas de Medição (Stevens)** | Todas as 4 métricas principais estão em **escala de razão** (possuem zero absoluto real: `0 ms`, `0 tx/s`, `0%`, `0 MiB`), autorizando estatísticas paramétricas (média, DP, CV), diferenças percentuais proporcionais (`+8,13%`, `-1,70%`) e intervalos de confiança, condicionados à checagem de pressupostos. | [planejamento_analise_estatistica.md](planejamento_analise_estatistica.md) (Seção 3) |
| **Armadilhas de Medição (Goodhart, Campbell, McNamara)** | **Goodhart:** evitou-se julgar o SGBD por uma métrica isolada (ex.: só TPS); a visão multidimensional revelou o *trade-off* entre integridade (`data_checksums=on`) / prontidão AIO (`io_workers=3`) e custo de memória/latência. **Campbell:** nenhum ajuste ad hoc foi feito para favorecer uma versão e todos os dados brutos/outliers foram mantidos intactos. **McNamara:** delimitou-se que métricas sintéticas OLTP não esgotam a qualidade global de um SGBD em produção. | [planejamento_metodologico.md](planejamento_metodologico.md) (Seção 6.3), [analise_estatistica.md](analise_estatistica.md) (Seção 6.3) |
| **Planejamento Experimental (Wohlin et al., 2012)** | Unidade experimental definida (1 execução de `10 s` de `pgbench`); 1 fator com 2 níveis (`PG17.12` × `PG18.7`); 4 variáveis dependentes; variáveis de controle fixadas; bloqueio contrabalanceado ABBA (`12` blocos); *warm-up* padronizado (`5 s`/bloco); *cooldown* (`2 s`/`3 s`); semente determinística (`4200 + rep`); execução estritamente sequencial. | [execucao_validacao_coleta.md](execucao_validacao_coleta.md), [src/executar_coleta.py](src/executar_coleta.py) |
| **Estatística Descritiva, Inferencial e Tamanho do Efeito** | Descritiva completa (média, mediana, DP, CV, mín, máx, IQR, P95); checagem formal de normalidade (**Shapiro-Wilk**) e homocedasticidade (**Levene**) guiando a escolha entre **Teste *t* de Student** (Latência/TPS) e **Mann-Whitney U** (CPU/Memória); controle de Erro Tipo I por **Bonferroni** ($\alpha_{\text{adj}} = 0{,}0125$) justificado por correlação de Spearman ($\rho = -0{,}9997$); cálculo de ***d* de Cohen**, ***r* rank-biserial**, IC 95% e análise de sensibilidade (sem outliers e testes pareados por semente). | [analise_estatistica.md](analise_estatistica.md), [src/analise_estatistica.py](src/analise_estatistica.py) |
| **Significância Estatística vs. Relevância Prática** | Distinção explícita entre rejeitar $H_0$ ($p < 0{,}0125$) e importar no mundo real: `+0,0493 ms` é estatisticamente significativo (`d = 0,67`), porém imperceptível ao usuário humano (`0,049%` do limiar de `100 ms` de Jakob Nielsen); já `+40,35 MiB` (`+70,56 MiB` no pico) tem impacto operacional direto em containers enxutos e frotas multi-instância. | [relatorio_impacto_resultados.md](relatorio_impacto_resultados.md) (Seção 2) |
| **Ameaças à Validade e Ética** | Mapeamento sistemático dos 4 domínios de Wohlin et al. (Conclusão, Interna, Construto, Externa) revisado após a execução, além de conformidade ética total (100% local em `127.0.0.1`, dados sintéticos `pgbench`, credenciais fictícias, zero carga em serviços de terceiros e integridade na preservação de outliers). | [metodologia_e_ameacas_validade.md](metodologia_e_ameacas_validade.md), [planejamento_coleta_ambiente.md](planejamento_coleta_ambiente.md) (Seção 8) |

---

## 4. Verificação de Coerência: Pergunta de Pesquisa, Hipóteses e Resultados

A matriz a seguir comprova o alinhamento integral entre a formulação *a priori* (`#63`/`#65`), os dados validados (`#66`), a inferência estatística (`#68`) e a avaliação de impacto (`#69`):

**Pergunta Principal (RQ):** *A versão 18 do PostgreSQL apresenta diferenças de desempenho e eficiência no uso de recursos computacionais em comparação com a versão 17, sob uma carga de trabalho controlada?*

| RQ | Hipótese Nula ($H_0$) | PG17.12 (Média / Mediana) | PG18.7 (Média / Mediana) | Diferença PG18 − PG17 (IC 95%) | Teste e Pressupostos | $p$ bruto / $p$ Bonf. | Decisão ($\alpha_{\text{adj}} = 0{,}0125$) | Tamanho do Efeito | Sensibilidade (sem outliers / pareado) | Relevância Prática (`#69`) | Causa Técnica Provável (`pg_settings`) |
| :-: | :--- | :---: | :---: | :---: | :--- | :---: | :---: | :---: | :--- | :--- | :--- |
| **RQ1** | $H_{0,\text{lat}}$: Latência igual | `2,8355` / `2,8245 ms` | `2,8848` / `2,8715 ms` | **`+0,0493 ms`** (`+1,74%`) `[+0,0115; +0,0871]` | *t* Student *(normal e homoced.)* | `0,0115` / `0,0461` | **Rejeita $H_0$** | `d = +0,6737` **(médio)** | Sem 2 outliers: `p=0,0392` (`>0,0125`); pareado: `p=0,00091` | **Desprezível** p/ humanos (`0,049%` de `100 ms`); baixa p/ APIs | Sobrecarga de CRC de **`data_checksums = on`** e coordenação de AIO em carga residente em RAM |
| **RQ2** | $H_{0,\text{tps}}$: TPS igual | `2.820,48` / `2.830,30 tx/s` | `2.772,61` / `2.783,93 tx/s` | **`-47,87 tx/s`** (`-1,70%`) `[-84,13; -11,61]` | *t* Student *(normal e homoced.)* | `0,0106` / `0,0422` | **Rejeita $H_0$** | `d = -0,6823` **(médio)** | Sem 1 outlier: `p=0,0195` (`>0,0125`); pareado: `p=0,00075` | **Condicional:** `0` perda até ~`95%` de carga; `-172,3 mil tx/h` só em saturação 100% | Espelho direto da latência ($\rho = -0{,}9997$ sob 8 clientes fixos) + **`data_checksums = on`** |
| **RQ3** | $H_{0,\text{cpu}}$: CPU igual | `489,18%` / `488,27%` | `493,97%` / `496,78%` | **`+4,79 pp`** (`+0,98%`) `[-3,33; +12,91]` | Mann-Whitney U *(não normal)* | `0,1087` / `0,4348` | **Não rejeita $H_0$** | `r = +0,2422` **(pequeno)** | Sem 3 outliers: `p=0,1314`; Wilcoxon pareado: `p=0,1909` | **Nula / Não comprovada** (nenhum ajuste de vCPU justificado) | Diferença compatível com variabilidade amostral; curvas temporais sobrepostas (`06_serie_temporal_recursos.png`) |
| **RQ4** | $H_{0,\text{mem}}$: Memória igual | `496,58` / `500,33 MiB` | `536,93` / `541,64 MiB` | **`+40,35 MiB`** (`+8,13%`) `[+32,15; +48,55]` | Mann-Whitney U *(não normal)* | `1,10e-8` / `4,41e-8` | **Rejeita $H_0$** | `r = +0,8600` **(grande)** | Sem 5 outliers: *t* `p=1,50e-27`, `d=5,72`; Wilcoxon: `p=9,31e-9` | **ALTA** em containers enxutos (`OOMKill` a `700 MiB`) e frotas (`+39,4 GiB` / `1.000` instâncias) | **`+3` processos `io_workers`** (`17` vs `14` processos ativos) + **`shared_memory_size` maior (`286` vs `279 MB`)** |

**Avaliação de coerência:** há aderência total entre a pergunta neutra, a formulação bilateral *a priori*, a escolha dos testes orientada por pressupostos e a interpretação prática. A única nuance estatística — a sensibilidade de Latência e TPS ao limiar conservador de Bonferroni quando os 1–2 outliers de PG18 são removidos no teste independente (embora permaneçam fortemente significativos no teste pareado por `random_seed`, $p < 0{,}001$) — reforça a prudência de **não superestimar** a diferença de ~`1,7%` em desempenho transacional, destacando a elevação de memória (`+8,13%`, `r = 0,86`) como o achado empírico mais sólido do experimento.

---

## 5. Consolidação das Ameaças à Validade e Mitigações

A tabela consolidada abaixo integra o planejamento inicial (`#63`), os eventos reais da coleta (`#64`/`#66`), a revisão metodológica (`#67`) e os limites das estimativas de impacto (`#69`), segundo os quatro domínios clássicos de **Wohlin et al. (2012)**:

### 5.1 Validade de Conclusão

| ID | Ameaça | Status Final | Mitigação Efetivamente Aplicada | Ação Residual / Recomendação |
| :-: | :--- | :---: | :--- | :--- |
| **C1** | Poder estatístico / tamanho amostral | ✅ Mitigada *(com ressalva em CPU)* | `n = 30` repetições por versão (`60` medidas), $\text{CV} \le 3{,}24\%$ em todas as métricas; poder amplo para detectar efeitos médios e grandes (`RQ1`, `RQ2`, `RQ4`). | Para CPU (`RQ3`, efeito pequeno $r = 0{,}24$), manter conclusão conservadora de *ausência de evidência* (não afirmar equivalência exata). |
| **C2** | Violação de pressupostos paramétricos | ✅ Mitigada | Shapiro-Wilk e Levene executados antes da escolha de cada teste: *t* de Student aplicado apenas onde normalidade/homocedasticidade passaram (Latência, TPS) e Mann-Whitney U onde falharam (CPU, Memória). | — |
| **C3** | Inflação de Erro Tipo I por múltiplas comparações | ✅ Mitigada | Correção de Bonferroni ($\alpha_{\text{adj}} = 0{,}0125$) aplicada e reportada junto ao $p$ bruto, motivada pela forte correlação entre métricas ($\rho = -0{,}9997$ entre Latência e TPS). | — |
| **C4** | Variabilidade entre rodadas | ✅ Mitigada | Delineamento ABBA equilibrado, warm-up padronizado, cooldown entre rodadas/blocos e relato conjunto de média/DP e mediana/IQR. | — |
| **C5** | Eventos internos de manutenção (`autovacuum` / `checkpoint`) | ⚠️ Parcialmente presente | `VACUUM ANALYZE` e `CHECKPOINT` executados antes das medições e `checkpoint_timeout = 15min`; porém o `autovacuum` permaneceu ativo no padrão das versões, podendo contribuir para outliers pontuais. | Preservar todos os dados brutos e validar robustez via análise de sensibilidade (realizada na `#68`). |

### 5.2 Validade Interna

| ID | Ameaça | Status Final | Mitigação Efetivamente Aplicada | Ação Residual / Recomendação |
| :-: | :--- | :---: | :--- | :--- |
| **I1** | Interferência de processos de fundo no Windows 11 | ⚠️ Parcialmente presente | Aplicações não essenciais fechadas; porém serviços nativos do Windows (Defender, Update, indexação/sincronização) podem causar oscilações pontuais (visíveis no Bloco 4 do piloto `#64` e nos outliers `RUN_014`, `RUN_051`, `RUN_052`). | Outliers sinalizados sem exclusão e submetidos à análise de sensibilidade, que confirmou estabilidade das conclusões principais. |
| **I2** | Efeito de ordem e deriva térmica da CPU | ✅ Mitigada | 12 blocos contrabalanceados ABBA resultaram em índice médio de bloco idêntico (**`6,5` para PG17 e `6,5` para PG18**). | — |
| **I3** | Efeitos de cache frio e aquecimento | ✅ Mitigada | Warm-up fixo de `5 s` aplicado no início de cada um dos 12 blocos, registrado em `raw` (`is_warmup=True`) e excluído de `processed`. | — |
| **I4** | Diferenças de configuração padrão entre PG17 e PG18 | ⚠️ Parte legítima do tratamento | `BASELINE_PG_CONF` aplicado identicamente; auditoria completa de `pg_settings` documentou `data_checksums = on`, `io_method = worker`, `io_workers = 3` e `shared_memory_size = 286 MB` como padrões nativos do PG18. | Explicitado nas conclusões que o estudo compara o comportamento ***out-of-the-box*** das versões (efeito composto), sem mascarar a mudança de `data_checksums`. |
| **I5** | Competição simultânea entre instâncias | ✅ Mitigada | Execução estritamente sequencial com parada limpa (`pg_ctl stop -m fast`) antes de iniciar a versão seguinte. | — |

### 5.3 Validade de Construto

| ID | Ameaça | Status Final | Mitigação Efetivamente Aplicada | Ação Residual / Recomendação |
| :-: | :--- | :---: | :--- | :--- |
| **Co1** | Mono-operacionalização / Lei de Goodhart | ✅ Mitigada | Uso simultâneo de 4 métricas complementares (Latência, TPS, CPU, Memória) + métricas auxiliares (`memoria_pico_mib`, `num_processos_pg`) + auditoria `pg_settings`. | Interpretação final centrada no *trade-off* entre custo computacional e integridade/AIO, nunca em um único indicador. |
| **Co2** | Representatividade restrita da carga sintética (`pgbench`) | ⚠️ Limitação estrutural | Escopo delimitado explicitamente a transações OLTP curtas (TPC-B-like) com base residente em memória (`scale = 10` ≈ `150 MB`). | Evita-se qualquer afirmação sobre consultas OLAP, grandes `JOIN`s, `JSONB`, `pgvector` ou leituras físicas intensivas em disco. |
| **Co3** | Diferença de instrumentação (`psutil` RSS vs `docker stats` cgroups) | ⚠️ Parcialmente presente | `psutil` aplicado identicamente nas duas versões sobre toda a árvore de processos (`postmaster` + backends + `io_workers`), garantindo comparabilidade interna. | Documentado que `MEM USAGE` de cgroups em containers Linux inclui *page cache* do cgroup e pode apresentar valores absolutos distintos do RSS no Windows. |
| **Co4** | Inclusão ou exclusão do handshake no TPS | ✅ Mitigada | Critério padronizado (`without initial connection time`), com `tempo_conexao_inicial_ms` registrado em coluna própria. | — |

### 5.4 Validade Externa

| ID | Ameaça | Status Final | Mitigação Efetivamente Aplicada | Ação Residual / Recomendação |
| :-: | :--- | :---: | :--- | :--- |
| **E1** | Hardware único e Windows 11 (ausência de `io_uring`) | ⚠️ Limitação estrutural | Especificações completas registradas (`Intel 6C/8T`, `7,71 GiB RAM`, `Windows 11`). Destacado que `io_method = io_uring` só existe em Linux. | Restringe-se a conclusão ao ambiente testado; recomenda-se replicação em servidores Linux `bare-metal`/nuvem. |
| **E2** | Coleta definitiva fora de containers Docker | ⚠️ Limitação estrutural | Adaptação justificada pela ausência de Docker Desktop/WSL2; infraestrutura Docker (`docker-compose.yml`) e modo `--backend docker` mantidos prontos para replicação futura. | Reconhece-se que o *overhead* de virtualização/cgroups em Docker pode alterar valores absolutos. |
| **E3** | Base menor que a RAM (AIO subutilizado) | ⚠️ Limitação estrutural | Identificada explicitamente na Sprint 3 (`#69`): com `150 MB < 256 MB shared_buffers`, o AIO de leitura do PG18 exibe custo fixo sem oportunidade de acelerar leituras de disco frio. | Deixado claro que bancos maiores que a RAM podem apresentar comportamento oposto (favorável ao PG18). |
| **E4** | Não linearidade de custos em nuvem | ✅ Mitigada nas premissas | Projeções da `#69` apresentadas como **custo de oportunidade proporcional** (`US$/GiB/mês`), alertando sobre os degraus discretos de instâncias RDS/Cloud SQL. | — |

---

## 6. Conclusões Gerais do Estudo

Com base em **60 execuções válidas** (`1.657.378` transações processadas), análise estatística rigorosa e tradução prática para ambientes reais, o estudo conclui:

1. **Resposta à Pergunta Principal (RQ):** **Sim**, a versão **18.7 do PostgreSQL** apresenta diferenças estatisticamente significativas em comparação à versão **17.12** sob a carga OLTP controlada em memória no Windows 11 — porém **não em todas as métricas e com relevância prática muito desigual** entre desempenho transacional e consumo de memória.
2. **O achado mais forte e de maior impacto prático é o aumento do consumo de memória RAM no PG18 (`+8,13%` / `+40,35 MiB` médios; `+70,56 MiB` no pico máximo; $r = 0{,}86$, efeito grande):**
   - Esse aumento é explicado diretamente pela arquitetura padrão do PG18: **+3 processos de sistema operacional (`io_workers = 3`, elevando a mediana de `14` para `17` processos ativos)** e maior memória compartilhada base (`286 MB` vs `279 MB`).
   - Em uma única instância com folga de RAM, `+40 MiB` são irrelevantes (`< 0,5%` de um servidor de `8 GiB`). Contudo, em **containers enxutos ajustados perto de `650–700 MiB`**, o pico observado do PG18 (`727,06 MiB`) ultrapassaria o limite de `700 MiB` (`103,87%`), expondo o serviço a **`OOMKill`**. Em **frotas multi-instância** (`250` a `1.000` bancos), o acréscimo acumula `9,85` a `39,40 GiB` de RAM e `750` a `3.000` processos adicionais.
3. **A diferença em latência (`+1,74%` / `+0,0493 ms`) e vazão (`-1,70%` / `-47,87 tx/s`) é estatisticamente significativa, mas praticamente neutra na grande maioria das aplicações:**
   - Um acréscimo de `49,3 µs` representa apenas `0,049%` do limiar humano de instantaneidade (`100 ms` — Jakob Nielsen), sendo imperceptível para usuários finais.
   - Em aplicações operando com folga operacional recomendada (`10%`, `30%` ou `70%` do teto do banco), a perda prática de vazão entregue é **zero**. O recuo de `-1,70%` (`-172,3 mil tx/h`) só se manifesta em saturação contínua a `100%` e é compatível com o custo conhecido da ativação padrão de **`data_checksums = on`** no PostgreSQL 18.
4. **Não há evidência de diferença no consumo de CPU (`+0,98%`, $p = 0{,}1087$, $H_0$ não rejeitada):**
   - As séries temporais de CPU de ambas as versões se sobrepõem ao longo de toda a janela medida (`1` a `10 s`), não justificando qualquer redimensionamento de vCPU com base neste experimento.
5. **Leitura de engenharia (*trade-off* de atualização):**
   - Atualizar de fábrica do PostgreSQL 17 para o 18 não deve ser interpretado como "regressão" por olhar isoladamente para `-1,70%` em TPS ou `+8,13%` em RAM (armadilha da Lei de Goodhart). O PostgreSQL 18 entrega **proteção nativa contra corrupção silenciosa de dados (`data_checksums = on`)** e **infraestrutura pronta para I/O Assíncrono (`io_method = worker`)** ao custo de ~`40 MiB` adicionais de RAM e ~`0,05 ms` por transação nesse perfil em memória.
6. **Recomendações práticas objetivas para equipes que planejam migrar de PG17 → PG18:**
   - **Dimensionamento de containers:** adicionar **`+64 MiB` a `+128 MiB` de margem** nos limites de memória (`memory.limits`) de containers enxutos antes do rollout do PG18 e revisar limites de processos (`pids.max`) em clusters densos.
   - **Planejamento de `pg_upgrade`:** verificar antecipadamente o status de `data_checksums` nos clusters PG17 existentes (`off` por padrão) antes de executar `pg_upgrade` para PG18 (`on` por padrão).
   - **Benchmark representativo próprio:** empresas com bases muito maiores que a RAM operando em Linux devem avaliar o PG18 com `io_method = io_uring` sob seu próprio perfil de leitura em disco antes de tomar decisões baseadas em cargas residentes em memória.

---

## 7. Principais Limitações da Pesquisa e Fronteira de Generalização

### 7.1 Limitações estruturais identificadas

1. **Base de dados integralmente residente em memória (`scale = 10` ≈ `150 MB` < `shared_buffers = 256 MB`):** o principal avanço de desempenho do PostgreSQL 18 (leitura assíncrona via AIO) atua sobre gargalos de I/O físico em disco. Como os dados couberam em RAM após o *warm-up*, o experimento mediu o custo estrutural fixo do AIO sem capturar seus potenciais ganhos em bancos multi-GB/TB limitados por disco.
2. **Sistema operacional Windows 11 sem suporte a `io_uring`:** o modo de maior desempenho do AIO do PostgreSQL 18 (`io_method = io_uring`) existe apenas em kernels Linux modernos. No Windows, o PG18 opera exclusivamente com `io_method = worker`.
3. **Execução definitiva com binários portáteis nativos (em vez de containers Docker):** embora tenha eliminado o *overhead* de virtualização do WSL2 e garantido total isolamento local, difere de ambientes containerizados Linux comuns em produção.
4. **Perfil de carga sintético único (`pgbench` TPC-B-like):** captura transações OLTP curtas de leitura/escrita por chave primária com `8` clientes, não representando cargas analíticas (OLAP), consultas com múltiplos `JOIN`s, `JSONB`, busca textual ou extensões vetoriais (`pgvector`).
5. **Efeito composto *out-of-the-box*:** como comparamos as versões com suas configurações padrão de fábrica (mantendo apenas o `BASELINE_PG_CONF` comum), o efeito observado em TPS/latência mistura mudanças internas do motor do PG18 com a ativação padrão de `data_checksums = on`.
6. **Hardware único e desenho transversal:** os resultados provêm de uma única estação (`Intel 6C/8T`, `7,71 GiB RAM`) durante uma janela pontual de `15 min 14 s`, sem avaliação de degradação de longo prazo (*bloat*, longos ciclos de `VACUUM` ou replicação).

### 7.2 O que o estudo permite afirmar vs. O que NÃO permite afirmar

| O estudo PERMITE afirmar | O estudo NÃO permite afirmar |
| :--- | :--- |
| Sob carga OLTP sintética em memória no Windows 11 (*out-of-the-box*), o PG18.7 consumiu **`+40,35 MiB` (`+8,13%`) a mais de RAM** (efeito grande) e **`+3` processos ativos** em relação ao PG17.12. | *"O PostgreSQL 18 é mais lento que o 17 em qualquer ambiente de produção."* |
| A diferença de latência (`+0,0493 ms`) e de TPS (`-1,70%`) é estatisticamente detectável em saturação, porém **imperceptível para usuários humanos** e **nula abaixo de saturação**. | *"O PostgreSQL 18 aumenta o uso de CPU dos servidores."* *(Falso: $p = 0{,}1087$, $H_0$ não rejeitada.)* |
| Equipes que migram de PG17 para PG18 precisam revisar *headroom* de RAM em containers enxutos e compatibilidade de `data_checksums` no `pg_upgrade`. | *"O subsistema de AIO do PostgreSQL 18 não traz ganhos de desempenho."* *(Não testado em cenário limitado por disco ou com `io_uring` no Linux.)* |

### 7.3 Trabalhos futuros sugeridos

1. **Experimento fatorial $2 \times 2$** isolando o efeito de `data_checksums` (`on`/`off`) e da versão (`PG17`/`PG18`) para separar o custo exato do checksum da evolução do motor SQL.
2. **Replicação em Linux com base maior que a RAM** (ex.: `scale >= 1000`, `~15 GB` em servidor com `4–8 GB` de RAM) comparando `PG17`, `PG18 (io_method=worker)` e `PG18 (io_method=io_uring)`.
3. **Reexecução containerizada** utilizando o `lab05/docker/docker-compose.yml` e `executar_coleta.py --backend docker` já prontos no repositório para mensurar o impacto da camada Docker/cgroups.

---

## 8. Reaproveitamento dos Laboratórios Anteriores vs. Novidades do LAB05

Em atendimento à Seção 4 e à Seção 8 (item 5) do [README.md](README.md), o quadro abaixo sintetiza o que foi reaproveitado dos laboratórios anteriores e o que foi construído especificamente para o LAB05:

| Laboratório | O que foi reaproveitado no LAB05 | Como se concretizou no projeto |
| :--- | :--- | :--- |
| **Lab01** | Gestão de sprints/issues em Kanban no GitHub Projects, coleta automatizada em Python e separação disciplinada entre dados brutos, scripts de validação e relatórios. | Fluxo organizado nas Issues `#63`–`#72` em 3 sprints; separação estrita `data/pilot/`, `data/raw/` e `data/processed/` com validação automatizada (`validar_dados.py`). |
| **Lab02** | Estrutura formal de experimento controlado com tratamentos (A × B), modelo GQM (template de Basili), hipóteses *a priori*, delineamento contrabalanceado (para eliminar efeito de ordem) e taxonomia de 4 ameaças à validade (Wohlin et al.). | Adaptação do contrabalanceamento *crossover* do Lab02 para o **delineamento em 12 blocos ABBA** entre PG17 e PG18, preservando igualdade exata do índice temporal (`6,5` vs `6,5`) e protocolo de integridade sem descarte de execuções. |
| **Lab03** | Governança de dados auditáveis, dicionários de dados completos, rastreabilidade de transformações e testes unitários automatizados com `pytest` (padrão de engenharia do repositório). | Criação de dicionário completo em `execucao_validacao_coleta.md`, metadados integrais em `metadata_ambiente.json` e suíte completa de **testes automatizados em `lab05/tests/`** validando coleta, piloto, validação, estatística e impacto. |
| **Lab04** | Rigor estatístico na escolha de testes de hipótese (verificação prévia de normalidade e variâncias antes de decidir entre paramétrico e não paramétrico), controle de Erro Tipo I, tamanho do efeito e comunicação visual clara. | Fluxo formal Shapiro-Wilk + Levene → *t* de Student / Mann-Whitney U, correção de Bonferroni ($\alpha_{\text{adj}} = 0{,}0125$), *d* de Cohen, *r* rank-biserial, Q-Q plots, boxplots e análise de sensibilidade. |
| **Novo no Lab05** | **Experimentação sobre software real em operação (sem mineração de GitHub):** benchmark transacional com `pgbench`, coleta paralela de série temporal de recursos (`psutil`/`docker stats`), auditoria automatizada de `pg_settings`, infraestrutura Docker Compose dual-version (`17.12` × `18.7`) e **tradução quantitativa de impacto para empresas e usuários** com fontes públicas verificadas e custos de nuvem. | Scripts `executar_coleta.py`, `coleta_piloto.py`, `analise_estatistica.py`, `impacto_resultados.py`, 10 gráficos em `results/graficos/` e relatórios consolidados das Sprints 1–3. |

---

## 9. Organização da Documentação para o Documento Final (Guia para Issues `#71` e `#72`)

Para facilitar a montagem do **Documento Final** e da **Apresentação de 10 minutos** (Issue `#72`, seguindo os 8 tópicos sugeridos na Seção 8 do [README.md](README.md)), a tabela abaixo mapeia cada seção final diretamente para sua fonte consolidada e verificada no repositório:

| Seção do Documento Final / Apresentação (`README.md`, Seção 8) | Documento-Fonte Principal | Artefatos Técnicos e Gráficos de Apoio |
| :--- | :--- | :--- |
| **1. Software real, em operação e alto impacto (com números)** | Seção 1.1 deste documento + [planejamento_metodologico.md](planejamento_metodologico.md) (Seção 2) + [relatorio_impacto_resultados.md](relatorio_impacto_resultados.md) (Seção 3) | [10_alcance_global_postgresql_fontes.png](results/graficos/10_alcance_global_postgresql_fontes.png) |
| **2. Pergunta de pesquisa e caminho metodológico escolhido** | Seções 1.2 e 4 deste documento + [planejamento_coleta_ambiente.md](planejamento_coleta_ambiente.md) + [execucao_validacao_coleta.md](execucao_validacao_coleta.md) | [docker-compose.yml](docker/docker-compose.yml), [executar_coleta.py](src/executar_coleta.py), [metadata_ambiente.json](data/raw/metadata_ambiente.json) |
| **3. As 7 categorias da pesquisa (revisadas e justificadas)** | **Seção 2 deste documento** *(versão final consolidada)* | Histórico de revisão em [metodologia_e_ameacas_validade.md](metodologia_e_ameacas_validade.md) (Seção 3) |
| **4. Conceitos da disciplina teórica aplicados** | **Seção 3 deste documento** *(GQM, entidades/atributos, escalas, armadilhas, desenho, estatística)* | [planejamento_analise_estatistica.md](planejamento_analise_estatistica.md) |
| **5. O que foi reaproveitado dos laboratórios anteriores vs. novo** | **Seção 8 deste documento** | Histórico do repositório (`lab01`–`lab04`) + suíte `pytest lab05/tests` |
| **6. Resultados e análise adequada ao tipo de dado e escala** | Seção 4 deste documento + [analise_estatistica.md](analise_estatistica.md) | [benchmark_validado.csv](data/processed/benchmark_validado.csv), [testes_hipotese_efeito.csv](results/testes_hipotese_efeito.csv), gráficos `01` a `06` em `results/graficos/` |
| **7. Ameaças à validade (4 tipos) e mitigações** | **Seção 5 deste documento** *(consolidada com status final)* | [metodologia_e_ameacas_validade.md](metodologia_e_ameacas_validade.md) (Seção 5) |
| **8. Impacto para empresas/usuários, conclusões e o que NÃO se pode afirmar** | **Seções 6 e 7 deste documento** + [relatorio_impacto_resultados.md](relatorio_impacto_resultados.md) | [estimativas_impacto_cenarios.csv](results/estimativas_impacto_cenarios.csv), gráficos `07` a `09` em `results/graficos/` |

---

## 10. Verificação dos Critérios de Aceitação — Issue `#70`

| Critério de Aceitação da Issue `#70` | Status | Onde está consolidado neste documento |
| :--- | :---: | :--- |
| **Sete categorias revisadas e justificadas** | ✅ | Seção 2 (versão final consolidada com rastreabilidade das evoluções S01 → S02 → S03). |
| **Metodologia consolidada** | ✅ | Seção 1 (evidências dos 3 critérios, caminho metodológico e quadro consolidado de todas as decisões). |
| **Conceitos teóricos relacionados ao experimento** | ✅ | Seção 3 (GQM, entidades/atributos, escalas de razão, Goodhart/Campbell/McNamara, desenho ABBA, estatística, relevância prática e ética). |
| **Ameaças à validade documentadas** | ✅ | Seção 5 (todos os 4 domínios de Wohlin et al. com status pós-execução e mitigações aplicadas/residuais). |
| **Conclusões coerentes com os resultados** | ✅ | Seções 4 e 6 (matriz ponta a ponta RQ → hipóteses → testes → impacto + conclusões e recomendações práticas alinhadas aos dados). |
| **Limitações do estudo identificadas** | ✅ | Seção 7 (6 limitações estruturais, quadro explícito do que o estudo afirma vs. não permite afirmar e trabalhos futuros). |
| **Documentação organizada para a versão final** | ✅ | Seção 8 (reaproveitamento dos Labs 01–04) e Seção 9 (mapa completo conectando cada tópico do Documento Final e Apresentação aos artefatos versionados). |

---

*Documento elaborado na Sprint 3 (`LAB05S03`) como entregável da Issue `#70`. Pronto para integração direta no Documento Final e na Apresentação da Issue `#72`.*
