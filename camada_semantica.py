"""Camada de contexto, geração Text-to-SQL e execução local somente-leitura.

Fonte dos dados: função existente `load_base()` do projeto T28 (Supabase).
Nenhum registro do Data Warehouse é enviado ao modelo; somente esquema e pergunta.
"""
from __future__ import annotations

import re
import sqlite3
import time
from pathlib import Path

import pandas as pd
import yaml

TABELA = 'dw_europa'


def montar_esquema(df: pd.DataFrame) -> str:
    """Descreve as colunas disponíveis para a IA, sem compartilhar linhas reais."""
    caminho = Path(__file__).resolve().parent / 'schema.yaml'
    definicoes = yaml.safe_load(caminho.read_text(encoding='utf-8')) or {}
    descricoes = definicoes.get('colunas', {})
    linhas = [f'Tabela disponível: {TABELA}', 'Colunas (nome | tipo | significado):']
    for coluna, dtype in df.dtypes.items():
        detalhes = descricoes.get(coluna, {})
        descricao = detalhes.get('descricao', 'Coluna do Data Warehouse')
        linhas.append(f'- {coluna} | {dtype} | {descricao}')
    linhas.append('Regras semânticas:')
    linhas.extend(f'- {regra}' for regra in definicoes.get('regras', []))
    return '\n'.join(linhas)


def gerar_sql(pergunta: str, esquema: str, api_key: str, modelo='gemini-3.5-flash-lite') -> str:
    """Traduz uma pergunta para SQL com fallback limitado para indisponibilidade 503.

    Usa apenas o esquema e a pergunta, não os registros do banco de dados.
    O parâmetro `modelo` continua disponível para configurar um modelo principal.
    """
    from openai import OpenAI, APIStatusError

    if not pergunta.strip():
        raise ValueError('Informe uma pergunta antes de gerar SQL.')
    if not api_key:
        raise ValueError('Configure GEMINI_API_KEY nos segredos do Streamlit.')

    instrucoes = f"""Você é um tradutor de perguntas sobre vendas para consultas SQL SQLite.
Gere uma única consulta SELECT ou WITH ... SELECT sobre a tabela {TABELA}.
Retorne APENAS SQL; sem Markdown, sem justificativas, sem comentários e sem blocos de código.
Use SOMENTE as colunas fornecidas. Não invente tabelas ou colunas.
Use SUM(venda) para faturamento/receita/vendas totais, SUM(lucro) para lucro total,
SUM(quantidade) para unidades vendidas. Evite SELECT *.
Em perguntas por mês, use strftime('%Y-%m', data) como período.
Para rankings, ordene e limite a 10 resultados, salvo quando o usuário pedir outro limite.
Não use CREATE, UPDATE, DELETE, DROP, PRAGMA, ATTACH, leitura de arquivos ou extensões.

{esquema}"""

    # Desliga o retry automático do SDK: controlamos as tentativas para não
    # multiplicar chamadas nem deixar o Streamlit aparentemente travado.
    cliente = OpenAI(
        api_key=api_key,
        base_url='https://generativelanguage.googleapis.com/v1beta/openai/',
        timeout=35.0,
        max_retries=0,
    )
    modelos = list(dict.fromkeys([modelo, 'gemini-3.8-flash']))
    ultimo_erro = None

    for nome_modelo in modelos:
        for tentativa in range(2):
            try:
                resposta = cliente.chat.completions.create(
                    model=nome_modelo,
                    messages=[
                        {'role': 'system', 'content': instrucoes},
                        {'role': 'user', 'content': pergunta},
                    ],
                )
                sql = (resposta.choices[0].message.content or '').strip()
                if not sql:
                    raise ValueError('O modelo não retornou uma consulta SQL.')
                sql = re.sub(r'^```(?:sql)?\s*', '', sql, flags=re.I).strip()
                sql = re.sub(r'\s*```$', '', sql).strip()
                return sql
            except APIStatusError as exc:
                ultimo_erro = exc
                if exc.status_code == 503:
                    # Apenas uma repetição curta por modelo, sem tentativas infinitas.
                    if tentativa == 0:
                        time.sleep(2)
                    continue
                if exc.status_code == 404:
                    # Modelo indisponível para esse projeto: tenta outro modelo.
                    break
                # 401/403 (permissão), 429 (cota), etc. precisam de diagnóstico próprio.
                raise

    raise RuntimeError(
        'Os modelos Gemini tentados retornaram indisponibilidade (503) ou não estão '
        'acessíveis (404). A geração automática depende do serviço do Google. '
        'Não é necessário alterar o banco nem criar outra chave. '
        'Teste novamente mais tarde ou use uma IA local.'
    ) from ultimo_erro


_FUNCOES_PERMITIDAS = {
    'avg', 'sum', 'total', 'count', 'min', 'max', 'round', 'abs',
    'coalesce', 'ifnull', 'nullif', 'lower', 'upper', 'length',
    'trim', 'ltrim', 'rtrim', 'substr', 'substring', 'replace',
    'strftime', 'date', 'datetime', 'time', 'julianday',
    'printf', 'like', 'glob', 'instr', 'group_concat',
}


def executar_sql(df: pd.DataFrame, sql: str, limite=200, timeout_segundos=5) -> pd.DataFrame:
    """Executa somente consultas de leitura em uma cópia temporária SQLite.

    Segurança: base em memória, validação inicial, authorizer do SQLite e limite
    de tempo/linhas. Não concede ao SQL gerado uma conexão com o Supabase.
    """
    sql = sql.strip().rstrip(';').strip()
    # Sem aceitar instruções múltiplas nem comentários à frente do SELECT.
    if not re.match(r'^(?:SELECT|WITH)\b', sql, flags=re.I):
        raise ValueError('A consulta deve começar com SELECT ou WITH.')
    if ';' in sql:
        raise ValueError('São permitidas apenas consultas SQL únicas.')

    limite = max(1, min(int(limite), 1000))
    conexao = sqlite3.connect(':memory:')
    try:
        # Inserção dos dados já carregados da nuvem, antes de bloquear escrita.
        df.to_sql(TABELA, conexao, if_exists='replace', index=False)
        conexao.commit()
        inicio = time.monotonic()

        acoes = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION}
        if hasattr(sqlite3, 'SQLITE_RECURSIVE'):
            acoes.add(sqlite3.SQLITE_RECURSIVE)

        def autorizar(acao, arg1, arg2, banco, origem):
            if acao not in acoes:
                return sqlite3.SQLITE_DENY
            if acao == sqlite3.SQLITE_READ and str(arg1).lower() != TABELA:
                return sqlite3.SQLITE_DENY
            if acao == sqlite3.SQLITE_FUNCTION and str(arg2).lower() not in _FUNCOES_PERMITIDAS:
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        conexao.set_authorizer(autorizar)
        conexao.set_progress_handler(
            lambda: 1 if time.monotonic() - inicio > timeout_segundos else 0,
            1000,
        )
        consulta_limitada = f'SELECT * FROM ({sql}) AS resposta LIMIT {limite}'
        return pd.read_sql_query(consulta_limitada, conexao)
    except sqlite3.DatabaseError as exc:
        raise ValueError(f'Consulta não executada: {exc}') from exc
    finally:
        conexao.close()
