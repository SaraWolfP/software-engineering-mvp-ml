"""
gera_candidato_ruim.py
Gera um modelo candidato propositalmente ruim, para demonstrar que o teste
de desempenho impede sua implantação.

O candidato é um "classificador" que aprova todo mundo: prevê sempre a classe
majoritária (bom pagador). Sua acurácia fica em 70% — o que, sozinho, pareceria
aceitável —, mas ele não encontra nenhum mau pagador.

O script monta uma pasta completa de modelo (pkl, metadados com o hash correto
e o mesmo conjunto de teste do modelo oficial), para que o candidato passe na
verificação de integridade e seja barrado apenas pelo desempenho.

Uso, a partir da pasta api/:
    python scripts/gera_candidato_ruim.py /tmp/candidato
    MODELO_DIR=/tmp/candidato python -m pytest testes/test_modelo.py -v
"""

import hashlib
import json
import pickle
import shutil
import sys
from pathlib import Path

import pandas as pd
from sklearn.dummy import DummyClassifier

PASTA_OFICIAL = Path(__file__).resolve().parent.parent / 'modelo'


def gera_candidato(destino: Path) -> None:
    """Treina o candidato ruim e grava a pasta de modelo em `destino`."""
    destino.mkdir(parents=True, exist_ok=True)

    metadados = json.loads((PASTA_OFICIAL / 'metadados_modelo.json').read_text(encoding='utf-8'))
    dados_teste = pd.read_csv(PASTA_OFICIAL / 'dados_teste.csv')
    atributos = metadados['atributos_numericos'] + metadados['atributos_categoricos']

    candidato = DummyClassifier(strategy='most_frequent')
    candidato.fit(dados_teste[atributos], dados_teste['risco_credito'])

    caminho_modelo = destino / 'modelo_credito.pkl'
    with open(caminho_modelo, 'wb') as arquivo:
        pickle.dump(candidato, arquivo)

    metadados.update({
        'nome': 'Candidato ruim — aprova todos os pedidos',
        'algoritmo': 'Dummy',
        'estimador': 'DummyClassifier',
        'hiperparametros': "strategy='most_frequent'",
        'sha256': hashlib.sha256(caminho_modelo.read_bytes()).hexdigest(),
    })
    (destino / 'metadados_modelo.json').write_text(
        json.dumps(metadados, ensure_ascii=False, indent=2), encoding='utf-8'
    )
    shutil.copy(PASTA_OFICIAL / 'dados_teste.csv', destino / 'dados_teste.csv')

    print(f'Candidato gravado em {destino}')
    print(f'Agora rode: MODELO_DIR={destino} python -m pytest testes/test_modelo.py -v')


if __name__ == '__main__':
    gera_candidato(Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp/candidato'))
