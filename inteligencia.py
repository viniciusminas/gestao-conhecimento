"""Aulas 15–17: Text-to-SQL — Gestão do Conhecimento / T28."""
import os
from dotenv import load_dotenv
import pandas as pd
import plotly.express as px
import streamlit as st

from function import load_base
from camada_semantica import montar_esquema, gerar_sql, executar_sql

load_dotenv()

# Integra-se à mesma fonte cloud das aulas anteriores.
st.session_state['dw'], st.session_state['dims'], st.session_state['meds'] = load_base()
dados = st.session_state['dw']

with st.container(horizontal=True):
    st.badge('AI for SQL/DB', icon=':material/database:', color='orange')
    st.badge('Chat with Data · Gemini Text-to-SQL', icon=':material/chat:', color='green')

st.subheader('Pergunte ao seu Data Warehouse')
st.caption('Faça uma pergunta em português; o Gemini gera SQL para revisão e execução local.')

with st.expander('Dicionário de dados e regras semânticas'):
    st.code(montar_esquema(dados), language='text')

st.markdown('**Exemplos de perguntas**')
st.caption('Qual o faturamento por segmento?  ·  Quais as 10 cidades com maior lucro?  ·  Como evoluíram as vendas por mês?')

pergunta = st.text_input(
    'Sua pergunta',
    placeholder='Ex.: Qual o faturamento total por segmento?',
    key='pergunta_text_sql',
)

api_key = os.getenv('GEMINI_API_KEY') or st.secrets.get('GEMINI_API_KEY', '')

col_gerar, col_exemplo = st.columns([2, 1])
if col_gerar.button('Gerar SQL com Gemini', type='primary', use_container_width=True):
    if not api_key:
        st.error('Configure GEMINI_API_KEY no .streamlit/secrets.toml para gerar SQL com o Gemini.')
    elif not pergunta.strip():
        st.warning('Digite uma pergunta primeiro.')
    else:
        try:
            with st.spinner('Traduzindo a pergunta para SQL...'):
                st.session_state['sql_text_sql'] = gerar_sql(
                    pergunta, montar_esquema(dados), api_key
                )
            st.session_state.pop('resultado_text_sql', None)
        except Exception as exc:
            st.error(f'Não foi possível gerar o SQL: {exc}')

if col_exemplo.button('Carregar SQL de teste', use_container_width=True):
    st.session_state['sql_text_sql'] = (
        'SELECT segmento, ROUND(SUM(venda), 2) AS faturamento '
        'FROM dw_europa GROUP BY segmento ORDER BY faturamento DESC'
    )
    st.session_state.pop('resultado_text_sql', None)

st.divider()
sql = st.text_area(
    'SQL gerado (revise antes da execução)',
    value=st.session_state.get('sql_text_sql', ''),
    height=170,
    help='Esta consulta será executada sobre uma cópia em memória; somente leitura.',
)

if st.button('Executar consulta SQL', disabled=not sql.strip()):
    try:
        with st.spinner('Validando e consultando os dados...'):
            st.session_state['resultado_text_sql'] = executar_sql(dados, sql)
            st.session_state['sql_executado_text_sql'] = sql
    except Exception as exc:
        st.session_state.pop('resultado_text_sql', None)
        st.error(str(exc))

if 'resultado_text_sql' in st.session_state:
    resultado = st.session_state['resultado_text_sql']
    st.success(f'Consulta executada: {len(resultado)} linha(s) retornada(s).')
    tab_dados, tab_grafico, tab_sql = st.tabs(['Resultado', 'Visualização', 'SQL auditável'])

    with tab_dados:
        if resultado.empty:
            st.info('A consulta não encontrou registros.')
        elif resultado.shape == (1, 1) and pd.api.types.is_numeric_dtype(resultado.iloc[:, 0]):
            st.metric(resultado.columns[0], f'{resultado.iloc[0, 0]:,.2f}')
        else:
            st.dataframe(resultado, use_container_width=True, hide_index=True)
        st.download_button(
            'Exportar resultado em CSV',
            resultado.to_csv(index=False).encode('utf-8-sig'),
            'resultado_text_to_sql.csv',
            'text/csv',
        )

    with tab_grafico:
        colunas_num = list(resultado.select_dtypes(include='number').columns)
        colunas_outros = [c for c in resultado.columns if c not in colunas_num]
        if resultado.empty or not colunas_num or not colunas_outros:
            st.info('O resultado precisa ter uma dimensão e uma medida para gerar o gráfico.')
        else:
            eixo_x = st.selectbox('Dimensão', colunas_outros)
            eixo_y = st.selectbox('Medida', colunas_num)
            tipo = st.radio('Tipo de gráfico', ['Barras', 'Linha', 'Setores'], horizontal=True)
            if tipo == 'Barras':
                grafico = px.bar(resultado, x=eixo_x, y=eixo_y, text_auto=True)
            elif tipo == 'Linha':
                grafico = px.line(resultado, x=eixo_x, y=eixo_y, markers=True)
            else:
                grafico = px.pie(resultado, names=eixo_x, values=eixo_y)
            st.plotly_chart(grafico, use_container_width=True)

    with tab_sql:
        st.code(st.session_state.get('sql_executado_text_sql', ''), language='sql')
        st.caption('SQL validado e executado sobre dados carregados do Supabase em ambiente SQLite local de leitura.')

st.caption('A IA recebe somente nomes, tipos e descrições das colunas — não os registros do Data Warehouse.')
