"""Configuració llegida de st.secrets (fitxer .streamlit/secrets.toml en local,
o el quadre "Secrets" a Streamlit Cloud)."""
from pathlib import Path

import streamlit as st

from magatzem import Magatzem

ARREL = Path(__file__).resolve().parent


def _secret(nom: str, defecte=None):
    try:
        return st.secrets.get(nom, defecte)
    except Exception:  # no hi ha cap fitxer de secrets
        return defecte


def clau_enllacos() -> str | None:
    return _secret("clau_enllacos")


def url_base() -> str:
    """URL pública de l'app. Si no està configurada, es dedueix de la petició."""
    configurada = _secret("url_base")
    if configurada:
        return configurada
    host = st.context.headers.get("Host", "localhost:8501")
    local = host.startswith(("localhost", "127.", "192.168.", "10."))
    return f"{'http' if local else 'https'}://{host}"


def bd_permanent() -> bool:
    """True si hi ha una base de dades externa (les dades no es perden)."""
    return bool(_secret("url_bd"))


@st.cache_resource
def magatzem() -> Magatzem:
    return Magatzem(_secret("url_bd"), ARREL / "dades" / "sorteigs.sqlite")
