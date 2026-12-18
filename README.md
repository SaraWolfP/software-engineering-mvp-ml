# Risco de Crédito — Machine Learning

Classificador de risco de crédito que separa **bons** de **maus pagadores** a partir dos dados de um pedido de empréstimo. O modelo é treinado num notebook do Google Colab com o dataset **German Credit (UCI)** e servido de forma embarcada por uma aplicação *full stack*: o *back-end* carrega o arquivo do modelo, a interface recebe os dados de um novo cliente e exibe a classe prevista.

[![Abrir no Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/SaraWolfP/software-engineering-mvp-ml/blob/main/notebook/mvp_risco_de_credito.ipynb)

---

## O que está neste repositório

| Entrega | Onde |
|---|---|
| **Notebook** com todo o processo de criação do modelo | [`notebook/mvp_risco_de_credito.ipynb`](notebook/mvp_risco_de_credito.ipynb) |
| **Aplicação *full stack*** | [`api/`](api/) (back-end) e [`front/`](front/) (front-end) |
| **Teste automatizado do modelo** (PyTest) | [`api/testes/test_modelo.py`](api/testes/test_modelo.py) |
| **Vídeo** de apresentação | [Assistir no Google Drive](https://drive.google.com/file/d/1P4F0Q_XYOIWxWt6a5dD3z_yJwxKl6d_S/view?usp=sharing) · arquivo em [`video/MVP.mov`](video/MVP.mov) |
| Dataset usado pelo notebook | [`dados/german_credit.csv`](dados/german_credit.csv) |
| Modelo exportado e seus metadados | [`api/modelo/`](api/modelo/) |

---

## Arquitetura

![Arquitetura da aplicação](docs/arquitetura.png)

O treino acontece **uma vez**, no notebook. O que sai dele — o *pipeline* serializado, os metadados e um conjunto de teste de referência — é copiado para `api/modelo/`. A API só **carrega** esse arquivo; nenhum treino acontece na aplicação.

---

## O problema

Antes de conceder um crédito, uma instituição precisa estimar a chance de o cliente não pagar. Este MVP continua o tema do anterior ([simulador de financiamento](https://github.com/SaraWolfP/software-architecture-mvp-front)), que ajudava quem já tem um contrato; aqui o foco é o momento da **concessão**.

**Dataset:** [Statlog (German Credit Data)](https://archive.ics.uci.edu/dataset/144/statlog+german+credit+data), UCI Machine Learning Repository — 1.000 clientes, 20 atributos, 70% bons e 30% maus pagadores. Licença **CC BY 4.0**. O CSV em `dados/` é o arquivo original com nomes de colunas em português; os valores foram preservados.

A documentação do dataset traz uma **matriz de custo**: aprovar um mau pagador custa 5; recusar um bom pagador custa 1. Isso orienta a escolha das métricas.

---

## O modelo

O notebook compara **KNN**, **Árvore de Classificação**, **Naive Bayes** e **SVM**, cada um com três tratamentos dos atributos numéricos (original, padronização e normalização), usando *pipelines*, validação cruzada estratificada de 10 *folds* e `GridSearchCV`. A métrica de seleção é o **F1 da classe "mau pagador"**, porque a acurácia engana numa base 70/30: aprovar todos já acerta 70%.

**Modelo escolhido:** SVM de *kernel* linear, `C = 0,01`, `class_weight='balanced'`, com padronização.

| Métrica (200 clientes do teste) | Valor | Requisito do PyTest |
|---|---|---|
| Acurácia | 0,745 | ≥ 0,70 |
| *Recall* do mau pagador | 0,800 | ≥ 0,70 |
| F1 do mau pagador | 0,653 | ≥ 0,60 |
| Custo médio por cliente | 0,495 | ≤ 0,70 |
| AUC | 0,826 | — |

As estratégias triviais custam 1,50 (aprovar todos) e 0,70 (recusar todos); o modelo custa 0,495.

---

## Estrutura do projeto

```
software-engineering-mvp-ml/
├── notebook/
│   └── mvp_risco_de_credito.ipynb   # Relatório do processo de machine learning
├── dados/
│   └── german_credit.csv            # Dataset lido pelo notebook via URL raw
├── api/                             # Back-end
│   ├── app.py                       # Ponto de entrada: blueprints, Swagger, carga do modelo
│   ├── banco_de_dados.py            # Conexão SQLite e operações genéricas
│   ├── rotas/
│   │   ├── modelo.py                # Metadados e catálogo de atributos
│   │   └── predicoes.py             # Classificação e histórico (POST, GET, DELETE)
│   ├── servicos/
│   │   ├── atributos.py             # Fonte única dos atributos: faixas, opções e rótulos
│   │   ├── preditor.py              # Carga do .pkl com verificação de SHA-256 e predição
│   │   └── validacao.py             # Validadores compartilhados pelas rotas
│   ├── modelo/
│   │   ├── modelo_credito.pkl       # Pipeline exportado pelo notebook
│   │   ├── metadados_modelo.json    # Algoritmo, métricas, versões e hash
│   │   └── dados_teste.csv          # Conjunto de teste usado pelo PyTest
│   ├── testes/
│   │   ├── test_modelo.py           # Requisitos de desempenho do modelo
│   │   └── test_rotas.py            # Integração das rotas
│   ├── scripts/
│   │   └── gera_candidato_ruim.py   # Demonstra o teste barrando um modelo ruim
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   └── Dockerfile                   # Build em dois estágios: testes → imagem final
├── front/                           # Front-end
│   ├── index.html
│   ├── css/style.css
│   ├── js/
│   │   ├── api.js                   # Todas as chamadas à API
│   │   ├── modelo.js                # Faixa com as métricas do modelo
│   │   ├── formulario.js            # Formulário montado a partir do catálogo da API
│   │   ├── resultado.js             # Card com o resultado da predição
│   │   ├── historico.js             # Histórico paginado
│   │   └── app.js                   # Inicialização
│   ├── vendor/                      # Bootstrap e Bootstrap Icons (versionados)
│   ├── nginx.conf                   # Servidor estático e proxy /api/ → api:5000
│   └── Dockerfile
├── docs/arquitetura.png
└── docker-compose.yml               # Sobe front + API com um comando
```

---

## Como executar

### Opção 1 — Docker Compose (recomendado)

**Pré-requisito:** [Docker](https://docs.docker.com/get-docker/) com **Docker Compose v2** (o comando é `docker compose`, com espaço).

```bash
git clone https://github.com/SaraWolfP/software-engineering-mvp-ml.git
cd software-engineering-mvp-ml

docker compose up --build
```

O build da API **roda a suíte de testes** antes de gerar a imagem. Quando os dois containers estiverem no ar:

| O quê | Endereço |
|---|---|
| **Interface** | http://localhost:8080 |
| Documentação da API (Swagger) | http://localhost:8080/api/apidocs ou http://localhost:5001/apidocs |

Para encerrar: `Ctrl+C` e `docker compose down`. O histórico fica no volume `dados-api`; `docker compose down -v` o apaga.

> Se a porta 8080 ou 5001 já estiver em uso, troque o **primeiro** número do par correspondente em `docker-compose.yml` (ex.: `"8081:80"`).

### Opção 2 — Ambiente local, sem Docker

**Pré-requisito:** Python **3.10 a 3.13**. O scikit-learn fica fixado na versão que serializou o modelo (1.6.1), e ela não tem pacotes para o 3.14.

```bash
# Terminal 1 — API
cd api
python3 -m venv venv
source venv/bin/activate            # Windows: venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
python app.py                       # http://127.0.0.1:5000 · Swagger em /apidocs

# Terminal 2 — interface
cd front
python3 -m http.server 3000         # http://localhost:3000
```

Fora do nginx, `js/api.js` detecta o ambiente e aponta para `http://127.0.0.1:5000`. Não abra o `index.html` com duplo clique: o protocolo `file://` bloqueia as requisições.

### O notebook

Clique no selo **Abrir no Colab** no topo desta página e use **Ambiente de execução → Executar tudo**. O notebook lê o dataset pela URL do GitHub e não precisa de nenhum *upload*.

---

## Testes

```bash
cd api
python -m pytest testes/ -v
```

São 35 testes em dois arquivos:

- **`test_modelo.py`** — a barreira de implantação. Carrega o modelo pelo mesmo caminho da produção (com a verificação de SHA-256) e o avalia nos 200 clientes do conjunto de teste, que o modelo nunca viu:

  | Requisito | Por quê |
  |---|---|
  | Acurácia ≥ 0,70 | Aprovar todos já acerta 70%: abaixo disso, o modelo é pior que não ter modelo. |
  | *Recall* ≥ 0,70 | Deixar passar um mau pagador é o erro mais caro (custo 5). |
  | F1 ≥ 0,60 | Impede que o *recall* seja "comprado" recusando quase todo mundo. |
  | Custo médio ≤ 0,70 | O modelo precisa sair mais barato que recusar todos os pedidos. |

  Também confere que um `.pkl` adulterado é recusado e que todo código categórico do teste é aceito pela validação da API.

- **`test_rotas.py`** — integração de todas as rotas contra um banco temporário, usando o modelo real.

### Como o teste impede a implantação de um modelo ruim

O `Dockerfile` da API tem dois estágios. O primeiro roda `pytest`; o segundo — a imagem que vai para produção — copia do primeiro o próprio modelo testado e um arquivo-marcador gerado só se os testes passarem. **Se o modelo não atingir os requisitos, o `docker build` falha e não existe imagem para subir.**

Para ver isso acontecer, gere um candidato que aprova todos os pedidos e aponte o teste para ele:

```bash
cd api
python scripts/gera_candidato_ruim.py /tmp/candidato
MODELO_DIR=/tmp/candidato python -m pytest testes/test_modelo.py -v
```

O candidato passa na acurácia (70%) — e é reprovado em *recall*, F1 e custo. A acurácia sozinha o teria deixado passar.

---

## Rotas da API

| Método | Rota | Descrição |
|---|---|---|
| `POST` | `/predicoes/` | Classifica um pedido e guarda no histórico |
| `GET` | `/predicoes/` | Histórico, da mais recente à mais antiga; aceita `?resultado=MAU&pagina=1&por_pagina=10` |
| `GET` | `/predicoes/<id>` | Detalha uma predição |
| `DELETE` | `/predicoes/<id>` | Remove uma predição |
| `GET` | `/modelo/` | Algoritmo, métricas, versões e hash do modelo carregado |
| `GET` | `/modelo/atributos` | Atributos aceitos, com faixas e opções — a interface monta o formulário a partir daqui |
| `GET` | `/health` | Estado da API e do modelo |
| `GET` | `/apidocs` | Swagger |

Exemplo:

```bash
curl -X POST http://localhost:5001/predicoes/ \
  -H 'Content-Type: application/json' \
  -d '{"duracao_meses":48,"valor_credito":12000,"taxa_parcela_renda":4,
       "tempo_residencia":4,"idade":22,"creditos_existentes":1,"dependentes":1,
       "status_conta_corrente":"A11","historico_credito":"A31","finalidade":"A40",
       "poupanca":"A61","tempo_emprego":"A72","outros_devedores":"A101",
       "patrimonio":"A124","outros_parcelamentos":"A143","moradia":"A151","emprego":"A173"}'
```

---

## Segurança e privacidade

A reflexão completa está na seção 13 do notebook. Na aplicação, ela se traduz em:

- **Atributos sensíveis fora do modelo.** Sexo/estado civil e condição de trabalhador estrangeiro foram retirados (não discriminação, LGPD art. 6º, IX); telefone também, por não ser necessário (minimização, art. 6º, III). O notebook mostra que isso não custou desempenho mensurável. A API **recusa** requisições que tragam esses campos.
- **Integridade do modelo.** `pickle.load` executa código; carregar um `.pkl` adulterado equivale a executar código arbitrário. A API confere o SHA-256 do arquivo contra os metadados e **não sobe** se não bater.
- **Histórico sem identificação.** Nenhuma coluna guarda nome, documento ou contato. Cada predição registra o hash do modelo que a produziu, para auditoria.
- **Validação estrita.** Campos ausentes, desconhecidos, fora da faixa vista no treino ou com códigos que o modelo nunca viu são recusados com HTTP 400. Erros internos nunca devolvem *stack trace*.

---

## Limitações

- Os dados descrevem clientes alemães dos anos 1970, com valores em marcos. O modelo ilustra a técnica e **não deve ser usado em decisões reais de crédito**.
- Só existem rótulos para quem recebeu crédito na época (viés de seleção).
- O modelo recusa uma parte considerável dos bons pagadores — o preço de encontrar 80% dos maus, coerente com a matriz de custo.
- SQLite atende a um MVP de usuário único.

---

## Autoria

Desenvolvido por **Sara Wolf Peretti** como MVP da Pós-graduação em Engenharia de Software — PUC-Rio.

Dataset: Hofmann, H. (1994). *Statlog (German Credit Data)*. UCI Machine Learning Repository. https://doi.org/10.24432/C5NC77
