# Como Rodar o Dashboard de Apresentação (LAB05)

O dashboard em [app.py](app.py) foi projetado especificamente para a apresentação oral de 10 minutos, reunindo apenas os elementos essenciais, gráficos interativos e o simulador ao vivo de impacto em produção.

## 1. Instalar dependências (caso necessário)

Na raiz do repositório `LabExperimentacao`:

```powershell
pip install -r lab05/requirements.txt
```

## 2. Iniciar o dashboard

Na raiz do repositório `LabExperimentacao`:

```powershell
python -m streamlit run lab05/app.py
```

O navegador abrirá automaticamente em `http://localhost:8501`.

## 3. Roteiro rápido das 5 abas na apresentação

1. **1. O Software e Como Fizemos:** comprovação rápida do PostgreSQL (#1 Stack Overflow `57,9%`, `12,90 bi` pulls no Docker Hub), pergunta de pesquisa em linguagem simples e tabela das 7 categorias.
2. **2. Execução & pg_settings (Demo):** validação aprovada (`6,5 vs 6,5`), tabela `pg_settings` (`data_checksums = on`, `io_workers = 3`), série temporal interativa (`1` a `10 s`) e expansor de logs reais pareados (`RUN_002` × `RUN_008`).
3. **3. Resultados Estatísticos:** seletor interativo de métrica (`Memória`, `TPS`, `Latência`, `CPU`), chave ao vivo *"Simular remoção dos outliers IQR"* e tabela inferencial com Bonferroni (`0,0125`) e tamanho do efeito.
4. **4. Impacto & Simulador:** controles ao vivo de limite do container (`MiB` → alerta `OOMKill` em `700 MiB`), porte da frota (`1` a `1.000` instâncias → GiB e custo AWS RDS) e regime de carga (`10%` a `100%` → `0` perda até ~95%).
5. **5. Validade & Conclusão:** 4 ameaças de Wohlin et al., quadro *"O que permite vs. NÃO permite afirmar"* e as 3 recomendações práticas de migração.
