"""Funções da Aula 12 — Análise Preditiva.

Mantidas em módulo próprio para não alterar as aulas anteriores do T28.
"""
import pandas as pd
import streamlit as st
from prophet import Prophet
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestRegressor

def serietemporal(dataframe, dimensao, medida, periodos):
    # Trabalhar com uma cópia evita criar a coluna ds na base global da aplicação.
    dados = dataframe.copy()
    dados['ds'] = pd.to_datetime(dados[st.secrets.rfm[0]], errors='coerce').dt.to_period('M').dt.to_timestamp()
    dados = dados.dropna(subset=['ds', dimensao, medida])
    historico = dados.groupby([dimensao, 'ds'])[medida].sum().reset_index()
    historico = historico.rename(columns={medida: 'y'})
    resultados = []
    for dim in dados[dimensao].unique():
        timeseries = historico[historico[dimensao] == dim].copy()
        if len(timeseries) > 6:
            m = Prophet()
            m.fit(timeseries[['ds', 'y']])
            future = m.make_future_dataframe(periods=periodos, freq='MS')
            forecast = m.predict(future)
            previsto = forecast[['ds', 'yhat', 'yhat_lower', 'yhat_upper']].copy()
            previsto[dimensao] = dim
            previsto = pd.merge(previsto, timeseries[['ds', 'y']], on='ds', how='left')
            resultados.append(previsto)
    if not resultados:
        return pd.DataFrame(columns=[dimensao, 'data', 'historico', 'previsto', 'limite_baixo', 'limite_alto'])
    previsao = pd.concat(resultados, ignore_index=True)
    return previsao.rename(columns={
        'y': 'historico', 'yhat': 'previsto',
        'yhat_lower': 'limite_baixo', 'yhat_upper': 'limite_alto', 'ds': 'data'
    })


def classificacao(dataframe, medida):
    dados = dataframe.copy()
    media = dados[medida].mean()
    dados['acima'] = dados[medida].apply(lambda x: 1 if x > media else 0)
    X_Train = dados[st.secrets.rfm]
    X_Test = dados[st.secrets.rfm]
    y_Train = dados['acima']
    sc_x = StandardScaler()
    X_Train = sc_x.fit_transform(X_Train)
    X_Test = sc_x.transform(X_Test)
    logreg = LogisticRegression(solver='lbfgs', max_iter=500)
    logreg.fit(X_Train, y_Train)
    dados['previsao'] = logreg.predict(X_Test)
    lista_proba = pd.DataFrame(
        logreg.predict_proba(X_Test),
        columns=['prob_abaixo_media', 'prob_acima_media'],
        index=dados.index
    )
    dados = dados.join(lista_proba)
    dados['prob_abaixo_media'] = dados['prob_abaixo_media'] * 100
    dados['prob_acima_media'] = dados['prob_acima_media'] * 100
    return dados


def regressao(dataframe, medida):
    dados = dataframe.copy()
    X_Train = dados[st.secrets.rfm]
    X_Test = dados[st.secrets.rfm]
    y_Train = dados['media']
    rf = RandomForestRegressor(n_estimators=1000, random_state=42)
    rf.fit(X_Train, y_Train)
    dados['media_esperada'] = rf.predict(X_Test)
    dados['diferenca'] = dados['media'] - dados['media_esperada']
    return dados
