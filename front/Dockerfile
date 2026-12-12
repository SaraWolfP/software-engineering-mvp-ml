# ─────────────────────────────────────────────────────────────────────────────
# Interface do classificador de risco de crédito
#
# nginx serve os arquivos estáticos e repassa /api/ para o container da API
# pela rede interna do Docker. Esse proxy elimina o CORS e faz a interface
# funcionar sem depender de nenhuma porta publicada no host.
#
# As bibliotecas (Bootstrap e Bootstrap Icons) estão versionadas em vendor/:
# a imagem é autocontida e nada é buscado em CDN quando o usuário abre a página.
# ─────────────────────────────────────────────────────────────────────────────
FROM nginx:1.27-alpine

LABEL org.opencontainers.image.title="Risco de Crédito — Interface"
LABEL org.opencontainers.image.description="Interface do classificador de risco de crédito"
LABEL org.opencontainers.image.source="https://github.com/SaraWolfP/software-engineering-mvp-ml"

COPY nginx.conf /etc/nginx/conf.d/default.conf

# O --chmod não é detalhe: o COPY preserva o modo do arquivo na máquina de
# quem constrói, e o nginx roda como usuário 'nginx'. Um arquivo que esteja
# 600 no host chega 600 na imagem, o worker não consegue lê-lo e a resposta
# é 403 Forbidden — mesmo com tudo no lugar certo.
COPY --chmod=644 index.html /usr/share/nginx/html/
COPY --chmod=644 css/       /usr/share/nginx/html/css/
COPY --chmod=644 js/        /usr/share/nginx/html/js/
COPY --chmod=644 vendor/    /usr/share/nginx/html/vendor/

# Diretórios precisam do bit de execução para serem atravessados.
RUN find /usr/share/nginx/html -type d -exec chmod 755 {} +

EXPOSE 80

# 127.0.0.1 e não "localhost": no Alpine, localhost resolve primeiro para o
# IPv6 ::1, o nginx.conf só escuta em IPv4, e o wget do BusyBox não tenta o
# endereço seguinte — o container fica "unhealthy" com o site funcionando.
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD wget --quiet --tries=1 --spider http://127.0.0.1/ || exit 1
