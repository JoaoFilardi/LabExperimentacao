# Estrutura e Roteiro da Apresentação Final (10 minutos)

**Tema:** PostgreSQL 17 (`17.12`) × PostgreSQL 18 (`18.7`): Desempenho e Consumo de Recursos em Operação  
**Issue:** `#71` — `[ LAB05S03 ] Preparar documento e apresentação dos resultados`  
**Duração-alvo:** **10 minutos exatos** (`00:00` a `10:00`), conforme Seção 7 de [README.md](README.md)  
**Formato sugerido:** Slides objetivos com gráficos gerados em `results/graficos/` + demonstração técnica breve (`1 min 15 s`)  
**Documento de referência:** [documento_final.md](documento_final.md)

---

## 1. Divisão Sugerida Entre os Integrantes e Preparação da Banca

| Papel / Bloco | Integrante Sugerido | Slides | Tempo |
| :--- | :--- | :---: | :---: |
| **Abertura, Software, Método e 7 Categorias** | João Victor (`JoaoFilardi`) | Slides `1`–`3` | `2 min 30 s` |
| **Execução, Auditoria `pg_settings`, Validação e Demo** | Kayque Allan (`kayqueallan`) | Slides `4`–`6` *(inclui Demo)* | `3 min 15 s` |
| **Estatística, Ameaças, Impacto Prático e Conclusões** | Tiago Boaventura (`TiagoBoavAmaral`) | Slides `7`–`10` | `4 min 15 s` |
| **Total** | **3 integrantes** | **10 slides** | **`10 min 00 s`** |

> **Regra da Seção 8 de `README.md`:** *"O professor pode pedir a qualquer integrante que explique qualquer parte, inclusive as que não apresentou."* Por isso, os três integrantes devem dominar os pontos-chave da Seção 4 (Perguntas Esperadas da Banca).

---

## 2. Roteiro Slide a Slide (00:00 – 10:00)

### Slide 1 — Capa e Pergunta de Pesquisa (`00:00 – 00:40` · `40 s`)
- **Título:** *Medindo o que importa em produção: PostgreSQL 17.12 × PostgreSQL 18.7*
- **Elementos visuais:**
  - Pergunta central (RQ): *"A versão 18 do PostgreSQL apresenta diferenças de desempenho e eficiência de recursos em relação à versão 17, sob carga controlada?"*
  - Destaque visual da postura **neutra e bilateral** (4 métricas: Latência, TPS, CPU, Memória).
- **Fala-chave:** *"Não partimos do pressuposto de que a versão mais nova seria melhor em tudo. Avaliamos desempenho e custo computacional em conjunto para evitar a Lei de Goodhart."*

### Slide 2 — Por que o PostgreSQL? (Real, Em Operação, Alto Impacto) (`00:40 – 01:30` · `50 s`)
- **Gráfico indicado:** [10_alcance_global_postgresql_fontes.png](results/graficos/10_alcance_global_postgresql_fontes.png)
- **Tópicos visuais:**
  - **Real:** +40 anos de desenvolvimento, ACID, `pgbench` nativo; casos públicos (OpenAI `800M` usuários, GitLab `60k–80k` TPS).
  - **Em operação:** ciclo de 5 anos de suporte (`17.12` até `11/2029`; `18.7` até `11/2030`); **60%** das empresas monitoradas pela Datadog operam PostgreSQL em produção.
  - **Alto impacto:** **#1 no Stack Overflow Survey 2026 (`57,9%`)**, **4º no DB-Engines (`689,69`)**, **`12,90 bilhões` de pulls** no Docker Hub (`+170,46 milhões` em 7 dias ≈ `24,35M`/dia).
- **Fala-chave:** *"Qualquer mudança padrão entre versões do PostgreSQL afeta diretamente milhões de instâncias em produção."*

