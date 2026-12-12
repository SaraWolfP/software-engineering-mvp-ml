"""
test_modelo.py
Teste de desempenho do modelo de machine learning — a barreira de implantação.

O modelo é carregado exatamente como em produção (mesma função, mesma
verificação de SHA-256) e avaliado nos 200 clientes do conjunto de teste
exportado pelo notebook. Esses clientes nunca participaram do treino nem da
escolha de hiperparâmetros, então a nota aqui é uma estimativa honesta do
desempenho em clientes novos.

Se qualquer métrica ficar abaixo do mínimo, o teste falha. E como o Dockerfile
da API executa este arquivo durante o build, um modelo reprovado não gera
imagem: ele não tem como ser implantado.

Para validar um modelo candidato antes de substituir o atual, aponte para a
pasta dele (com o .pkl, os metadados e o dados_teste.csv):

    MODELO_DIR=/caminho/do/candidato python -m pytest testes/test_modelo.py -v

Execução padrão:
    python -m pytest testes/test_modelo.py -v
"""

import os
import sys

import pandas as pd
import pytest
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, recall_score

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from servicos.atributos import ATRIBUTOS_CATEGORICOS, NOMES_ATRIBUTOS  # noqa: E402
from servicos.preditor import (  # noqa: E402
    ARQUIVO_DADOS_TESTE,
    ARQUIVO_MODELO,
    MODELO_DIR,
    ErroModelo,
    carrega_modelo,
)

# ── Requisitos de desempenho ────────────────────────────────────────────────
#
# A classe positiva é o MAU pagador. Cada limite tem uma razão de ser:

#: Acertar ao menos 70% dos clientes. É o que se obtém aprovando todo mundo,
#: então um modelo abaixo disso é pior do que não ter modelo.
ACURACIA_MINIMA = 0.70

#: Encontrar ao menos 70% dos maus pagadores. Deixar um mau pagador passar é
#: o erro mais caro do problema (custo 5 na matriz da UCI).
RECALL_MINIMO = 0.70

#: Equilíbrio entre encontrar maus pagadores e não recusar bons. Impede que o
#: recall seja "comprado" recusando quase todo mundo.
F1_MINIMO = 0.60

#: Custo médio por cliente na matriz de custo da UCI (FN = 5, FP = 1). Recusar
#: todo mundo custa 0,70; o modelo precisa sair mais barato que isso.
CUSTO_MEDIO_MAXIMO = 0.70
CUSTO_FALSO_NEGATIVO = 5
CUSTO_FALSO_POSITIVO = 1

COLUNA_ALVO = 'risco_credito'


@pytest.fixture(scope='module')
def modelo():
    """Carrega o modelo pelo mesmo caminho usado pela API em produção."""
    pipeline, _metadados = carrega_modelo(MODELO_DIR)
    return pipeline


@pytest.fixture(scope='module')
def dados_teste():
    """Conjunto de teste exportado pelo notebook: atributos e classe real."""
    dados = pd.read_csv(MODELO_DIR / ARQUIVO_DADOS_TESTE)
    return dados[NOMES_ATRIBUTOS], dados[COLUNA_ALVO]


@pytest.fixture(scope='module')
def predicoes(modelo, dados_teste):
    """Classe real e classe prevista para cada cliente do conjunto de teste."""
    X, y_real = dados_teste
    return y_real, modelo.predict(X)


# ── Integridade ──────────────────────────────────────────────────────────────

def test_modelo_carrega_com_hash_conferido(modelo):
    """O arquivo carregado é o mesmo registrado nos metadados."""
    assert hasattr(modelo, 'predict')


def test_modelo_adulterado_e_recusado(tmp_path):
    """
    Um .pkl alterado não pode ser desserializado.

    Copia o modelo para uma pasta temporária, acrescenta um byte e confere que
    a carga é recusada antes do pickle.load.
    """
    for arquivo in MODELO_DIR.iterdir():
        (tmp_path / arquivo.name).write_bytes(arquivo.read_bytes())
    with open(tmp_path / ARQUIVO_MODELO, 'ab') as pkl:
        pkl.write(b'\x00')

    with pytest.raises(ErroModelo, match='SHA-256'):
        carrega_modelo(tmp_path)


def test_conjunto_de_teste_tem_as_duas_classes(dados_teste):
    """Sem as duas classes, recall e F1 não teriam significado."""
    _, y_real = dados_teste
    assert set(y_real.unique()) == {0, 1}


def test_categorias_do_teste_sao_aceitas_pela_api(dados_teste):
    """
    Todo código categórico dos dados de teste é aceito pela validação da API.

    Garante que o catálogo de atributos e o modelo falam a mesma língua.
    """
    X, _ = dados_teste
    for atributo in ATRIBUTOS_CATEGORICOS:
        assert set(X[atributo['nome']]) <= set(atributo['opcoes']), atributo['nome']


# ── Desempenho ───────────────────────────────────────────────────────────────

def test_acuracia_minima(predicoes):
    """O modelo precisa superar a estratégia de aprovar todos (70%)."""
    y_real, y_previsto = predicoes
    acuracia = accuracy_score(y_real, y_previsto)
    assert acuracia >= ACURACIA_MINIMA, f'Acurácia {acuracia:.3f} < {ACURACIA_MINIMA}'


def test_recall_minimo_dos_maus_pagadores(predicoes):
    """O modelo precisa encontrar a maior parte dos maus pagadores."""
    y_real, y_previsto = predicoes
    recall = recall_score(y_real, y_previsto, pos_label=1)
    assert recall >= RECALL_MINIMO, f'Recall {recall:.3f} < {RECALL_MINIMO}'


def test_f1_minimo_dos_maus_pagadores(predicoes):
    """O recall não pode vir às custas de recusar quase todo mundo."""
    y_real, y_previsto = predicoes
    f1 = f1_score(y_real, y_previsto, pos_label=1)
    assert f1 >= F1_MINIMO, f'F1 {f1:.3f} < {F1_MINIMO}'


def test_custo_medio_maximo(predicoes):
    """O modelo precisa custar menos que recusar todos os pedidos (0,70)."""
    y_real, y_previsto = predicoes
    _, falsos_positivos, falsos_negativos, _ = confusion_matrix(
        y_real, y_previsto, labels=[0, 1]
    ).ravel()
    custo = (CUSTO_FALSO_NEGATIVO * falsos_negativos
             + CUSTO_FALSO_POSITIVO * falsos_positivos) / len(y_real)
    assert custo <= CUSTO_MEDIO_MAXIMO, f'Custo médio {custo:.3f} > {CUSTO_MEDIO_MAXIMO}'
