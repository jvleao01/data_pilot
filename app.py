"""Data Pilot. Rode com: streamlit run app.py"""

import streamlit as st

st.set_page_config(page_title="Data Pilot", page_icon=":material/rocket_launch:", layout="wide")

pagina = st.navigation(
    [
        st.Page("paginas/painel.py", title="Painel", icon=":material/dashboard:", default=True),
        st.Page("paginas/conversa.py", title="Conversa", icon=":material/forum:"),
    ],
    position="top",
)
pagina.run()
