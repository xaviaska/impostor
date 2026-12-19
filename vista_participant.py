"""Pantalla que veu un participant quan obre el seu enllaç privat (?t=...).

1a obertura: tria un PIN de 4 xifres i veu el resultat.
Següents:    cal el PIN. Si l'oblida, l'organitzador el pot consultar o esborrar.
"""
import hmac
import time

import streamlit as st

from config import clau_enllacos, magatzem
from enllacos import desxifra_pin, id_enllac, llegeix_token, xifra_pin


def _pin_valid(pin: str) -> bool:
    return len(pin) == 4 and pin.isdigit()


def mostra(token: str) -> None:
    clau = clau_enllacos()
    dades = llegeix_token(clau, token) if clau else None
    if not dades or "d" not in dades:
        st.error("Aquest enllaç no és vàlid. Demana'n un de nou a l'organitzador.")
        return

    nom, id_enl = dades["d"], id_enllac(dades["i"], dades["d"])
    clau_sessio = f"autenticat_{id_enl}"
    st.title(f"🎁 {dades['s']}")

    # Ja ha posat el PIN bé en aquesta sessió: mostrem el resultat.
    if st.session_state.get(clau_sessio):
        st.markdown(f"Hola **{nom}**! Has de fer un regal a:")
        st.markdown(f"# {dades['a']}")
        st.caption("No ho comparteixis amb ningú 🤫")
        return

    st.markdown(f"Aquest enllaç és per a **{nom}**. Si no ets {nom}, tanca'l.")
    pin_desat = magatzem().pin_xifrat(id_enl)

    if pin_desat is None:
        # Primera obertura: el participant tria el seu PIN.
        st.info("És la primera vegada que s'obre aquest enllaç. Tria un **PIN de 4 xifres**: "
                "el necessitaràs per tornar a veure el resultat.")
        with st.form("nou_pin"):
            pin = st.text_input("PIN (4 xifres)", type="password", max_chars=4)
            pin2 = st.text_input("Repeteix el PIN", type="password", max_chars=4)
            enviat = st.form_submit_button("Desa el PIN i mostra'm el resultat", type="primary")
        if enviat:
            if not _pin_valid(pin):
                st.error("El PIN ha de tenir exactament 4 xifres.")
            elif pin != pin2:
                st.error("Els dos PIN no coincideixen.")
            elif magatzem().fixa_pin(id_enl, xifra_pin(clau, pin)):
                st.session_state[clau_sessio] = True
                st.rerun()
            else:
                st.error("Algú acaba de posar un PIN a aquest enllaç. Avisa l'organitzador.")
    else:
        # Ja té PIN: cal introduir-lo.
        with st.form("entra_pin"):
            pin = st.text_input("Introdueix el teu PIN", type="password", max_chars=4)
            enviat = st.form_submit_button("Mostra'm el resultat", type="primary")
        if enviat:
            correcte = desxifra_pin(clau, pin_desat)
            if correcte and hmac.compare_digest(pin, correcte):
                st.session_state[clau_sessio] = True
                st.rerun()
            else:
                time.sleep(1)  # frena qui provi PINs a l'atzar
                st.error("PIN incorrecte.")
        st.caption("Has oblidat el PIN? Demana a l'organitzador que te'l recuperi.")
        st.caption("⚠️ Si és la primera vegada que obres aquest enllaç i ja et demana PIN, "
                   "algú l'ha obert abans que tu: avisa l'organitzador.")
