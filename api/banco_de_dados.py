"""
banco_de_dados.py
Camada de acesso ao SQLite: conexão, DDL e operações genéricas de persistência.

O caminho do arquivo do banco vem da variável de ambiente DB_PATH, o que permite
apontá-lo para um volume Docker sem alterar o código. O modo WAL e o timeout de
escrita evitam o erro "database is locked" quando há concorrência entre threads.
"""

from __future__ import annotations

import os
import sqlite3

#: Caminho do arquivo do banco. Em container é sobrescrito para /app/dados/.
DB_PATH = os.getenv('DB_PATH', 'banco_de_dados.db')

#: Segundos que uma escrita aguarda antes de desistir com "database is locked".
DB_TIMEOUT = float(os.getenv('DB_TIMEOUT', '10'))


def conecta_db(db_caminho: str | None = None) -> sqlite3.Connection:
    """
    Cria uma conexão com o banco de dados SQLite.

    Argumentos:
        db_caminho: caminho para o arquivo do banco. Se omitido, usa DB_PATH.

    Retorna:
        conn: conexão com chaves estrangeiras, WAL e row_factory ativados.
    """
    caminho = db_caminho or DB_PATH

    diretorio = os.path.dirname(caminho)
    if diretorio:
        os.makedirs(diretorio, exist_ok=True)

    conn = sqlite3.connect(caminho, timeout=DB_TIMEOUT)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.row_factory = sqlite3.Row
    return conn


def cria_tabela(conn: sqlite3.Connection, nome_tabela: str, colunas: list[str]) -> None:
    """
    Cria uma tabela no banco de dados SQLite caso ela ainda não exista.

    Argumentos:
        conn: conexão ativa com o banco de dados.
        nome_tabela: nome da tabela a ser criada.
        colunas: lista de strings com as definições de cada coluna.
    """
    cursor = conn.cursor()
    cursor.execute(f"CREATE TABLE IF NOT EXISTS {nome_tabela} ({', '.join(colunas)})")
    conn.commit()


def insere_dado(conn: sqlite3.Connection, nome_tabela: str, dados: dict) -> int:
    """
    Insere um registro em uma tabela do banco de dados.

    Argumentos:
        conn: conexão ativa com o banco de dados.
        nome_tabela: nome da tabela de destino.
        dados: dicionário com os valores a inserir (chave = nome da coluna).

    Retorna:
        id gerado automaticamente pelo banco para o registro inserido (lastrowid).
    """
    cursor = conn.cursor()
    colunas = ', '.join(dados.keys())
    valores = ', '.join(['?' for _ in dados])
    cursor.execute(
        f"INSERT INTO {nome_tabela} ({colunas}) VALUES ({valores})",
        list(dados.values())
    )
    conn.commit()
    return cursor.lastrowid


def conta_dados(
    conn: sqlite3.Connection,
    nome_tabela: str,
    filtros: dict | None = None,
) -> int:
    """
    Conta quantos registros satisfazem um conjunto de filtros de igualdade.

    Usado pela paginação para calcular o total de páginas sem trazer os
    registros para a memória.

    Argumentos:
        conn: conexão ativa com o banco de dados.
        nome_tabela: nome da tabela de origem.
        filtros: dicionário coluna -> valor. As chaves devem vir de uma
            allowlist definida pelo chamador, nunca diretamente do usuário.

    Retorna:
        Quantidade de registros.
    """
    query = f"SELECT COUNT(*) AS total FROM {nome_tabela}"
    params: list = []

    if filtros:
        condicoes = ' AND '.join(f"{coluna} = ?" for coluna in filtros)
        query += f" WHERE {condicoes}"
        params = list(filtros.values())

    cursor = conn.cursor()
    cursor.execute(query, params)
    return cursor.fetchone()['total']


def busca_paginada(
    conn: sqlite3.Connection,
    nome_tabela: str,
    filtros: dict | None = None,
    ordenar_por: str = 'id',
    ordem: str = 'asc',
    limite: int = 10,
    deslocamento: int = 0,
) -> list:
    """
    Busca registros com filtros de igualdade, ordenação e paginação.

    Atenção de segurança: nome_tabela, as chaves de filtros, ordenar_por e ordem
    são interpolados na string SQL e NÃO podem vir diretamente do usuário. As
    rotas que usam esta função validam esses nomes contra uma allowlist antes
    de chamá-la. Apenas os valores são passados como parâmetros ligados.

    Argumentos:
        conn: conexão ativa com o banco de dados.
        nome_tabela: nome da tabela de origem.
        filtros: dicionário coluna -> valor para o WHERE.
        ordenar_por: coluna de ordenação (já validada pelo chamador).
        ordem: 'asc' ou 'desc' (já validada pelo chamador).
        limite: quantidade máxima de registros.
        deslocamento: quantos registros pular (OFFSET).

    Retorna:
        Lista de registros da página solicitada.
    """
    direcao = 'DESC' if str(ordem).lower() == 'desc' else 'ASC'

    query = f"SELECT * FROM {nome_tabela}"
    params: list = []

    if filtros:
        condicoes = ' AND '.join(f"{coluna} = ?" for coluna in filtros)
        query += f" WHERE {condicoes}"
        params = list(filtros.values())

    query += f" ORDER BY {ordenar_por} {direcao} LIMIT ? OFFSET ?"
    params.extend([limite, deslocamento])

    cursor = conn.cursor()
    cursor.execute(query, params)
    return cursor.fetchall()


def deleta_dados(conn: sqlite3.Connection, nome_tabela: str, coluna: str = 'id', valor=None) -> int:
    """
    Deleta registros de uma tabela filtrados por coluna.

    Por padrão filtra pelo id primário. Para deletar por outra coluna,
    informe coluna e valor explicitamente.

    Argumentos:
        conn: conexão ativa com o banco de dados.
        nome_tabela: nome da tabela de destino.
        coluna: coluna usada no filtro WHERE (padrão: 'id').
        valor: valor comparado na coluna do filtro.

    Retorna:
        Número de registros deletados.

    Exemplo:
        deleta_dados(conn, 'Predicoes', valor=1)
            → deleta a predição com id=1
    """
    cursor = conn.cursor()
    cursor.execute(f"DELETE FROM {nome_tabela} WHERE {coluna} = ?", (valor,))
    conn.commit()
    return cursor.rowcount


def inicializa_db() -> None:
    """
    Inicializa o banco de dados SQLite criando a tabela do sistema.

    Tabela criada:
        Predicoes: histórico das classificações feitas pelo modelo.

    Cada predição guarda os atributos enviados (em JSON), o resultado e o hash
    do modelo que a produziu. O hash permite saber, depois de uma troca de
    modelo, quais registros vieram de qual versão.

    Nenhuma coluna identifica o cliente: não há nome, documento nem contato.
    O histórico serve para auditar o modelo, não para rastrear pessoas.

    É idempotente: pode ser chamada a cada import sem efeito colateral.
    """
    conn = conecta_db()

    cria_tabela(conn, 'Predicoes', [
        'id             INTEGER  PRIMARY KEY AUTOINCREMENT',
        'entradas       TEXT     NOT NULL',
        'classe         INTEGER  NOT NULL CHECK(classe IN (0, 1))',
        'resultado      TEXT     NOT NULL CHECK(resultado IN ("BOM", "MAU"))',
        'modelo_sha256  TEXT     NOT NULL',
        'criada_em      TEXT     NOT NULL',
    ])

    conn.close()
