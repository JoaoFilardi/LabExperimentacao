# Relatório de Impacto e Relevância Prática dos Resultados

**Experimento:** Comparação de desempenho e consumo de recursos entre PostgreSQL 17 e PostgreSQL 18  
**Issue:** `#69` — `[ LAB05S03 ] Avaliar impacto e relevância dos resultados para os usuários`  
**Responsável:** Integrante C — Análise e Impacto  
**Sprint:** 3 (`LAB05S03`)  
**Data:** 02/12/2026  
**Documentos e artefatos de base:**  
- [analise_estatistica.md](file:///c:/Users/fofam/OneDrive/Documentos/Faculdade/LabExperimentacao/lab05/analise_estatistica.md) *(Issue `#68`)*  
- [metodologia_e_ameacas_validade.md](file:///c:/Users/fofam/OneDrive/Documentos/Faculdade/LabExperimentacao/lab05/metodologia_e_ameacas_validade.md) *(Issue `#67`)*  
- [execucao_validacao_coleta.md](file:///c:/Users/fofam/OneDrive/Documentos/Faculdade/LabExperimentacao/lab05/execucao_validacao_coleta.md) *(Issue `#66`)*  
- [planejamento_analise_estatistica.md](file:///c:/Users/fofam/OneDrive/Documentos/Faculdade/LabExperimentacao/lab05/planejamento_analise_estatistica.md) *(Issue `#65`)*  
- [impacto_resultados.py](file:///c:/Users/fofam/OneDrive/Documentos/Faculdade/LabExperimentacao/lab05/src/impacto_resultados.py) · [estimativas_impacto_cenarios.csv](file:///c:/Users/fofam/OneDrive/Documentos/Faculdade/LabExperimentacao/lab05/results/estimativas_impacto_cenarios.csv) · [resumo_impacto_resultados.json](file:///c:/Users/fofam/OneDrive/Documentos/Faculdade/LabExperimentacao/lab05/results/resumo_impacto_resultados.json)

---

## 1. Revisão Sintética dos Resultados Estatísticos Obtidos

Na Sprint 2, o experimento executou **60 rodadas válidas** (`30` no **PostgreSQL 17.12** e `30` no **PostgreSQL 18.7**, além de `12` *warm-ups* descartados da amostra analítica), processando **1.657.378 transações SQL reais** (`pgbench` TPC-B-like, `scale = 10`, `8` clientes, `4` threads, `10 s` por rodada, delineamento contrabalanceado ABBA) em estação Windows 11 com binários oficiais portáteis.

A tabela abaixo resume os resultados inferenciais obtidos na Issue `#68` ($\alpha = 0{,}05$; correção de Bonferroni para 4 comparações com $\alpha_{\text{adj}} = 0{,}0125$):

| RQ | Métrica Avaliada | PG17.12 (Média) | PG18.7 (Média) | Diferença Absoluta (IC 95%) | Dif. Relativa | Teste / $p$-valor bruto | Rejeita $H_0$ (Bonferroni)? | Tamanho do Efeito |
| :-: | :--- | ---: | ---: | :---: | :---: | :---: | :---: | :--- |
| **RQ1** | **Latência média (`ms`)** | `2,8355` | `2,8848` | `+0,0493 ms` (`[+0,0115; +0,0871]`) | **`+1,74%`** | *t* Student (`p = 0,0115`) | **Sim** | `d = +0,6737` *(médio)* |
| **RQ2** | **Vazão — TPS (`tx/s`)** | `2.820,48` | `2.772,61` | `-47,87 tx/s` (`[-84,13; -11,61]`) | **`-1,70%`** | *t* Student (`p = 0,0106`) | **Sim** | `d = -0,6823` *(médio)* |
| **RQ3** | **CPU multi-core (`%`)** | `489,18%` | `493,97%` | `+4,79 pp` (`[-3,33; +12,91]`) | **`+0,98%`** | Mann-Whitney (`p = 0,1087`) | **Não** | `r = +0,2422` *(pequeno)* |
| **RQ4** | **Memória RSS média (`MiB`)** | `496,58` | `536,93` | `+40,35 MiB` (`[+32,15; +48,55]`) | **`+8,13%`** | Mann-Whitney (`p = 1,10e-8`) | **Sim** | `r = +0,8600` *(grande)* |

Além das quatro métricas primárias, a inspeção cruzada dos dados validados ([benchmark_validado.csv](file:///c:/Users/fofam/OneDrive/Documentos/Faculdade/LabExperimentacao/lab05/data/processed/benchmark_validado.csv), [resource_timeseries_validado.csv](file:///c:/Users/fofam/OneDrive/Documentos/Faculdade/LabExperimentacao/lab05/data/processed/resource_timeseries_validado.csv) e [metadata_ambiente.json](file:///c:/Users/fofam/OneDrive/Documentos/Faculdade/LabExperimentacao/lab05/data/raw/metadata_ambiente.json)) revelou três indicadores operacionais complementares que explicam fisicamente os números acima:

1. **Pico máximo de memória RAM (`memoria_pico_mib`):** subiu de `637,63 MiB` (média dos picos) e `656,50 MiB` (máximo absoluto) no PG17 para **`678,49 MiB`** (média dos picos) e **`727,06 MiB`** (máximo absoluto) no PG18 — um salto de **`+70,56 MiB`** no pior caso observado.
2. **Contagem de processos ativos (`num_processos_pg`):** passou da mediana de **`14` processos** no PG17 (`média = 14,03`) para **`17` processos** no PG18 (`média = 17,04`) — exatamente **`+3` processos extras**, correspondendo aos novos processos *background workers* do subsistema de I/O Assíncrono (`io_method = worker`, `io_workers = 3`).
3. **Integridade de dados ativada de fábrica (`data_checksums = on`):** o PostgreSQL 18 passou a inicializar clusters com verificação de checksum de página habilitada por padrão (`off` no PG17), adicionando cálculo CRC em leituras/escritas em troca de proteção imediata contra corrupção silenciosa de armazenamento (*bit rot*).

---

## 2. Significância Estatística vs. Relevância Prática

Um princípio central da Engenharia de Software Experimental (Seção 10 de `contextualizacao_lab05_postgresql.md`) é que **rejeitar $H_0$ não significa que a diferença seja relevante no mundo real**. Em um ambiente controlado com baixa variabilidade ($\text{CV} \le 3{,}24\%$), até diferenças sutis tornam-se estatisticamente detectáveis.

A matriz a seguir separa rigorosamente o achado estatístico do seu **impacto prático real** para empresas e usuários:

| Dimensão | Significativo Estatisticamente? | Relevância Prática | Para quem importa na prática? | Por que? |
| :--- | :---: | :---: | :--- | :--- |
| **Memória RAM (`+40,35 MiB` médios / `+70,56 MiB` no pico máx.)** | **Sim** ($p = 1{,}1 \times 10^{-8}$, efeito **grande**) | **ALTA** *(em containers enxutos e frotas)* / **BAIXA** *(em servidor único grande)* | Engenheiros DevOps/SRE, arquitetos Kubernetes, plataformas SaaS *multi-tenant* e provedores DBaaS. | Reduz a margem de segurança (*headroom*) contra `OOMKill` em containers ajustados no limite (< `750 MiB`) e acumula dezenas de GiB e milhares de processos *worker* em frotas de centenas de instâncias. |
| **Mudança padrão `data_checksums = on` *(auditoria `pg_settings`)*** | *(Mudança determinística de configuração padrão)* | **ALTA** *(operação e confiabilidade)* | DBAs e equipes que planejam migração via `pg_upgrade` ou operam dados críticos. | Garante detecção nativa de corrupção silenciosa de disco sem configuração manual, mas **bloqueia `pg_upgrade` direto** a partir de clusters PG17 criados com `data_checksums = off` caso não seja tratada no planejamento de migração. |
| **Vazão — TPS (`-47,87 tx/s` / `-1,70%`)** | **Sim** ($p = 0{,}0106$, efeito **médio**) | **CONDICIONAL** *(nula com folga; moderada apenas em saturação de 100%)* | Apenas sistemas operando continuamente no teto máximo de escrita/leitura OLTP em memória. | Abaixo de ~`95%` de ocupação do banco, a vazão entregue à aplicação depende da demanda dos usuários, não do teto máximo: **zero transações são perdidas**. Na saturação contínua, representa o custo marginal (~`1,7%`) da proteção `data_checksums = on`. |
| **Latência por transação (`+0,0493 ms` = `+49,3 µs`)** | **Sim** ($p = 0{,}0115$, efeito **médio**) | **DESPREZÍVEL** *(para humanos)* / **BAIXA** *(para APIs web)* | Relevante apenas para sistemas *ultra-low latency* (ex.: negociação financeira de alta frequência) ou *loops* N+1 com milhares de queries sequenciais. | `49,3 microssegundos` equivalem a `0,049%` do limiar de instantaneidade perceptiva humana (`100 ms`). Um usuário final de web ou aplicativo móvel jamais perceberá essa diferença. |
| **Consumo de CPU (`+4,79 pp` / `+0,98%`)** | **Não** ($p = 0{,}1087$, efeito **pequeno**) | **NULA / NÃO COMPROVADA** | Nenhum redimensionamento de CPU é justificado pelos dados. | A diferença observada é compatível com flutuação aleatória ($H_0$ não rejeitada). Extrapolar custos ou economias de vCPU violaria o rigor estatístico. |

---

## 3. Alcance Global do PostgreSQL: Números Públicos e Fontes Verificadas

Para dimensionar por que pequenas mudanças de comportamento *out-of-the-box* entre versões do PostgreSQL têm amplo alcance industrial, levantaram-se indicadores públicos em fontes primárias e relatórios de telemetria reconhecidos:

| Indicador Público de Alcance e Uso | Valor Verificado | Fonte Oficial / Pública | Data de Acesso |
| :--- | :--- | :--- | :---: |
| **Adoção entre desenvolvedores (2026)** | **57,9%** dos respondentes utilizam PostgreSQL — **1º lugar geral** pelo segundo ciclo consecutivo, à frente de SQLite (`42,1%`) e MySQL (`35,1%`). | [Stack Overflow Developer Survey 2026 — Technology](https://survey.stackoverflow.co/2026/technology/) | 02/12/2026 |
| **Evolução recente de adoção (2025 → 2026)** | Crescimento de **55,6%** (2025) para **57,9%** (2026), consolidando-se como padrão *de facto* para novas aplicações. | [Stack Overflow Developer Survey 2025](https://survey.stackoverflow.co/2025/technology/) e [2026](https://survey.stackoverflow.co/2026/technology/) | 02/12/2026 |
| **Presença real em produção corporativa** | **60%** das organizações monitoradas possuem ao menos uma instância PostgreSQL em produção (alta ante `54%` no levantamento anterior); **65%** usam instâncias gerenciadas em nuvem e **44,6%** mantêm instâncias *self-hosted*. | [Datadog — State of Postgres](https://www.datadoghq.com/state-of-postgres/) | 02/12/2026 |
| **Popularidade global entre SGBDs** | **4º lugar global** no ranking geral de SGBDs (score **689,69**, alta de `+38,32` pontos em 12 meses) e eleito **DBMS of the Year** 5 vezes (`2017`, `2018`, `2020`, `2023`, `2024`). | [DB-Engines Ranking](https://db-engines.com/en/ranking) | 25/11/2026 |
| **Downloads acumulados e taxa diária real em containers** | **12.899.426.545 pulls** (`12,90 bilhões`) e `15.066` estrelas em `02/12/2026`, contra `12.728.966.579` em `25/11/2026` — crescimento empírico verificado de **`+170.459.966` pulls em 7 dias** (**~`24,35 milhões` de pulls/dia**). | [Docker Hub Official API — library/postgres](https://hub.docker.com/v2/repositories/library/postgres/) | 25/11/2026 e 02/12/2026 |
| **Exemplos públicos de escala extrema em produção** | **OpenAI (ChatGPT):** atende `800 milhões` de usuários e **milhões de QPS** apoiada em PostgreSQL (primário + ~50 réplicas de leitura). **GitLab.com:** opera picos de **60.000 a 80.000 TPS** em PostgreSQL. Outros usuários documentados incluem Apple, Spotify, Instagram, Reddit e NASA. | [OpenAI Engineering — Scaling PostgreSQL](https://openai.com/index/scaling-postgresql/), [GitLab Engineering](https://about.gitlab.com/blog/) e [PostgreSQL Featured Users](https://www.postgresql.org/about/) | 02/12/2026 |
| **Referência pública de custo de RAM gerenciada em nuvem** | Amazon RDS for PostgreSQL (`us-east-1`, On-Demand, `730 h/mês`): família `db.t4g` (ARM burstable) = **~US\$ 11,75 / GiB / mês** (`db.t4g.micro` `1 GiB` = `US$ 11,68/mês`; `db.t4g.medium` `4 GiB` = `US$ 47,45/mês`); família `db.m6i` (Intel produção) = **~US\$ 16,24 / GiB / mês** (`db.m6i.large` `8 GiB` = `US$ 129,94/mês`). | [AWS RDS for PostgreSQL Pricing](https://aws.amazon.com/rds/postgresql/pricing/) | 02/12/2026 |
| **Referência científica de percepção humana de latência** | Limiares de tempo de resposta em IHC/UX: **`100 ms` (`0,1 s`)** para sensação de resposta instantânea; `1.000 ms` (`1,0 s`) para fluxo ininterrupto de pensamento; `10 s` para limite de atenção. | [Nielsen Norman Group — Response Time Limits (Jakob Nielsen)](https://www.nngroup.com/articles/response-times-3-important-limits/) | 02/12/2026 |

---

## 4. Estimativas Parametrizadas de Impacto para Empresas e Usuários

Todas as estimativas desta seção foram calculadas de forma determinística pelo script [impacto_resultados.py](file:///c:/Users/fofam/OneDrive/Documentos/Faculdade/LabExperimentacao/lab05/src/impacto_resultados.py) e exportadas em [estimativas_impacto_cenarios.csv](file:///c:/Users/fofam/OneDrive/Documentos/Faculdade/LabExperimentacao/lab05/results/estimativas_impacto_cenarios.csv). **Toda projeção abaixo é condicional às premissas explicitadas** (ver limites na Seção 7).

### 4.1 Impacto em Estabilidade de Containers e Limites de Memória (`OOMKill`)

Em arquiteturas modernas baseadas em containers (onde o Docker Hub registra ~`24,35 milhões` de pulls diários da imagem `postgres` e `60%` das empresas monitoradas pela Datadog operam PostgreSQL em produção), muitas equipes dimensionam limites rígidos de memória (`mem_limit` no Docker ou `resources.limits.memory` no Kubernetes) com base no histórico da versão anterior:

- **Container enxuto (`Limite = 700 MiB`, comum em microsserviços leves, CI/CD e homologação):**
  - No **PostgreSQL 17.12**, o pico máximo observado foi de `656,50 MiB` (**`93,79%`** do limite), mantendo o container operando sem interrupção.
  - No **PostgreSQL 18.7**, com exatamente o mesmo `shared_buffers = 256MB` e mesma carga de `8` clientes, o pico máximo atingiu **`727,06 MiB`** (**`103,87%`** do limite de `700 MiB`). Em um cluster Kubernetes com `memory.limits: 700Mi`, esse container estaria sujeito a encerramento abrupto pelo kernel (**`OOMKilled` / Exit Code 137**) e queda temporária do serviço!
- **Container ou instância pequena de `1 GiB` (`1.024 MiB`, ex.: `db.t4g.micro`):**
  - A ocupação pelo pico do SGBD sobe de **`64,11%`** (PG17) para **`71,00%`** (PG18), consumindo ~`70 MiB` adicionais da margem livre que o sistema operacional utiliza para *page cache* e processos auxiliares.

> **Recomendação prática imediata:** antes de atualizar containers enxutos do PostgreSQL 17 para o 18 mantendo configurações padrão (`io_method = worker`), equipes de infraestrutura devem adicionar **pelo menos `+64 MiB` a `+128 MiB` de folga** nos limites de memória por container.

### 4.2 Impacto de Escala em Frotas Multi-Instância (Microsserviços, SaaS e DBaaS)

*Premissas do cálculo:* acréscimo médio medido de **`+40,35 MiB`** por instância (IC 95%: `[+32,15; +48,55] MiB`), mediana de **`+3` processos de sistema operacional** por instância (`io_workers = 3`), e custo proporcional de RAM gerenciada na AWS (`us-east-1` On-Demand: `db.t4g` = `US$ 11,75/GiB/mês` e `db.m6i` = `US$ 16,24/GiB/mês`).

| Porte do Ambiente / Perfil de Empresa | Instâncias PG | RAM Média Extra (GiB) | Faixa IC 95% de RAM Extra (GiB) | Processos OS Extras (`io_workers`) | Custo Mensal Equiv. (`db.t4g` – `db.m6i`) | Custo Anual Equiv. (`db.t4g` – `db.m6i`) |
| :--- | :---: | ---: | :---: | ---: | :---: | :---: |
| **Aplicação única / monolito pequeno** | `1` | **`+0,04 GiB`** | `[+0,03; +0,05]` | `+3` | `US$ 0,46 – 0,64` | `US$ 5,56 – 7,68` |
| **Pequena empresa (dev + staging + prod)** | `10` | **`+0,39 GiB`** | `[+0,31; +0,47]` | `+30` | `US$ 4,63 – 6,40` | `US$ 55,56 – 76,79` |
| **Médio porte (arquitetura de microsserviços)** | `50` | **`+1,97 GiB`** | `[+1,57; +2,37]` | `+150` | `US$ 23,15 – 32,00` | `US$ 277,79 – 383,94` |
| **Fintech / SaaS multi-serviço** | `250` | **`+9,85 GiB`** | `[+7,85; +11,85]` | `+750` | `US$ 115,75 – 159,98` | `US$ 1.388,96 – 1.919,72` |
| **Grande plataforma SaaS / provedor DBaaS** | `1.000` | **`+39,40 GiB`** | `[+31,39; +47,41]` | `+3.000` | `US$ 462,99 – 639,91` | **`US$ 5.555,83 – 7.678,86`** |

**Leitura executiva da tabela:**
- Para uma empresa que opera **1 a 10 bancos**, o custo financeiro da RAM adicional é **praticamente nulo** (< `US$ 80/ano`), desde que a instância já possua memória livre suficiente.
- Para plataformas **SaaS *database-per-tenant*** ou clusters Kubernetes consolidados (**250 a 1.000 instâncias**), o *overhead* fixo representa **~`10 GiB` a `39,4 GiB` de RAM residente extra** e **750 a 3.000 processos adicionais** disputando escalonamento e limites `nproc`/`pids.max` nos nós hospedeiros.

### 4.3 Impacto de Vazão (TPS) e Latência por Regime de Utilização

*Premissas do cálculo:* capacidade máxima sustentada medida sob `8` conexões simultâneas de `2.820,48 tx/s` no PG17.12 vs `2.772,61 tx/s` no PG18.7 (`-47,87 tx/s`).

| Regime Operacional da Aplicação | Demanda de Entrada (`tx/s`) | Vazão Entregue PG17 (`tx/h`) | Vazão Entregue PG18 (`tx/h`) | Diferença Prática (`tx/h`) | Impacto Percebido pelo Negócio |
| :--- | ---: | ---: | ---: | :---: | :--- |
| **Baixa utilização (10% do teto)** | `282,05` | `1.015.371` | `1.015.371` | **`0`** | **Nenhum.** Sobram > `2.490 tx/s` de folga em ambas as versões. |
| **Operação comercial moderada (30%)** | `846,14` | `3.046.113` | `3.046.113` | **`0`** | **Nenhum.** Ambas absorvem a carga integralmente. |
| **Pico saudável com margem SRE (70%)** | `1.974,33` | `7.107.597` | `7.107.597` | **`0`** | **Nenhum.** Prática recomendada de capacidade (< `70–80%`) neutraliza a diferença de teto. |
| **Saturação contínua (100% do teto)** | $\ge$ `2.820,48` | `10.153.710` | `9.981.385` | **`-172.326`** *(IC 95%: `-302.856` a `-41.795`)* | **Redução de 1,70% no teto bruto**, equivalente ao custo da integridade ativa (`data_checksums = on`) em carga 100% em memória. |

---

## 5. Comparações Intuitivas para Facilitar a Compreensão

Para traduzir métricas de milissegundos, TPS e mebibytes para gestores, desenvolvedores e usuários não especialistas:

1. **O que significam `+0,0493 ms` (`49,3 microssegundos`) de latência para uma pessoa?**
   - Um piscar de olhos humano leva cerca de **`150 ms`** (`150.000 µs`). O acréscimo médio medido no PostgreSQL 18 corresponde a **`1 / 3.045` de um único piscar de olhos**.
   - Segundo o referencial clássico de Jakob Nielsen (NN/g), o cérebro humano percebe qualquer resposta abaixo de **`100 ms`** como **completamente instantânea**. O acréscimo de `0,0493 ms` consome apenas **`0,049%` desse orçamento**: uma tela precisaria disparar **`2.030` transações SQL em fila estritamente sequencial** em um único clique para acumular `100 ms` de diferença!
2. **O que significam `+40,35 MiB` por instância em termos de infraestrutura real?**
   - Em **1 servidor isolado** de `8 GiB` de RAM, `+40,35 MiB` representam apenas **`0,49%` da memória total** — menos do que uma única aba aberta de navegador moderno.
   - Porém, em uma empresa de médio porte com **50 containers PostgreSQL** (um por microsserviço), os `+40,35 MiB` somam **`+1,97 GiB` de RAM** — o equivalente exato a **1 servidor `db.t4g.small` (`2 GiB`) inteiro** dedicado apenas a sustentar os novos processos `io_workers` e estruturas de memória do PG18.
   - Em um provedor SaaS/DBaaS com **1.000 instâncias**, o acréscimo soma **`+39,40 GiB` de RAM** — mais do que a memória inteira de um servidor corporativo de produção **`db.m6i.2xlarge` (`32 GiB`)**!
3. **O *trade-off* do `data_checksums = on` como um "cinto de segurança de fábrica":**
   - No PostgreSQL 17, o banco saía "de fábrica" sem checksums de página (`data_checksums = off`), privilegiando velocidade máxima mas deixando falhas silenciosas de disco passarem despercebidas até corromperem registros. No PostgreSQL 18, esse "cinto de segurança" vem ativado por padrão (`on`). Pagar **`~1,7%` de teto de TPS** (que a literatura técnica da própria comunidade estima historicamente em `< 2%`) para evitar perda silenciosa de dados financeiros ou cadastrais é, para a imensa maioria das empresas, **um ganho líquido de confiabilidade**.

---

## 6. Visualizações de Impacto Produzidas

Quatro novas visualizações foram geradas programaticamente em `lab05/results/graficos/` (mantendo a paleta acessível Okabe-Ito e os critérios de qualidade gráfica definidos na Sprint 1):

### 6.1 Significância Estatística vs. Relevância Prática e Risco de `OOMKill`
Arquivo: [07_significancia_estatistica_vs_pratica.png](file:///c:/Users/fofam/OneDrive/Documentos/Faculdade/LabExperimentacao/lab05/results/graficos/07_significancia_estatistica_vs_pratica.png)
- **Painel A:** contrasta visualmente as variações percentuais das 4 métricas frente à faixa sutil de `±2%`, destacando como a elevação de memória (`+8,13%`) se separa das variações discretas de TPS (`-1,70%`), latência (`+1,74%`) e CPU não significativa (`+0,98%`).
- **Painel B:** demonstra o efeito prático do pico máximo de RAM em containers de `700 MiB` (`93,8%` no PG17 → **`103,9%` no PG18**, ultrapassando a linha de `OOMKill`) versus containers de `1.024 MiB` (`64,1%` → `71,0%`).

### 6.2 Projeção de Memória e Custo Equivalente por Porte de Frota
Arquivo: [08_impacto_memoria_escala_instancias.png](file:///c:/Users/fofam/OneDrive/Documentos/Faculdade/LabExperimentacao/lab05/results/graficos/08_impacto_memoria_escala_instancias.png)
- **Painel A:** exibe o acúmulo de memória residente adicional (com barras de erro do IC 95%) e de processos `io_workers` de `1` até `1.000` instâncias (`+39,40 GiB` e `+3.000 workers`).
- **Painel B:** traduz essa memória adicional em custo anual equivalente nas famílias AWS RDS `db.t4g` (`US$ 5.556/ano` em 1.000 instâncias) e `db.m6i` (`US$ 7.679/ano`).

### 6.3 Perspectiva Humana da Latência e Vazão por Regime de Carga
Arquivo: [09_impacto_vazao_latencia_cenarios.png](file:///c:/Users/fofam/OneDrive/Documentos/Faculdade/LabExperimentacao/lab05/results/graficos/09_impacto_vazao_latencia_cenarios.png)
- **Painel A (escala logarítmica):** posiciona os `+0,0493 ms` (`49,3 µs`) ao lado de uma transação SQL (`2,86 ms`), uma API REST típica (`50 ms`), o limiar de instantaneidade de Jakob Nielsen (`100 ms`) e um piscar de olhos (`150 ms`).
- **Painel B:** compara as transações entregues por hora a `10%`, `30%`, `70%` (`0 perda`) e `100%` de saturação (`-172,3 mil tx/h`).

### 6.4 Alcance Global do PostgreSQL em Fontes Públicas
Arquivo: [10_alcance_global_postgresql_fontes.png](file:///c:/Users/fofam/OneDrive/Documentos/Faculdade/LabExperimentacao/lab05/results/graficos/10_alcance_global_postgresql_fontes.png)
- **Painel A:** consolida a liderança do PostgreSQL no *Stack Overflow Survey* (`57,9%` em 2026) e a adoção corporativa reportada pela Datadog (`60%` das organizações em produção; `65%` em nuvem gerenciada).
- **Painel B:** documenta o salto real medido na API do Docker Hub entre `25/11/2026` (`12,73 bi`) e `02/12/2026` (`12,90 bi`), comprovando `+170,46 milhões` de pulls em apenas uma semana.

---

## 7. Limitações das Estimativas e Prevenção de Generalizações Indevidas

Em alinhamento estrito com as ameaças à validade externa e de construto mapeadas em [metodologia_e_ameacas_validade.md](file:///c:/Users/fofam/OneDrive/Documentos/Faculdade/LabExperimentacao/lab05/metodologia_e_ameacas_validade.md), delimita-se explicitamente o que os dados sustentam e o que **não** pode ser afirmado:

### 7.1 Limitações metodológicas das estimativas de impacto

1. **Base de dados residente em memória (`scale = 10` ≈ `150 MB` < `shared_buffers = 256MB`):**
   - No nosso experimento, as tabelas cabiam integralmente em memória RAM. Nesse regime, o novo subsistema de **I/O Assíncrono (AIO)** do PostgreSQL 18 (`io_method = worker`) praticamente não é acionado para leituras físicas de disco lento, exibindo apenas seu custo estrutural fixo (`+3` *workers* e memória compartilhada extra) sem demonstrar seu benefício principal. Em bancos de produção maiores que a RAM (dezenas de GB ou múltiplos TB em discos de rede EBS/SSD), **o PostgreSQL 18 pode apresentar ganhos substanciais de leitura sequencial, *bitmap heap scan* e `VACUUM` que não são capturados por este experimento**.
2. **Sistema operacional Windows 11 sem `io_uring`:**
   - A coleta ocorreu com binários oficiais portáteis em Windows 11, onde o modo nativo de kernel Linux **`io_method = io_uring`** não existe (restando `io_method = worker`). Servidores Linux de produção compilados com `liburing` operam sem processos *worker* intermediários de I/O, o que altera tanto o consumo de RAM/processos quanto a latência de I/O.
3. **Não linearidade dos planos de nuvem (degraus de instâncias):**
   - O custo equivalente em `US$/GiB/mês` (Seção 4.2) é uma **métrica de custo de oportunidade proporcional**. Na prática, instâncias AWS RDS/Cloud SQL são contratadas em degraus discretos (`2 GiB`, `4 GiB`, `8 GiB`, `16 GiB`): uma empresa com 1 banco que tenha `2 GiB` ociosos pagará **US\$ 0,00 extras** ao migrar para o PG18; inversamente, uma instância operando a `98%` de RAM que precise subir de `db.t4g.small` (`2 GiB`) para `db.t4g.medium` (`4 GiB`) terá um salto de fatura de `+100%` (`+US$ 24,09/mês`) naquela instância específica.
4. **Perfil sintético OLTP curto (`pgbench` TPC-B-like):**
   - Os resultados refletem transações curtas e uniformes (`UPDATE`/`INSERT`/`SELECT` por chave primária) com `8` conexões concorrentes. Não podem ser extrapolados para consultas analíticas (OLAP), grandes `JOIN`s, buscas vetoriais (`pgvector`) ou documentos `JSONB`.
5. **Efeito combinado *out-of-the-box* (`data_checksums` + código do PG18 + AIO):**
   - Como o experimento avaliou a migração padrão das duas versões com o mesmo `postgresql.conf` base, a diferença de `~1,7%` em TPS/latência combina a evolução interna do PG18 com a ativação padrão de `data_checksums = on`. Caso um cluster PG17 em produção **já utilize** `data_checksums = on` hoje, essa diferença de TPS ao migrar para o PG18 tende a ser ainda menor ou inexistente.

### 7.2 Síntese de fronteira: O que podemos vs. O que NÃO podemos afirmar

| O que o estudo PERMITE afirmar com segurança | O que o estudo NÃO PERMITE afirmar (generalizações inválidas) |
| :--- | :--- |
| Sob carga OLTP sintética residente em memória no Windows 11 (`8` clientes, configuração *out-of-the-box*), o PG18.7 consumiu em média **`+40,35 MiB` (`+8,13%`) de RAM** e manteve **`+3` processos ativos** em relação ao PG17.12. | *"O PostgreSQL 18 é mais lento que o PostgreSQL 17 em qualquer cenário de produção."* **(Falso: bancos maiores que a RAM em Linux/nuvem podem se beneficiar fortemente do novo AIO do PG18.)** |
| O acréscimo médio de latência observado (`+0,0493 ms`) é **imperceptível para usuários humanos** e irrelevante para aplicações web comuns fora de saturação. | *"Migrar para o PostgreSQL 18 aumentará o consumo de CPU dos servidores."* **(Falso: a diferença de `+0,98%` em CPU não teve significância estatística, $p = 0{,}1087$.)** |
| Containers ajustados com limites rígidos próximos a `650–700 MiB` para o PG17 precisam de revisão de *headroom* antes da atualização para o PG18, bem como atenção ao requisito de `data_checksums` no `pg_upgrade`. | *"Qualquer empresa gastará exatamente US\$ 0,46–0,64/mês a mais por banco na nuvem."* **(Incorreto: o custo equivalente mede apenas o valor proporcional da RAM ocupada; faturas reais mudam apenas quando um limite de instância é ultrapassado.)** |

---

## 8. Como Reproduzir os Cálculos e Gráficos de Impacto

```powershell
# A partir da raiz do repositório:
python lab05/src/impacto_resultados.py

# Executar toda a suíte de testes automatizados do LAB05 (15 testes):
python -m pytest lab05/tests -v
```

---

## 9. Verificação dos Critérios de Aceitação — Issue `#69`

| Critério de Aceitação da Issue `#69` | Status | Onde está documentado / comprovado |
| :--- | :---: | :--- |
| **Resultados práticos identificados** | ✅ | Seção 2 (matriz completa separando significância estatística de relevância prática para RQ1–RQ4 + `data_checksums` e `io_workers`). |
| **Fontes públicas documentadas** | ✅ | Seção 3 (Stack Overflow Survey 2025/2026, Datadog *State of Postgres*, DB-Engines, API oficial Docker Hub com coleta em 2 datas, casos OpenAI/GitLab, preços AWS RDS e NN/g Jakob Nielsen — todos com links e datas de acesso). |
| **Estimativa de impacto elaborada, quando possível** | ✅ | Seção 4 e [estimativas_impacto_cenarios.csv](file:///c:/Users/fofam/OneDrive/Documentos/Faculdade/LabExperimentacao/lab05/results/estimativas_impacto_cenarios.csv) (risco de `OOMKill` em containers, escala de `1` a `1.000` instâncias com IC 95% e regimes de carga de `10%` a `100%`). |
| **Visualizações do impacto produzidas** | ✅ | Seção 6 e gráficos `07` a `10` em `lab05/results/graficos/`. |
| **Limitações das estimativas identificadas** | ✅ | Seção 7.1 (5 limitações técnicas detalhadas: banco em memória vs AIO em disco, Windows vs `io_uring`, degraus de nuvem, carga TPC-B e `data_checksums` prévio) + Seção 7.2 (quadro do que não se pode generalizar). |
| **Relação entre resultados técnicos e impacto real demonstrada** | ✅ | Seções 2, 4 e 5 (tradução direta de `ms`, `TPS`, `MiB`, `num_processos_pg` e `pg_settings` em decisões reais de arquitetura, migração `pg_upgrade`, dimensionamento de containers e percepção do usuário). |

---

*Documento elaborado na Sprint 3 (`LAB05S03`) como entregável da Issue `#69`.*
