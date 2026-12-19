"""Mode 2: amic invisible."""
import secrets

import streamlit as st

from comu import desa_noms, entrada_noms, error_noms, flux_revelacio, reinicia_revelacio
from config import clau_enllacos, magatzem, url_base
from enllacos import crea_token, id_enllac, url_organitzador, url_participant
from sorteig import sorteig_amic_invisible
from vista_organitzador import mostra_panell

P = "ai"  # prefix de les claus de session_state d'aquest mode
MODE_MOBIL = "Passant-nos el mòbil"
MODE_ENLLACOS = "Enllaços privats (WhatsApp)"


def nou_sorteig(noms: list[str], mode: str, nom_sorteig: str) -> None:
    ss = st.session_state
    assignacio = sorteig_amic_invisible(noms)
    ss[f"{P}_assignacio"] = assignacio
    ss[f"{P}_noms"] = noms
    ss[f"{P}_mode"] = mode
    ss[f"{P}_nom_sorteig_desat"] = nom_sorteig
    if mode == MODE_ENLLACOS:
        id_sorteig = secrets.token_hex(8)
        clau, base = clau_enllacos(), url_base()
        participants = [
            (id_enllac(id_sorteig, nom),
             nom,
             url_participant(base, crea_token(clau, {"s": nom_sorteig, "i": id_sorteig, "d": nom, "a": a})))
            for nom, a in assignacio.items()
        ]
        # A la base de dades només van els noms i els enllaços (xifrats), mai qui regala a qui.
        magatzem().desa_sorteig(id_sorteig, nom_sorteig, participants)
        ss[f"{P}_id"] = id_sorteig
        ss[f"{P}_enllac_org"] = url_organitzador(base, crea_token(clau, {"r": "org", "i": id_sorteig}))
    desa_noms(P, noms)
    reinicia_revelacio(P)
    ss[f"{P}_fase"] = "revelacio"


def torna_a_config() -> None:
    st.session_state[f"{P}_fase"] = "config"


def mostra_enllacos() -> None:
    """Just després del sorteig: panell de l'organitzador."""
    ss = st.session_state
    st.success("Sorteig fet. Envia a cada persona el seu enllaç, i guarda't l'enllaç d'organitzador.")
    mostra_panell(ss[f"{P}_id"], ss[f"{P}_enllac_org"])
    st.button("Nou sorteig", on_click=torna_a_config)


st.title("🎁 Amic invisible")
fase = st.session_state.get(f"{P}_fase", "config")

if fase == "config":
    nom_sorteig = st.text_input(
        "Nom del sorteig", value=st.session_state.get(f"{P}_nom_sorteig_desat", "Amic invisible")
    ).strip() or "Amic invisible"
    noms = entrada_noms(P, "Participant", "participants")
    mode = st.radio("Com es reparteix?", [MODE_MOBIL, MODE_ENLLACOS], horizontal=True)
    if mode == MODE_ENLLACOS and not clau_enllacos():
        st.warning("Falta la clau `clau_enllacos` als secrets. Mira el README.")

    if st.button("Fes el sorteig", type="primary"):
        error = error_noms(noms)
        if error:
            st.error(error)
        elif mode == MODE_ENLLACOS and not clau_enllacos():
            st.error("No es poden crear enllaços sense la clau secreta.")
        else:
            nou_sorteig(noms, mode, nom_sorteig)
            st.rerun()

elif st.session_state[f"{P}_mode"] == MODE_ENLLACOS:
    mostra_enllacos()

else:
    ss = st.session_state
    assignacio = ss[f"{P}_assignacio"]

    def mostra_receptor(nom: str) -> None:
        st.success("Has de fer un regal a:")
        st.markdown(f"# {assignacio[nom]}")

    acabat = flux_revelacio(P, ss[f"{P}_noms"], mostra_receptor)

    if acabat:
        st.success("Tothom ja sap a qui ha de regalar. 🎉")
        st.button("Nou sorteig", on_click=torna_a_config, type="primary")
    else:
        st.sidebar.button("Cancel·lar sorteig", on_click=torna_a_config)
