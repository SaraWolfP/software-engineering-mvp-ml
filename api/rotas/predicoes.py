"""
predicoes.py
Rotas REST do recurso Predição — a classificação de um pedido de crédito.

    POST   /predicoes/        classifica um pedido e guarda no histórico
    GET    /predicoes/        lista o histórico com filtro e paginação
    GET    /predicoes/<id>    detalha uma predição
    DELETE /predicoes/<id>    remove uma predição do histórico
"""

import json
from datetime import datetime, timezone

import banco_de_dados as bd
from flask import Blueprint, current_app, jsonify, request

from servicos.preditor import RESULTADOS, ROTULOS, prediz
from servicos.validacao import ErroValidacao, exige_corpo, valida_pedido_credito

bp = Blueprint('predicoes', __name__, url_prefix='/predicoes')

#: Teto de itens por página, para evitar que um cliente peça a base inteira.
POR_PAGINA_MAXIMO = 100

#: Valores aceitos no filtro `resultado` da listagem.
RESULTADOS_ACEITOS = tuple(RESULTADOS.values())


def _serializa(registro) -> dict:
    """Converte uma linha da tabela Predicoes no formato de resposta da API."""
    dados = dict(registro)
    dados['entradas'] = json.loads(dados['entradas'])
    dados['rotulo'] = ROTULOS[dados['classe']]
    return dados


@bp.route('/', methods=['POST'])
def criar_predicao():
    """
    Classifica um pedido de crédito como bom ou mau pagador.
    ---
    tags:
      - Predições
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [duracao_meses, valor_credito, taxa_parcela_renda, tempo_residencia,
                     idade, creditos_existentes, dependentes, status_conta_corrente,
                     historico_credito, finalidade, poupanca, tempo_emprego,
                     outros_devedores, patrimonio, outros_parcelamentos, moradia, emprego]
          properties:
            duracao_meses:         { type: integer, example: 24, description: "4 a 72" }
            valor_credito:         { type: integer, example: 4000, description: "Em DM, 250 a 18424" }
            taxa_parcela_renda:    { type: integer, example: 3, description: "Código 1 a 4" }
            tempo_residencia:      { type: integer, example: 2, description: "Código 1 a 4" }
            idade:                 { type: integer, example: 35, description: "19 a 75" }
            creditos_existentes:   { type: integer, example: 1, description: "1 a 4" }
            dependentes:           { type: integer, example: 1, description: "1 ou 2" }
            status_conta_corrente: { type: string, example: A14, enum: [A11, A12, A13, A14] }
            historico_credito:     { type: string, example: A32, enum: [A30, A31, A32, A33, A34] }
            finalidade:            { type: string, example: A43, enum: [A40, A41, A42, A43, A44, A45, A46, A48, A49, A410] }
            poupanca:              { type: string, example: A61, enum: [A61, A62, A63, A64, A65] }
            tempo_emprego:         { type: string, example: A73, enum: [A71, A72, A73, A74, A75] }
            outros_devedores:      { type: string, example: A101, enum: [A101, A102, A103] }
            patrimonio:            { type: string, example: A121, enum: [A121, A122, A123, A124] }
            outros_parcelamentos:  { type: string, example: A143, enum: [A141, A142, A143] }
            moradia:               { type: string, example: A152, enum: [A151, A152, A153] }
            emprego:               { type: string, example: A173, enum: [A171, A172, A173, A174] }
    responses:
      201: { description: Pedido classificado e guardado no histórico. }
      400: { description: Campo ausente, desconhecido ou fora da faixa aceita. }
    """
    try:
        pedido = valida_pedido_credito(exige_corpo(request.get_json(silent=True)))
    except ErroValidacao as erro:
        return jsonify({"erro": str(erro)}), 400

    predicao = prediz(current_app.config['MODELO'], pedido)

    registro = {
        'entradas': json.dumps(pedido, ensure_ascii=False),
        'classe': predicao['classe'],
        'resultado': predicao['resultado'],
        'modelo_sha256': current_app.config['METADADOS']['sha256'],
        'criada_em': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
    }

    conn = bd.conecta_db()
    id_predicao = bd.insere_dado(conn, 'Predicoes', registro)
    conn.close()

    return jsonify({
        'id': id_predicao,
        **predicao,
        'entradas': pedido,
        'modelo_sha256': registro['modelo_sha256'],
        'criada_em': registro['criada_em'],
    }), 201


@bp.route('/', methods=['GET'])
def listar_predicoes():
    """
    Lista o histórico de predições, da mais recente para a mais antiga.
    ---
    tags:
      - Predições
    parameters:
      - { in: query, name: resultado,  type: string,  enum: [BOM, MAU], required: false }
      - { in: query, name: pagina,     type: integer, required: false, default: 1 }
      - { in: query, name: por_pagina, type: integer, required: false, default: 10 }
    responses:
      200: { description: Página de predições com metadados de paginação. }
      400: { description: Parâmetro de consulta inválido. }
    """
    filtros = {}
    resultado = request.args.get('resultado')
    if resultado:
        resultado = resultado.upper()
        if resultado not in RESULTADOS_ACEITOS:
            return jsonify({"erro": "O parâmetro 'resultado' deve ser BOM ou MAU."}), 400
        filtros['resultado'] = resultado

    try:
        pagina = max(int(request.args.get('pagina', 1)), 1)
        por_pagina = int(request.args.get('por_pagina', 10))
    except (TypeError, ValueError):
        return jsonify({"erro": "Os parâmetros 'pagina' e 'por_pagina' devem ser inteiros."}), 400

    por_pagina = max(1, min(por_pagina, POR_PAGINA_MAXIMO))

    conn = bd.conecta_db()
    total = bd.conta_dados(conn, 'Predicoes', filtros)
    registros = bd.busca_paginada(
        conn, 'Predicoes', filtros=filtros, ordenar_por='id', ordem='desc',
        limite=por_pagina, deslocamento=(pagina - 1) * por_pagina,
    )
    conn.close()

    return jsonify({
        "itens": [_serializa(registro) for registro in registros],
        "paginacao": {
            "pagina": pagina,
            "por_pagina": por_pagina,
            "total": total,
            "total_paginas": (total + por_pagina - 1) // por_pagina,
        },
    }), 200


@bp.route('/<int:id_predicao>', methods=['GET'])
def detalhar_predicao(id_predicao: int):
    """
    Detalha uma predição do histórico.
    ---
    tags:
      - Predições
    parameters:
      - { in: path, name: id_predicao, type: integer, required: true }
    responses:
      200: { description: Predição encontrada. }
      404: { description: Predição não encontrada. }
    """
    conn = bd.conecta_db()
    registros = bd.busca_paginada(conn, 'Predicoes', filtros={'id': id_predicao}, limite=1)
    conn.close()

    if not registros:
        return jsonify({"erro": "Predição não encontrada."}), 404

    return jsonify(_serializa(registros[0])), 200


@bp.route('/<int:id_predicao>', methods=['DELETE'])
def remover_predicao(id_predicao: int):
    """
    Remove uma predição do histórico.
    ---
    tags:
      - Predições
    parameters:
      - { in: path, name: id_predicao, type: integer, required: true }
    responses:
      200: { description: Predição removida. }
      404: { description: Predição não encontrada. }
    """
    conn = bd.conecta_db()
    removidas = bd.deleta_dados(conn, 'Predicoes', valor=id_predicao)
    conn.close()

    if not removidas:
        return jsonify({"erro": "Predição não encontrada."}), 404

    return jsonify({"mensagem": "Predição removida com sucesso."}), 200
