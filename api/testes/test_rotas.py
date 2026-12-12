"""
test_rotas.py
Testes de integração das rotas da API.

Rodam contra o cliente de teste do Flask, com um banco SQLite temporário por
sessão — nenhum teste toca o banco de desenvolvimento. O modelo é o real: a
predição devolvida pela rota é conferida contra a do pipeline carregado.

Execução:
    python -m pytest testes/ -v
"""

import os
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

#: Pedido de um cliente com perfil de baixo risco.
PEDIDO_BOM = {
    'duracao_meses': 12, 'valor_credito': 2000, 'taxa_parcela_renda': 2,
    'tempo_residencia': 4, 'idade': 45, 'creditos_existentes': 1, 'dependentes': 1,
    'status_conta_corrente': 'A14', 'historico_credito': 'A34', 'finalidade': 'A43',
    'poupanca': 'A64', 'tempo_emprego': 'A75', 'outros_devedores': 'A101',
    'patrimonio': 'A121', 'outros_parcelamentos': 'A143', 'moradia': 'A152',
    'emprego': 'A173',
}

#: Pedido de um cliente com perfil de alto risco.
PEDIDO_MAU = {
    **PEDIDO_BOM,
    'duracao_meses': 48, 'valor_credito': 12000, 'taxa_parcela_renda': 4,
    'idade': 22, 'status_conta_corrente': 'A11', 'historico_credito': 'A31',
    'finalidade': 'A40', 'poupanca': 'A61', 'tempo_emprego': 'A72',
    'patrimonio': 'A124', 'moradia': 'A151',
}


@pytest.fixture(scope='session')
def cliente():
    """
    Sobe a aplicação com um banco temporário.

    O DB_PATH precisa ser definido antes de importar `app`, porque o módulo
    inicializa o banco no escopo de import.
    """
    with tempfile.TemporaryDirectory() as pasta:
        os.environ['DB_PATH'] = os.path.join(pasta, 'teste.db')

        import app as aplicacao

        aplicacao.app.config['TESTING'] = True
        with aplicacao.app.test_client() as teste:
            yield teste


@pytest.fixture
def id_predicao(cliente):
    """Cria uma predição descartável e devolve seu identificador."""
    resposta = cliente.post('/predicoes/', json=PEDIDO_BOM)
    assert resposta.status_code == 201
    identificador = resposta.get_json()['id']

    yield identificador

    cliente.delete(f'/predicoes/{identificador}')


# ── Infraestrutura ───────────────────────────────────────────────────────────

def test_health_informa_o_modelo_carregado(cliente):
    resposta = cliente.get('/health')

    assert resposta.status_code == 200
    assert resposta.get_json()['api'] == 'ok'
    assert resposta.get_json()['modelo'] == 'SVC'


def test_raiz_aponta_os_recursos(cliente):
    resposta = cliente.get('/')

    assert resposta.status_code == 200
    assert resposta.get_json()['recursos']['predicoes'] == '/predicoes/'


def test_rota_inexistente_devolve_json(cliente):
    """O 404 do Flask tem que sair no mesmo formato das demais rotas."""
    resposta = cliente.get('/rota-que-nao-existe')

    assert resposta.status_code == 404
    assert 'erro' in resposta.get_json()


# ── Modelo ───────────────────────────────────────────────────────────────────

def test_metadados_do_modelo(cliente):
    corpo = cliente.get('/modelo/').get_json()

    assert corpo['estimador'] == 'SVC'
    assert len(corpo['sha256']) == 64
    assert 'estado_civil_sexo' in corpo['atributos_removidos_por_privacidade']


def test_catalogo_de_atributos_cobre_o_pedido(cliente):
    """O formulário montado a partir do catálogo envia exatamente os campos esperados."""
    corpo = cliente.get('/modelo/atributos').get_json()

    nomes = {a['nome'] for a in corpo['numericos']} | {a['nome'] for a in corpo['categoricos']}
    assert nomes == set(PEDIDO_BOM)


# ── Predições: POST ──────────────────────────────────────────────────────────

def test_post_classifica_com_o_modelo_carregado(cliente):
    """A classe devolvida pela rota é a mesma que o pipeline prevê diretamente."""
    import app as aplicacao
    from servicos.preditor import prediz

    resposta = cliente.post('/predicoes/', json=PEDIDO_MAU)
    corpo = resposta.get_json()
    esperado = prediz(aplicacao.app.config['MODELO'], PEDIDO_MAU)

    assert resposta.status_code == 201
    assert corpo['classe'] == esperado['classe']
    assert corpo['resultado'] in ('BOM', 'MAU')
    assert corpo['modelo_sha256'] == aplicacao.app.config['METADADOS']['sha256']

    cliente.delete(f"/predicoes/{corpo['id']}")


def test_post_separa_perfis_opostos(cliente):
    """Um perfil claramente seguro e outro claramente arriscado recebem classes diferentes."""
    bom = cliente.post('/predicoes/', json=PEDIDO_BOM).get_json()
    mau = cliente.post('/predicoes/', json=PEDIDO_MAU).get_json()

    assert bom['resultado'] == 'BOM'
    assert mau['resultado'] == 'MAU'

    for corpo in (bom, mau):
        cliente.delete(f"/predicoes/{corpo['id']}")


