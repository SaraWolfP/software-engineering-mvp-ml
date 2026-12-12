"""
app.py
Ponto de entrada da API do classificador de risco de crédito.

Duas coisas acontecem no escopo de módulo, e não dentro de
`if __name__ == '__main__'` — sob gunicorn esse bloco nunca executa:

    1. a criação do banco, se ainda não existir;
    2. a carga do modelo de machine learning, com verificação de integridade.

Se o modelo estiver ausente ou adulterado, a API se recusa a subir. É melhor
um container que não inicia do que um que responde com um modelo desconhecido.
"""

import os

from flasgger import Swagger
from flask import Flask, jsonify
from flask_cors import CORS
from werkzeug.middleware.proxy_fix import ProxyFix

import banco_de_dados as bd
from rotas.modelo import bp as modelo_bp
from rotas.predicoes import bp as predicoes_bp
from servicos.preditor import carrega_modelo

#: Metadados exibidos na página do Swagger em /apidocs.
CONFIG_SWAGGER = {
    'title': 'Risco de Crédito — API',
    'uiversion': 3,
    'description': (
        'API REST que carrega um modelo de machine learning treinado com o '
        'dataset German Credit (UCI) e classifica pedidos de crédito como bom '
        'ou mau pagador, guardando o histórico das predições.'
    ),
    'version': '1.0.0',
}

app = Flask(__name__)

# Atrás do nginx, a API é servida em /api/. O ProxyFix lê os cabeçalhos
# X-Forwarded-* que o proxy envia e faz o Flask gerar URLs com o prefixo, a
# porta e o host corretos — sem ele, o Swagger em /api/apidocs redirecionaria
# para /apidocs/ e buscaria seus arquivos estáticos fora do proxy.
# Acessada diretamente, sem proxy, a API não recebe esses cabeçalhos e nada muda.
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

CORS(app)
Swagger(app, template={'info': CONFIG_SWAGGER})

app.register_blueprint(modelo_bp)
app.register_blueprint(predicoes_bp)

# Idempotente: cria as tabelas que ainda não existirem, a cada boot do worker.
bd.inicializa_db()

# O modelo é lido uma única vez e fica em memória para todas as requisições.
app.config['MODELO'], app.config['METADADOS'] = carrega_modelo()


@app.route('/', methods=['GET'])
def raiz():
    """
    Apresenta a API e aponta os caminhos úteis.
    ---
    tags:
      - Infraestrutura
    responses:
      200:
        description: |
          Índice da API. Existe para que quem abrir a raiz no navegador —
          esperando a interface, por exemplo — receba uma orientação em vez
          de um 404 seco.
    """
    return jsonify({
        'nome': CONFIG_SWAGGER['title'],
        'versao': CONFIG_SWAGGER['version'],
        'descricao': CONFIG_SWAGGER['description'],
        'documentacao': '/apidocs',
        'health': '/health',
        'recursos': {
            'modelo': '/modelo/',
            'atributos': '/modelo/atributos',
            'predicoes': '/predicoes/',
        },
        'interface': 'A interface web roda em http://localhost:8080',
    }), 200


@app.route('/health', methods=['GET'])
def health():
    """
    Verifica se a API está no ar e qual modelo está carregado.
    ---
    tags:
      - Infraestrutura
    responses:
      200:
        description: |
          A API está operante e o modelo foi carregado com o hash conferido.
          Se a carga tivesse falhado, a API nem teria subido.
    """
    metadados = app.config['METADADOS']
    return jsonify({
        'api': 'ok',
        'modelo': metadados['estimador'],
        'modelo_sha256': metadados['sha256'][:12],
        'versao': CONFIG_SWAGGER['version'],
    }), 200


@app.errorhandler(404)
def rota_nao_encontrada(_erro):
    """Uniformiza o 404 do Flask com o formato de erro das demais rotas."""
    return jsonify({'erro': 'Rota não encontrada. Consulte a documentação em /apidocs.'}), 404


@app.errorhandler(405)
def metodo_nao_permitido(_erro):
    """Uniformiza o 405 do Flask com o formato de erro das demais rotas."""
    return jsonify({'erro': 'Método HTTP não permitido nesta rota.'}), 405


@app.errorhandler(500)
def erro_interno(_erro):
    """Evita vazar stack trace para o cliente em caso de falha não prevista."""
    return jsonify({'erro': 'Erro interno no servidor.'}), 500


if __name__ == '__main__':
    app.run(
        host=os.getenv('FLASK_HOST', '127.0.0.1'),
        port=int(os.getenv('FLASK_PORT', '5000')),
        debug=os.getenv('FLASK_DEBUG', '1') == '1',
    )
