import streamlit as st
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from yellowbrick.cluster import KElbowVisualizer
from sklearn.decomposition import PCA
from sklearn.neighbors import NearestNeighbors
from pyod.models.knn import KNN
from prophet import Prophet
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestRegressor
import branca.colormap as cm


def deteccao_anomalia(dataframe):
    clf = KNN().fit(dataframe)
    return clf.predict(dataframe)


def rfm(dataframe, dimensao):
    ultima_data = dataframe['data'].max()
    return dataframe.groupby(dimensao).agg(
        {
            'data': lambda date: (ultima_data - date.max()).days * -1,
            'quantidade': lambda quantidade: quantidade.count(),
            'lucro': lambda lucro: lucro.sum(),
            'venda': lambda vendas: vendas.sum()
        }
    ).reset_index()


def numero_cluster(dataframe):
    # Fixar random_state faz centroides e rotulos escolherem o mesmo k.
    model = KMeans(random_state=0, n_init=10)
    visualizer = KElbowVisualizer(
        model,
        k=(4, min(12, len(dataframe))),
        force_model=True
    )
    visualizer.fit(dataframe)
    return visualizer.elbow_value_ if visualizer.elbow_value_ is not None else 4


def clusterizacao(dataframe):
    kmeans = KMeans(
        n_clusters=numero_cluster(dataframe), random_state=0, n_init=10
    ).fit(dataframe)
    return kmeans.labels_


def principalcomponenteanalysis(dataframe):
    pca = PCA(n_components=2).fit(dataframe).transform(dataframe)
    return pca[:, 0], pca[:, 1]


def centroides(dataframe):
    kmeans = KMeans(
        n_clusters=numero_cluster(dataframe), random_state=0, n_init=10
    ).fit(dataframe)
    centroide = pd.DataFrame(kmeans.cluster_centers_).reset_index()
    centroide.columns = ['cluster'] + st.secrets.rfm
    return centroide


def treino_similares(dataframe, numero):
    return NearestNeighbors(n_neighbors=min(numero, len(dataframe))).fit(dataframe)


def cores_cluster(s):
    color = cm.linear.Paired_11.scale(0, 12).to_step(12)(s.cluster)
    return [f'background-color: {color}'] * len(s)
