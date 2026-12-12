"""
validacao.py
Validadores reutilizados pelas rotas.

Cada função levanta `ErroValidacao` com uma mensagem já pronta para o usuário.
As rotas capturam essa exceção num único ponto e devolvem HTTP 400, o que evita
repetir o mesmo bloco de `if` em toda rota que aceita corpo JSON.
"""

from __future__ import annotations

from servicos.atributos import ATRIBUTOS_CATEGORICOS, ATRIBUTOS_NUMERICOS, NOMES_ATRIBUTOS


class ErroValidacao(ValueError):
    """Entrada do usuário inconsistente. Vira HTTP 400 na camada de rotas."""


def exige_corpo(dados) -> dict:
    """
    Garante que a requisição trouxe um corpo JSON não vazio.

    Argumentos:
        dados: resultado de `request.get_json(silent=True)`.

    Retorna:
        O próprio dicionário.

    Lança:
        ErroValidacao: se o corpo estiver ausente, vazio ou não for um objeto.
    """
    if not dados or not isinstance(dados, dict):
        raise ErroValidacao("Corpo da requisição ausente ou inválido.")
    return dados


def exige_campos(dados: dict, campos: list[str]) -> None:
    """
    Verifica a presença de todos os campos obrigatórios.

    Argumentos:
        dados: corpo da requisição.
        campos: nomes que precisam estar presentes.

    Lança:
        ErroValidacao: listando os campos ausentes.
    """
    faltando = [campo for campo in campos if campo not in dados]
    if faltando:
        raise ErroValidacao(f"Campos obrigatórios ausentes: {', '.join(faltando)}.")


def rejeita_campos_extras(dados: dict, campos_aceitos: list[str]) -> None:
    """
    Recusa campos que a rota não conhece.

    Aceitar e ignorar campos extras pareceria inofensivo, mas é por aqui que
    um cliente acabaria enviando — e um log acabaria guardando — dados que o
    sistema decidiu não tratar, como sexo ou nacionalidade.

    Lança:
        ErroValidacao: listando os campos não reconhecidos.
    """
    extras = sorted(set(dados) - set(campos_aceitos))
    if extras:
        raise ErroValidacao(f"Campos não reconhecidos: {', '.join(extras)}.")


def valida_inteiro(valor, campo: str, minimo: int, maximo: int) -> int:
    """
    Valida um número inteiro dentro de uma faixa fechada.

    Aceita 36 e 36.0, mas recusa 36.5, texto e booleanos (em Python, True é
    um int e passaria despercebido por uma conversão ingênua).

    Argumentos:
        valor: valor cru vindo do JSON.
        campo: nome do campo, usado na mensagem de erro.
        minimo: menor valor aceito (inclusivo).
        maximo: maior valor aceito (inclusivo).

    Retorna:
        O valor convertido para int.

    Lança:
        ErroValidacao: se não for inteiro ou estiver fora da faixa.
    """
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or int(valor) != valor:
        raise ErroValidacao(f"O campo '{campo}' deve ser um número inteiro.")

    convertido = int(valor)
    if not minimo <= convertido <= maximo:
        raise ErroValidacao(f"O campo '{campo}' deve estar entre {minimo} e {maximo}.")

    return convertido


def valida_opcao(valor, campo: str, opcoes) -> str:
    """
    Valida um campo que só aceita valores de um conjunto fechado.

    Argumentos:
        valor: valor cru vindo do JSON.
        campo: nome do campo, usado na mensagem de erro.
        opcoes: valores aceitos.

    Retorna:
        O valor normalizado em maiúsculas.

    Lança:
        ErroValidacao: se o valor não estiver entre as opções.
    """
    normalizado = str(valor).strip().upper()
    if normalizado not in opcoes:
        raise ErroValidacao(
            f"O campo '{campo}' deve ser um de: {', '.join(opcoes)}."
        )
    return normalizado


def valida_pedido_credito(dados: dict) -> dict:
    """
    Valida e normaliza os atributos de um pedido de crédito.

    Argumentos:
        dados: corpo da requisição já verificado por `exige_corpo`.

    Retorna:
        Dicionário com os 17 atributos esperados pelo modelo, já convertidos.

    Lança:
        ErroValidacao: na primeira inconsistência encontrada.
    """
    rejeita_campos_extras(dados, NOMES_ATRIBUTOS)
    exige_campos(dados, NOMES_ATRIBUTOS)

    pedido = {}
    for atributo in ATRIBUTOS_NUMERICOS:
        nome = atributo['nome']
        pedido[nome] = valida_inteiro(dados[nome], nome, atributo['minimo'], atributo['maximo'])

    for atributo in ATRIBUTOS_CATEGORICOS:
        nome = atributo['nome']
        pedido[nome] = valida_opcao(dados[nome], nome, tuple(atributo['opcoes']))

    return pedido
