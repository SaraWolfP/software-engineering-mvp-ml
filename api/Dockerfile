# Dockerfile — API do classificador de risco de crédito
#
# Build em dois estágios. O primeiro roda a suíte de testes — inclusive o
# teste de desempenho do modelo — e o segundo só existe se ela passar:
#
#   teste  → instala pytest, roda testes/ e marca o modelo como aprovado
#   final  → imagem de execução, sem pytest nem testes
#
# O estágio final copia do estágio de teste o próprio modelo testado e um
# arquivo-marcador. Isso amarra os dois: o BuildKit não pode pular o estágio
# de teste, e o .pkl que vai para produção é exatamente o que foi avaliado.
# Se alguém trocar o modelo por um que não atinge os requisitos mínimos, o
# `docker build` falha e não há imagem para implantar.

FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# As dependências mudam menos que o código: instalar antes aproveita o cache
# de camadas do Docker nos builds seguintes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt


# ── Estágio de teste: a barreira de implantação ──────────────────────────────
FROM base AS teste

COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt

COPY . .
RUN python -m pytest testes/ -q && touch /tmp/modelo-aprovado


# ── Estágio final: imagem de execução ────────────────────────────────────────
FROM base

LABEL org.opencontainers.image.title="Risco de Crédito — API"
LABEL org.opencontainers.image.description="API REST que serve um classificador de risco de crédito treinado no dataset German Credit (UCI)"
LABEL org.opencontainers.image.source="https://github.com/SaraWolfP/software-engineering-mvp-ml"

# DB_PATH aponta para /app/dados, que é um volume. Sem isso o banco vive na
# camada da imagem e some a cada recriação do container.
ENV DB_PATH=/app/dados/banco_de_dados.db

COPY --from=teste /tmp/modelo-aprovado /tmp/modelo-aprovado
COPY --from=teste /app/modelo/ ./modelo/
COPY app.py banco_de_dados.py ./
COPY rotas/ ./rotas/
COPY servicos/ ./servicos/

RUN mkdir -p /app/dados

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/health', timeout=5)" || exit 1

# Um worker com threads, e não vários processos: dois processos escrevendo no
# mesmo arquivo SQLite produzem "database is locked", e cada processo a mais
# carregaria sua própria cópia do modelo na memória.
CMD ["gunicorn", \
     "--bind", "0.0.0.0:5000", \
     "--workers", "1", \
     "--threads", "4", \
     "--timeout", "60", \
     "--access-logfile", "-", \
     "app:app"]
