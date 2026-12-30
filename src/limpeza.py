"""Etapa 1: transforma data/sales.csv em data/sales_limpo.csv."""

from pathlib import Path

import pandas as pd

PASTA_DADOS = Path(__file__).resolve().parent.parent / "data"
ARQUIVO_BRUTO = PASTA_DADOS / "sales.csv"
ARQUIVO_LIMPO = PASTA_DADOS / "sales_limpo.csv"

STATUS_VALIDOS = ["concluido", "cancelado"]


def limpar(bruto: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Devolve os dados limpos e um resumo do que foi removido."""
    df = bruto.copy()

    # "CONCLUIDO", "Concluido" e "concluido" precisam virar um status só.
    df["status"] = df["status"].str.strip().str.lower()

    # errors="coerce" troca valores impossíveis de converter por vazio,
    # em vez de interromper o programa.
    df["data"] = pd.to_datetime(df["data"], format="%Y-%m-%d", errors="coerce")
    for coluna in ["quantidade", "preco_unitario"]:
        df[coluna] = pd.to_numeric(df[coluna], errors="coerce")

    validas = (
        df[["pedido_id", "data", "quantidade", "preco_unitario"]].notna().all(axis=1)
        & df["status"].isin(STATUS_VALIDOS)
    )
    invalidas = int((~validas).sum())
    df = df[validas]

    # Cada linha é um pedido, então um pedido_id repetido contaria a venda duas vezes.
    antes = len(df)
    df = df.drop_duplicates(subset="pedido_id")
    duplicadas = antes - len(df)

    df["receita"] = (df["quantidade"] * df["preco_unitario"]).round(2)

    resumo = {
        "linhas_lidas": len(bruto),
        "linhas_invalidas": invalidas,
        "duplicadas": duplicadas,
        "linhas_finais": len(df),
    }
    return df.reset_index(drop=True), resumo


def salvar(df: pd.DataFrame, caminho: Path = ARQUIVO_LIMPO) -> None:
    """Salva no padrão brasileiro: ; entre colunas e vírgula nos decimais."""
    # utf-8-sig faz o Excel reconhecer os acentos.
    df.to_csv(caminho, sep=";", decimal=",", index=False, encoding="utf-8-sig")


def carregar(caminho: Path = ARQUIVO_LIMPO) -> pd.DataFrame:
    """Lê o arquivo limpo com as mesmas regras usadas para salvar."""
    return pd.read_csv(
        caminho, sep=";", decimal=",", parse_dates=["data"], encoding="utf-8-sig"
    )


def main() -> None:
    limpo, resumo = limpar(pd.read_csv(ARQUIVO_BRUTO))
    salvar(limpo)
    for nome, valor in resumo.items():
        print(f"{nome}: {valor}")
    print(limpo["status"].value_counts().to_string())
    print(f"Arquivo salvo em: {ARQUIVO_LIMPO}")


if __name__ == "__main__":
    main()
