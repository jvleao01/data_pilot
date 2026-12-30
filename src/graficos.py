"""Gráficos do painel. Recebem tabelas prontas de src/metricas.py, sem calcular métricas."""

import pandas as pd
import plotly.graph_objects as go

from src.formato import mes_curto, reais

COR = "#7c5cff"
COR_DESTAQUE = "#22d3ee"
GRADE = "#232c45"
ALTURA = 340


def _cores(valores: pd.Series) -> list[str]:
    """Destaca a maior barra."""
    maior = valores.max()
    return [COR_DESTAQUE if v == maior and v > 0 else COR for v in valores]


def _estilo(figura: go.Figure) -> go.Figure:
    figura.update_layout(
        height=ALTURA,
        margin=dict(l=0, r=0, t=10, b=0),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        separators=",.",
        bargap=0.35,
        showlegend=False,
        barcornerradius=4,
        # Sem zoom por arraste: no celular, ele atrapalha a rolagem da página.
        dragmode=False,
    )
    return figura


def receita_mensal(tabela: pd.DataFrame) -> go.Figure:
    figura = go.Figure(
        go.Bar(
            x=[mes_curto(m) for m in tabela["mes"]],
            y=tabela["receita"],
            marker_color=_cores(tabela["receita"]),
            customdata=[reais(v) for v in tabela["receita"]],
            hovertemplate="%{x}<br><b>%{customdata}</b><extra></extra>",
        )
    )
    # type="category" impede o Plotly de tentar interpretar "mar/25" como data.
    figura.update_xaxes(type="category")
    figura.update_yaxes(tickprefix="R$ ", tickformat=",.0f", nticks=6, gridcolor=GRADE, rangemode="tozero")
    return _estilo(figura)


def cidades(tabela: pd.DataFrame) -> go.Figure:
    valores = [reais(v) for v in tabela["receita"]]
    figura = go.Figure(
        go.Bar(
            x=tabela["receita"],
            y=tabela["cidade"],
            orientation="h",
            marker_color=_cores(tabela["receita"]),
            text=valores,
            textposition="outside",
            cliponaxis=False,
            customdata=tabela["pedidos"],
            hovertemplate="%{y}<br><b>%{text}</b><br>%{customdata} pedidos<extra></extra>",
        )
    )
    # O valor já está escrito em cada barra, então o eixo de baixo é dispensável.
    # A folga à direita garante que o texto caiba também em telas estreitas.
    maior = tabela["receita"].max() if len(tabela) else 1
    figura.update_xaxes(visible=False, range=[0, maior * 1.45])
    figura.update_yaxes(autorange="reversed", ticksuffix="  ")
    return _estilo(figura)
