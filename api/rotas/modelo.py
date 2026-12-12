"""
modelo.py
Rotas de consulta sobre o modelo de machine learning carregado.

    GET /modelo/            metadados: algoritmo, métricas, versões e hash
    GET /modelo/atributos   catálogo dos atributos que o modelo recebe

A interface usa o catálogo para montar o formulário. Assim, faixas, opções e
rótulos ficam definidos num único lugar — o back-end — e o formulário nunca
oferece um valor que a validação recusaria.
"""

from flask import Blueprint, current_app, jsonify

from servicos.atributos import catalogo_publico

bp = Blueprint('modelo', __name__, url_prefix='/modelo')

#: Campos dos metadados expostos publicamente.
CAMPOS_PUBLICOS = (
    'nome', 'algoritmo', 'estimador', 'hiperparametros', 'classes',
    'metrica_selecao', 'f1_validacao_cruzada', 'metricas_teste',
    'atributos_removidos_por_privacidade', 'versoes', 'treinado_em', 'sha256',
)


@bp.route('/', methods=['GET'])
def detalhar_modelo():
    """
    Descreve o modelo carregado no back-end.
    ---
    tags:
      - Modelo
    responses:
      200:
        description: |
          Algoritmo, hiperparâmetros, métricas no conjunto de teste, versões das
          bibliotecas usadas no treino e o hash SHA-256 conferido na carga.
    """
    metadados = current_app.config['METADADOS']
    return jsonify({campo: metadados.get(campo) for campo in CAMPOS_PUBLICOS}), 200


@bp.route('/atributos', methods=['GET'])
def listar_atributos():
    """
    Lista os atributos que o modelo recebe, com faixas e opções aceitas.
    ---
    tags:
      - Modelo
    responses:
      200:
        description: |
          Atributos numéricos (com mínimo e máximo) e categóricos (com os
          códigos aceitos e seus rótulos em português).
    """
    return jsonify(catalogo_publico()), 200
