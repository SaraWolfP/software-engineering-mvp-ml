"""
atributos.py
Catálogo dos atributos que o modelo recebe: nome, tipo, faixa e opções.

É a fonte única de verdade para três consumidores:
    - a validação do corpo de POST /predicoes/;
    - a rota GET /modelo/atributos, que a interface usa para montar o formulário;
    - a checagem de consistência com os metadados do modelo, feita no boot.

Os códigos das opções (A11, A12…) são os do dataset original da UCI, que o
pipeline exportado espera receber. Os rótulos em português são só para exibição.

Os três atributos removidos por privacidade no notebook — estado civil/sexo,
trabalhador estrangeiro e telefone — não aparecem aqui: o sistema não os pede
e rejeita requisições que os enviem.
"""

from __future__ import annotations

#: Atributos numéricos. As faixas são as observadas nos dados de treino: fora
#: delas o modelo estaria extrapolando, e a API prefere recusar a responder.
ATRIBUTOS_NUMERICOS: list[dict] = [
    {
        'nome': 'duracao_meses',
        'rotulo': 'Prazo do crédito',
        'unidade': 'meses',
        'minimo': 4,
        'maximo': 72,
    },
    {
        'nome': 'valor_credito',
        'rotulo': 'Valor do crédito',
        'unidade': 'DM',
        'minimo': 250,
        'maximo': 18424,
        'ajuda': 'Em marcos alemães (DM), a moeda do dataset original.',
    },
    {
        'nome': 'taxa_parcela_renda',
        'rotulo': 'Peso da parcela na renda',
        'unidade': '',
        'minimo': 1,
        'maximo': 4,
        'ajuda': 'Parcela como percentual da renda disponível, no código ordinal do dataset.',
    },
    {
        'nome': 'tempo_residencia',
        'rotulo': 'Tempo na residência atual',
        'unidade': '',
        'minimo': 1,
        'maximo': 4,
        'ajuda': 'Código ordinal do dataset: quanto maior, mais tempo no endereço.',
    },
    {
        'nome': 'idade',
        'rotulo': 'Idade',
        'unidade': 'anos',
        'minimo': 19,
        'maximo': 75,
    },
    {
        'nome': 'creditos_existentes',
        'rotulo': 'Créditos já existentes no banco',
        'unidade': 'créditos',
        'minimo': 1,
        'maximo': 4,
    },
    {
        'nome': 'dependentes',
        'rotulo': 'Dependentes',
        'unidade': 'pessoas',
        'minimo': 1,
        'maximo': 2,
        'ajuda': 'Pessoas que dependem financeiramente do cliente.',
    },
]

#: Atributos categóricos, com os códigos aceitos e seus rótulos.
ATRIBUTOS_CATEGORICOS: list[dict] = [
    {
        'nome': 'status_conta_corrente',
        'rotulo': 'Saldo da conta corrente',
        'opcoes': {
            'A11': 'Negativo (< 0 DM)',
            'A12': 'Entre 0 e 200 DM',
            'A13': '200 DM ou mais / salário depositado há 1 ano ou mais',
            'A14': 'Não tem conta corrente',
        },
    },
    {
        'nome': 'historico_credito',
        'rotulo': 'Histórico de crédito',
        'opcoes': {
            'A30': 'Nunca tomou crédito / todos pagos em dia',
            'A31': 'Todos os créditos neste banco pagos em dia',
            'A32': 'Créditos atuais pagos em dia até agora',
            'A33': 'Atrasou pagamentos no passado',
            'A34': 'Conta crítica / créditos em outros bancos',
        },
    },
    {
        'nome': 'finalidade',
        'rotulo': 'Finalidade do crédito',
        # A47 ("férias") existe na documentação, mas não aparece em nenhum
        # registro do dataset; o modelo nunca a viu, então não é oferecida.
        'opcoes': {
            'A40': 'Carro novo',
            'A41': 'Carro usado',
            'A42': 'Móveis / equipamentos',
            'A43': 'Rádio / televisão',
            'A44': 'Eletrodomésticos',
            'A45': 'Reparos',
            'A46': 'Educação',
            'A48': 'Requalificação profissional',
            'A49': 'Negócios',
            'A410': 'Outros',
        },
    },
    {
        'nome': 'poupanca',
        'rotulo': 'Poupança',
        'opcoes': {
            'A61': 'Menos de 100 DM',
            'A62': 'Entre 100 e 500 DM',
            'A63': 'Entre 500 e 1.000 DM',
            'A64': '1.000 DM ou mais',
            'A65': 'Desconhecida / não tem poupança',
        },
    },
    {
        'nome': 'tempo_emprego',
        'rotulo': 'Tempo no emprego atual',
        'opcoes': {
            'A71': 'Desempregado',
            'A72': 'Menos de 1 ano',
            'A73': 'De 1 a 4 anos',
            'A74': 'De 4 a 7 anos',
            'A75': '7 anos ou mais',
        },
    },
    {
        'nome': 'outros_devedores',
        'rotulo': 'Outros devedores / fiadores',
        'opcoes': {
            'A101': 'Nenhum',
            'A102': 'Co-requerente',
            'A103': 'Fiador',
        },
    },
    {
        'nome': 'patrimonio',
        'rotulo': 'Principal bem',
        'opcoes': {
            'A121': 'Imóvel',
            'A122': 'Poupança habitacional / seguro de vida',
            'A123': 'Carro ou outro bem',
            'A124': 'Desconhecido / nenhum bem',
        },
    },
    {
        'nome': 'outros_parcelamentos',
        'rotulo': 'Outros parcelamentos em andamento',
        'opcoes': {
            'A141': 'Em banco',
            'A142': 'Em lojas',
            'A143': 'Nenhum',
        },
    },
    {
        'nome': 'moradia',
        'rotulo': 'Moradia',
        'opcoes': {
            'A151': 'Aluguel',
            'A152': 'Própria',
            'A153': 'Cedida (sem custo)',
        },
    },
    {
        'nome': 'emprego',
        'rotulo': 'Qualificação profissional',
        'opcoes': {
            'A171': 'Desempregado / não qualificado não residente',
            'A172': 'Não qualificado, residente',
            'A173': 'Qualificado / servidor',
            'A174': 'Gestão / autônomo / altamente qualificado',
        },
    },
]

#: Nomes na ordem em que o modelo foi treinado (numéricos, depois categóricos).
NOMES_NUMERICOS = [atributo['nome'] for atributo in ATRIBUTOS_NUMERICOS]
NOMES_CATEGORICOS = [atributo['nome'] for atributo in ATRIBUTOS_CATEGORICOS]
NOMES_ATRIBUTOS = NOMES_NUMERICOS + NOMES_CATEGORICOS


def catalogo_publico() -> dict:
    """
    Descreve os atributos no formato consumido pela interface.

    Retorna:
        Dicionário com as listas de atributos numéricos e categóricos; as
        opções categóricas vêm como lista de {valor, rotulo}, na ordem do código.
    """
    return {
        'numericos': ATRIBUTOS_NUMERICOS,
        'categoricos': [
            {
                **{chave: valor for chave, valor in atributo.items() if chave != 'opcoes'},
                'opcoes': [
                    {'valor': codigo, 'rotulo': rotulo}
                    for codigo, rotulo in atributo['opcoes'].items()
                ],
            }
            for atributo in ATRIBUTOS_CATEGORICOS
        ],
    }