### Slide 3 — Desenho Experimental, GQM, 7 Categorias e Reaproveitamento (`01:30 – 02:30` · `60 s`)
- **Elementos visuais (diagrama em 2 colunas):**
  - **GQM & Desenho:** `Tratamento A (PG17.12)` × `Tratamento B (PG18.7)` · `pgbench` TPC-B (`-s 10`, `-c 8`, `-j 4`, `-T 10s`, `seed = 4200 + rep`) · **12 blocos ABBA** (`30` repetições/versão = `60` válidas + `12` warm-ups) · Execução estritamente sequencial.
  - **7 Categorias (Revisadas):** Aplicada · Explicativa · Quantitativa · Experimento controlado · Transversal (`15m14s`) · Alto controle (Windows 11) · Evidência interna moderada/alta e externa baixa.
  - **Reaproveitamento Labs 01–04:** Kanban/scripts Python (`Lab01`), desenho ABBA e ameaças (`Lab02`), métricas operacionais (`Lab03`), seleção estatística + Bonferroni + efeito (`Lab04`).

### Slide 4 — Execução, Adaptação Transparente e Auditoria `pg_settings` (`02:30 – 03:30` · `60 s`)
- **Elementos visuais (tabela de auditoria):**
  - Infraestrutura Docker pronta (`docker/docker-compose.yml`), executada em `--backend native` com **binários oficiais portáteis EDB** (`17.12` e `18.7`) por indisponibilidade de Docker/WSL2 na estação de coleta.
  - Coleta piloto (`12` rodadas) identificou contenção pontual de disco → motivou `n = 30` e isolamento do host.
  - Coleta definitiva (`25/11/2026`): **`1.657.378` transações SQL**, **`0` falhas**, `CV ≤ 3,24%`, **`459` amostras** de série temporal.
  - **Achado crítico (`pg_settings`):** `data_checksums`: `off` (PG17) → **`on`** (PG18); `io_method`: **`worker`** com **`io_workers = 3`**; `shared_memory_size`: `279 MB` → **`286 MB`**.
- **Fala-chave:** *"Não ajustamos esses defaults artificialmente: eles são o comportamento real de fábrica que uma empresa recebe ao atualizar para o PG18."*

### Slide 5 — Demonstração Técnica ao Vivo (Evidências e Reprodutibilidade) (`03:30 – 04:45` · `75 s`)
- **Objetivo:** comprovar em tela que os dados, validações e testes automatizados são reais e reproduzíveis (ver comandos exatos em [evidencias_e_demonstracao.md](evidencias_e_demonstracao.md)).
- **Roteiro rápido da demo (`3` ações em `75 s`):**
  1. Mostrar um log bruto do `pgbench` (`data/raw/logs_pgbench/RUN_002_PG17_rep01.log` × `RUN_008_PG18_rep01.log`) e o `metadata_ambiente.json` (`auditoria_pg_settings`).
  2. Rodar `python -m pytest lab05/tests -v` no terminal mostrando **100% dos testes aprovados** sobre os dados reais versionados (incluindo checagem de consistência e integridade).
  3. Mostrar `docker/docker-compose.yml` e `data/processed/relatorio_validacao.json` (`"aprovado": true`, balanceamento ABBA `6.5` vs. `6.5`).
- **Plano B (contingência):** manter terminal previamente aberto com a saída da execução e os arquivos pré-abertos em abas no VS Code.

### Slide 6 — Resultados Estatísticos: Descritiva, Distribuições e Série Temporal (`04:45 – 05:45` · `60 s`)
- **Gráficos indicados:** [01_boxplots_strip_metricas.png](results/graficos/01_boxplots_strip_metricas.png) e [06_serie_temporal_recursos.png](results/graficos/06_serie_temporal_recursos.png)
- **Tópicos visuais:**
  - **Latência:** `2,8355 ms` (PG17) vs. `2,8848 ms` (PG18) → **`+1,74%`**.
  - **TPS:** `2.820,48` (PG17) vs. `2.772,61` (PG18) → **`-1,70%`**.
  - **CPU:** `489,18%` (PG17) vs. `493,97%` (PG18) → **`+0,98%`** (curvas sobrepostas).
  - **Memória RSS:** `496,58 MiB` (PG17) vs. `536,93 MiB` (PG18) → **`+8,13%` (`+40,35 MiB`)** e **`+3` processos** (`14` → `17`) durante os `10 s`.

