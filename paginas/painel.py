"""Página do painel: filtro, cards e gráficos."""

import pandas as pd
import streamlit as st

from src import formato, graficos, metricas
from src.dados import carregar_dados

TODAS = "Todas"
ICONES = {
    TODAS: ":material/apps:",
    "Acessórios": ":material/headphones:",
    "Casa Inteligente": ":material/home_iot_device:",
    "Eletrônicos": ":material/devices:",
    "Móveis": ":material/chair:",
    "Utilidades": ":material/backpack:",
}
SEM_BARRA = {"displayModeBar": False}

df = carregar_dados()

st.title("Painel de vendas", icon=":material/monitoring:")
periodo = [formato.mes_curto(data.strftime("%Y-%m")) for data in (df["data"].min(), df["data"].max())]
with st.container(horizontal=True):
    st.badge(f"{periodo[0]} a {periodo[1]}", icon=":material/calendar_month:", color="violet")
    st.badge(f"{formato.numero(len(df))} pedidos na base", icon=":material/database:", color="blue")

escolha = st.pills(
    "Categoria",
    [TODAS, *sorted(df["categoria"].unique())],
    default=TODAS,
    required=True,
    format_func=lambda c: f"{ICONES.get(c, ':material/category:')} {c}",
    size="large",
    wrap=True,
)
dados = metricas.filtrar_categoria(df, None if escolha == TODAS else escolha)

cards = [
    ("Receita total", formato.reais(metricas.receita_total(dados)), ":green[:material/payments:]"),
    ("Pedidos", formato.numero(metricas.total_pedidos(dados)), ":blue[:material/shopping_cart:]"),
    ("Ticket médio", formato.reais(metricas.ticket_medio(dados)), ":violet[:material/receipt_long:]"),
    ("Clientes únicos", formato.numero(metricas.clientes_unicos(dados)), ":orange[:material/group:]"),
    ("Cancelamento", formato.percentual(metricas.taxa_cancelamento(dados)), ":red[:material/cancel:]"),
]
# A grade diminui o número de colunas sozinha quando a tela é estreita.
with st.grid(5, min_column_width=190):
    for titulo, valor, icone in cards:
        st.metric(f"{icone} {titulo}", valor, border=True)

mensal = metricas.receita_por_mes(dados)
cidades = metricas.cidades_que_mais_vendem(dados)
with st.grid(2, min_column_width=430):
    with st.card("Receita por mês", icon=":material/bar_chart:", caption="Melhor mês em destaque"):
        st.plotly_chart(
            graficos.receita_mensal(mensal), config=SEM_BARRA, alt="Gráfico de barras da receita de cada mês"
        )
    with st.card("Cidades que mais vendem", icon=":material/location_on:", caption="As 5 maiores receitas"):
        st.plotly_chart(
            graficos.cidades(cidades), config=SEM_BARRA, alt="Gráfico de barras das cidades com maior receita"
        )

with st.expander("Ver receita mensal em tabela", icon=":material/table_chart:"):
    st.dataframe(
        pd.DataFrame(
            {
                "Mês": mensal["mes"].map(formato.mes_curto),
                "Receita": mensal["receita"].map(formato.reais),
            }
        ),
        hide_index=True,
    )

st.caption("Receita, pedidos, ticket e clientes consideram só pedidos concluídos.")