def test_post_aceita_codigo_em_minusculas(cliente):
    resposta = cliente.post('/predicoes/', json={**PEDIDO_BOM, 'moradia': 'a152'})

    assert resposta.status_code == 201
    assert resposta.get_json()['entradas']['moradia'] == 'A152'
    cliente.delete(f"/predicoes/{resposta.get_json()['id']}")


def test_post_sem_corpo_devolve_400(cliente):
    resposta = cliente.post('/predicoes/', data='nao-e-json', content_type='application/json')

    assert resposta.status_code == 400


def test_post_com_campo_ausente_devolve_400(cliente):
    pedido = {chave: valor for chave, valor in PEDIDO_BOM.items() if chave != 'idade'}
    resposta = cliente.post('/predicoes/', json=pedido)

    assert resposta.status_code == 400
    assert 'idade' in resposta.get_json()['erro']


@pytest.mark.parametrize('campo_sensivel', ['estado_civil_sexo', 'trabalhador_estrangeiro', 'telefone'])
def test_post_recusa_atributos_removidos_por_privacidade(cliente, campo_sensivel):
    """O sistema não aceita receber os dados que decidiu não tratar."""
    resposta = cliente.post('/predicoes/', json={**PEDIDO_BOM, campo_sensivel: 'A93'})

    assert resposta.status_code == 400
    assert campo_sensivel in resposta.get_json()['erro']


@pytest.mark.parametrize('campo, valor', [
    ('idade', 18),               # abaixo da faixa vista no treino
    ('duracao_meses', 73),       # acima da faixa
    ('valor_credito', 'mil'),    # texto
    ('dependentes', 1.5),        # não inteiro
    ('idade', True),             # booleano disfarçado de inteiro
    ('finalidade', 'A47'),       # código que o modelo nunca viu
    ('moradia', 'A999'),         # código inexistente
])
def test_post_recusa_valor_invalido(cliente, campo, valor):
    resposta = cliente.post('/predicoes/', json={**PEDIDO_BOM, campo: valor})

    assert resposta.status_code == 400
    assert campo in resposta.get_json()['erro']


# ── Predições: GET e DELETE ──────────────────────────────────────────────────

def test_get_lista_da_mais_recente_para_a_mais_antiga(cliente):
    ids = [cliente.post('/predicoes/', json=PEDIDO_BOM).get_json()['id'] for _ in range(3)]

    itens = cliente.get('/predicoes/?por_pagina=3').get_json()['itens']

    assert [item['id'] for item in itens] == sorted(ids, reverse=True)
    assert itens[0]['entradas'] == PEDIDO_BOM

    for identificador in ids:
        cliente.delete(f'/predicoes/{identificador}')


def test_get_filtra_por_resultado(cliente):
    id_mau = cliente.post('/predicoes/', json=PEDIDO_MAU).get_json()['id']
    id_bom = cliente.post('/predicoes/', json=PEDIDO_BOM).get_json()['id']

    itens = cliente.get('/predicoes/?resultado=mau').get_json()['itens']

    assert {item['resultado'] for item in itens} == {'MAU'}
    assert id_mau in {item['id'] for item in itens}

    for identificador in (id_mau, id_bom):
        cliente.delete(f'/predicoes/{identificador}')


def test_get_recusa_filtro_invalido(cliente):
    assert cliente.get('/predicoes/?resultado=TALVEZ').status_code == 400
    assert cliente.get('/predicoes/?pagina=um').status_code == 400


def test_get_paginacao(cliente):
    ids = [cliente.post('/predicoes/', json=PEDIDO_BOM).get_json()['id'] for _ in range(3)]

    corpo = cliente.get('/predicoes/?por_pagina=2&pagina=2').get_json()

    assert corpo['paginacao']['por_pagina'] == 2
    assert corpo['paginacao']['total_paginas'] == (corpo['paginacao']['total'] + 1) // 2

    for identificador in ids:
        cliente.delete(f'/predicoes/{identificador}')


def test_get_detalha_uma_predicao(cliente, id_predicao):
    resposta = cliente.get(f'/predicoes/{id_predicao}')

    assert resposta.status_code == 200
    assert resposta.get_json()['id'] == id_predicao
    assert resposta.get_json()['rotulo'] in ('bom pagador', 'mau pagador')


def test_get_predicao_inexistente_devolve_404(cliente):
    assert cliente.get('/predicoes/999999').status_code == 404


def test_delete_remove_do_historico(cliente):
    identificador = cliente.post('/predicoes/', json=PEDIDO_BOM).get_json()['id']

    assert cliente.delete(f'/predicoes/{identificador}').status_code == 200
    assert cliente.get(f'/predicoes/{identificador}').status_code == 404
    assert cliente.delete(f'/predicoes/{identificador}').status_code == 404
