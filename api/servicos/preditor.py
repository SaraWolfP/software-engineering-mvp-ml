"""
preditor.py
Carga do modelo de machine learning e predição.

O modelo é o pipeline exportado pelo notebook (pré-processamento + SVM), servido
de forma embarcada: o arquivo .pkl é lido do disco uma única vez, no boot da API,
e fica em memória. Nenhum treino acontece aqui.

Antes de desserializar o arquivo, o carregador confere o hash SHA-256 contra o
registrado nos metadados. A verificação não é burocracia: `pickle.load` executa
código ao reconstruir os objetos, então carregar um .pkl adulterado equivale a
executar código arbitrário no servidor.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import pickle
from pathlib import Path

import pandas as pd
import sklearn

from servicos.atributos import NOMES_ATRIBUTOS

logger = logging.getLogger(__name__)

#: Pasta com o modelo e seus metadados. Pode ser trocada por variável de
#: ambiente para validar um modelo candidato antes de implantá-lo.
MODELO_DIR = Path(os.getenv('MODELO_DIR', Path(__file__).resolve().parent.parent / 'modelo'))

ARQUIVO_MODELO = 'modelo_credito.pkl'
ARQUIVO_METADADOS = 'metadados_modelo.json'
ARQUIVO_DADOS_TESTE = 'dados_teste.csv'

#: Tradução da classe prevista para o vocabulário da API.
RESULTADOS = {0: 'BOM', 1: 'MAU'}
ROTULOS = {0: 'bom pagador', 1: 'mau pagador'}


class ErroModelo(RuntimeError):
    """O arquivo do modelo está ausente, adulterado ou incompatível."""


def sha256_de(caminho: Path) -> str:
    """Calcula o hash SHA-256 de um arquivo."""
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def carrega_metadados(pasta: Path = MODELO_DIR) -> dict:
    """
    Lê os metadados gerados pelo notebook junto com o modelo.

    Lança:
        ErroModelo: se o arquivo não existir.
    """
    caminho = pasta / ARQUIVO_METADADOS
    if not caminho.exists():
        raise ErroModelo(f'Metadados do modelo não encontrados em {caminho}.')
    return json.loads(caminho.read_text(encoding='utf-8'))


def carrega_modelo(pasta: Path = MODELO_DIR):
    """
    Confere a integridade e a consistência do modelo e o desserializa.

    Três verificações, todas antes do `pickle.load`:
        1. o arquivo existe;
        2. o SHA-256 bate com o registrado nos metadados;
        3. os atributos esperados pelo modelo são os mesmos que a API valida.

    Uma versão do scikit-learn diferente da usada no treino não impede a carga,
    mas é registrada no log: é a causa mais comum de predições inconsistentes.

    Retorna:
        Tupla (pipeline, metadados).

    Lança:
        ErroModelo: se qualquer verificação falhar.
    """
    metadados = carrega_metadados(pasta)
    caminho = pasta / ARQUIVO_MODELO

    if not caminho.exists():
        raise ErroModelo(f'Arquivo do modelo não encontrado em {caminho}.')

    if sha256_de(caminho) != metadados.get('sha256'):
        raise ErroModelo(
            'O hash SHA-256 do modelo não confere com os metadados. '
            'O arquivo pode ter sido adulterado; a carga foi recusada.'
        )

    atributos_modelo = metadados['atributos_numericos'] + metadados['atributos_categoricos']
    if atributos_modelo != NOMES_ATRIBUTOS:
        raise ErroModelo(
            'Os atributos do modelo não coincidem com os validados pela API: '
            f'modelo={atributos_modelo}, API={NOMES_ATRIBUTOS}.'
        )

    versao_treino = metadados.get('versoes', {}).get('scikit_learn')
    if versao_treino != sklearn.__version__:
        logger.warning(
            'Modelo treinado com scikit-learn %s e carregado com %s.',
            versao_treino, sklearn.__version__,
        )

    with open(caminho, 'rb') as arquivo:
        pipeline = pickle.load(arquivo)

    return pipeline, metadados


def prediz(pipeline, entradas: dict) -> dict:
    """
    Classifica um pedido de crédito.

    Argumentos:
        pipeline: modelo carregado por `carrega_modelo`.
        entradas: atributos já validados, com os códigos originais do dataset.

    Retorna:
        Dicionário com a classe numérica, o resultado (BOM | MAU) e o rótulo.
    """
    linha = pd.DataFrame([entradas], columns=NOMES_ATRIBUTOS)
    classe = int(pipeline.predict(linha)[0])
    return {
        'classe': classe,
        'resultado': RESULTADOS[classe],
        'rotulo': ROTULOS[classe],
    }