### Slide 7 — Testes de Hipótese, Bonferroni, Tamanho do Efeito e Sensibilidade (`05:45 – 06:50` · `65 s`)
- **Gráfico indicado:** [05_diferenca_percentual.png](results/graficos/05_diferenca_percentual.png)
- **Tabela resumida no slide:**
  - **Latência (RQ1):** Student *t*, $p = 0{,}0115$ ($p_{\text{bonf}} = 0{,}0461$) → **Rejeita $H_0$**, Cohen $d = 0{,}67$ *(médio)*.
  - **TPS (RQ2):** Student *t*, $p = 0{,}0106$ ($p_{\text{bonf}} = 0{,}0422$) → **Rejeita $H_0$**, Cohen $d = -0{,}68$ *(médio)*.
  - **CPU (RQ3):** Mann-Whitney *U*, $p = 0{,}1087$ → **Não rejeita $H_0$**, $r = 0{,}24$ *(pequeno)*.
  - **Memória (RQ4):** Mann-Whitney *U*, $p = 1{,}10 \times 10^{-8}$ → **Rejeita $H_0$**, $r = 0{,}86$ *(grande)*.
- **Destaque metodológico:** Correlação de Spearman `latência × TPS` = **`-0,9997`** justificou Bonferroni ($\alpha_{\text{adj}} = 0{,}0125$); análise sem outliers e testes pareados confirmaram a robustez do achado de memória ($p_{\text{sem outliers}} = 1{,}50 \times 10^{-27}$).

### Slide 8 — Ameaças à Validade e Limites do Estudo (`06:50 – 07:45` · `55 s`)
- **Quadro dos 4 domínios (Wohlin et al.):**
  - **Conclusão:** mitigada por `n=30`, `CV ≤ 3,24%`, Shapiro-Wilk/Levene e Bonferroni; atenção a `autovacuum` em rodadas pontuais.
  - **Interna:** mitigada por ABBA (`6,5` vs. `6,5`), warm-up `5 s` descartado e execução sequencial; diferenças `pg_settings` documentadas como parte do tratamento.
  - **Construto:** 4 métricas evitam Goodhart; `psutil` aplicado identicamente nas duas versões.
  - **Externa (limitação central):** Windows 11 sem `io_uring` (Linux), binários nativos sem Docker, base `scale=10` (~`150 MB`) menor que `shared_buffers = 256MB` e carga OLTP sintética.

### Slide 9 — Impacto Prático: O que Significa para Empresas e Usuários? (`07:45 – 09:05` · `80 s`)
- **Gráficos indicados:** [07_significancia_estatistica_vs_pratica.png](results/graficos/07_significancia_estatistica_vs_pratica.png), [08_impacto_memoria_escala_instancias.png](results/graficos/08_impacto_memoria_escala_instancias.png) e [09_impacto_vazao_latencia_cenarios.png](results/graficos/09_impacto_vazao_latencia_cenarios.png)
- **4 mensagens práticas (com números):**
  1. **Latência (`+49,3 µs`):** **`0,049%`** do limite de `100 ms` de Jakob Nielsen (imperceptível para usuários; precisa de `2.028` queries sequenciais para atingir `100 ms`).
  2. **Vazão (`-1,70%`):** **`0` perda** abaixo de `~95%` de ocupação; `-172,3 mil tx/h` apenas em saturação de `100%`.
  3. **Risco real de `OOMKill`:** em container de **`700 MiB`**, o pico salta de `93,8%` (PG17) para **`103,9%` (`727,06 MiB`)** no PG18 → ajustar limite em `+64` a `+128 MiB`.
  4. **Escala de frota & `pg_upgrade`:** `1.000` instâncias somam **`+39,40 GiB` de RAM** e **`+3.000` processos** (~`US$ 5,6k – US$ 7,7k/ano` equiv. RDS); `data_checksums = on` exige atenção prévia no `pg_upgrade`.

