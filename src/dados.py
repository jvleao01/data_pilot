"""Carrega os dados uma vez só e os compartilha entre as páginas."""

import pandas as pd
import streamlit as st

from src import limpeza


@st.cache_data
def carregar_dados() -> pd.DataFrame:
    # Quem acabou de clonar o projeto ainda não tem o arquivo limpo.
    if not limpeza.ARQUIVO_LIMPO.exists():
        limpeza.main()
    return limpeza.carregar()
