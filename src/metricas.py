"""Etapa 2: uma função por pergunta de negócio.

O painel e o chat usam estas mesmas funções, por isso os números sempre batem.
Todas recebem os dados já limpos por src/limpeza.py.
"""

import pandas as pd


def filtrar_categoria(df: pd.DataFrame, categoria: str | None = None) -> pd.DataFrame:
    """Devolve só uma categoria, ou tudo quando nenhuma é informada."""
    if categoria is None:
        return df
    return df[df["categoria"] == categoria]


def concluidos(df: pd.DataFrame) -> pd.DataFrame:
    """Pedido cancelado não é venda, então fica fora das métricas de venda."""
    return df[df["status"] == "concluido"]


def receita_total(df: pd.DataFrame) -> float:
    return round(float(concluidos(df)["receita"].sum()), 2)


def total_pedidos(df: pd.DataFrame) -> int:
    return len(concluidos(df))


def ticket_medio(df: pd.DataFrame) -> float:
    """Receita dividida pelo número de pedidos concluídos."""
    pedidos = total_pedidos(df)
    if pedidos == 0:
        return 0.0
    return round(receita_total(df) / pedidos, 2)


def clientes_unicos(df: pd.DataFrame) -> int:
    """Clientes diferentes com pelo menos um pedido concluído."""
    return int(concluidos(df)["cliente_id"].nunique())


def taxa_cancelamento(df: pd.DataFrame) -> float:
    """Percentual de cancelados. A única métrica que olha todos os pedidos."""
    if len(df) == 0:
        return 0.0
    cancelados = int((df["status"] == "cancelado").sum())
    return round(cancelados / len(df) * 100, 2)


def receita_por_mes(df: pd.DataFrame) -> pd.DataFrame:
    """Tabela com as colunas mes (AAAA-MM) e receita, em ordem cronológica."""
    if len(df) == 0:
        return pd.DataFrame({"mes": [], "receita": []})

    vendas = concluidos(df)
    por_mes = vendas.groupby(vendas["data"].dt.to_period("M"))["receita"].sum()

    # Mês sem venda aparece com zero, em vez de sumir do gráfico.
    meses = pd.period_range(df["data"].min(), df["data"].max(), freq="M")
    por_mes = por_mes.reindex(meses, fill_value=0.0).round(2)

    return pd.DataFrame({"mes": por_mes.index.astype(str), "receita": por_mes.values})


def cidades_que_mais_vendem(df: pd.DataFrame, quantidade: int = 5) -> pd.DataFrame:
    """Tabela com cidade, receita e pedidos, da maior receita para a menor."""
    return (
        concluidos(df)
        .groupby("cidade", as_index=False)
        .agg(receita=("receita", "sum"), pedidos=("pedido_id", "count"))
        .round({"receita": 2})
        .sort_values(["receita", "cidade"], ascending=[False, True])
        .head(quantidade)
        .reset_index(drop=True)
    )