### Slide 10 — Conclusões: O que Podemos vs. O que NÃO Podemos Afirmar (`09:05 – 10:00` · `55 s`)
- **Síntese final (duas colunas):**
  - **Podemos afirmar:** no Windows 11 em carga OLTP em memória, o PG18 entrega integridade padrão (`data_checksums = on`) e AIO (`io_workers = 3`) ao custo de **`+40,35 MiB` de RAM** e **`~1,7%` de teto TPS**, sem alterar CPU.
  - **NÃO podemos afirmar:** que o PG18 seja "mais lento" em produção Linux com bases maiores que a RAM (onde `io_uring`/AIO atua em disco), nem que aumente CPU ou dobre faturas fora de degraus de instância.
- **Fechamento:** agradecimentos e abertura para perguntas.

---

## 3. Checklist Técnico Pré-Apresentação

- [ ] Testar projetor / compartilhamento de tela com os gráficos em `results/graficos/01..10.png` em resolução legível.
- [ ] Deixar pré-carregados no VS Code/terminal: [documento_final.md](documento_final.md), [docker/docker-compose.yml](docker/docker-compose.yml), [data/raw/metadata_ambiente.json](data/raw/metadata_ambiente.json), [data/processed/relatorio_validacao.json](data/processed/relatorio_validacao.json) e um log em `data/raw/logs_pgbench/`.
- [ ] Executar previamente `python -m pytest lab05/tests -v` na máquina da apresentação para garantir ambiente Python funcional para a demo.
- [ ] Cronometrar um ensaio completo do trio respeitando **10 minutos** (margem de segurança: terminar em `9 min 30 s`–`9 min 45 s`).

---

## 4. Perguntas Esperadas da Banca e Respostas Objetivas

1. **"Se o PG18 teve latência maior e TPS menor, ele piorou em relação ao PG17?"**
   - *Resposta:* Não necessariamente. A diferença de ~`1,7%` (`+49,3 µs`) ocorreu em uma base pequena (`~150 MB`) residente em RAM, na qual o novo AIO (`io_method = worker`) não gera ganho de leitura em disco, mas o PG18 já ativa por padrão `data_checksums = on` (proteção contra corrupção silenciosa, que era `off` no PG17). Em produção com bases maiores que a RAM em Linux (`io_uring`), o AIO pode gerar ganhos significativos.
2. **"Por que aplicaram Bonferroni se já tinham $\alpha = 0{,}05$?"**
   - *Resposta:* Testamos 4 métricas correlacionadas no mesmo experimento (Spearman `latência × TPS = -0,9997` e `CPU × Memória = +0,4155`). Para evitar inflação do Erro Tipo I (falso positivo), ajustamos $\alpha_{\text{adj}} = 0{,}05 / 4 = 0{,}0125$, mantendo transparência ao reportar também o $p$ bruto.
3. **"Por que usaram binários nativos em vez de Docker se o plano previa Docker?"**
   - *Resposta:* O ambiente Docker completo foi preparado e versionado em `docker/docker-compose.yml`, mas a estação onde a coleta foi executada não possuía Docker Desktop/WSL2. Para gerar dados 100% reais sem simulação, usamos os binários oficiais portáteis do PostgreSQL (`17.12` e `18.7`) com os mesmos parâmetros de `postgresql.conf`, `psutil` equivalente ao `docker stats`, e registramos essa adaptação explicitamente nas ameaças à validade externa (`E1` e `E2`).
4. **"Por que não removeram os outliers encontrados na validação?"**
   - *Resposta:* Por integridade científica (não excluir dados desfavoráveis). Os outliers foram sinalizados de forma não destrutiva via regra `1,5 × IQR` e avaliados em análise de sensibilidade separada — que confirmou a estabilidade da conclusão principal de memória ($p = 1{,}50 \times 10^{-27}$ sem outliers) e da neutralidade de CPU ($p = 0{,}1314$).
5. **"O que um time de engenharia deve fazer amanhã com base no estudo de vocês?"**
   - *Resposta:* Três ações práticas: (1) revisar limites de memória em containers enxutos (`< 750 MiB`), adicionando `64–128 MiB` de folga para evitar `OOMKill` pelos `io_workers`; (2) planejar a compatibilidade de `data_checksums = on` antes de rodar `pg_upgrade` a partir do PG17; e (3) testar a própria carga em homologação Linux se o banco for maior que a RAM.
