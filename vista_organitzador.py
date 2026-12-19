"""Panell de l'organitzador d'un sorteig amb enllaços.

S'hi arriba just després de fer el sorteig, o més endavant amb l'enllaç
d'organitzador (?o=...). Mai mostra qui regala a qui.
"""
import streamlit as st

from config import bd_permanent, clau_enllacos, magatzem
from enllacos import desxifra_pin, llegeix_token, url_whatsapp


def text_whatsapp(nom: str, nom_sorteig: str, enllac: str) -> str:
    return (f"Hola {nom}! Aquí tens el teu amic invisible de «{nom_sorteig}». "
            f"És només per a tu:\n\n{enllac}")


def mostra_panell(id_sorteig: str, enllac_org: str | None = None) -> None:
    estat = magatzem().estat_sorteig(id_sorteig)
    if estat is None:
        st.error("No s'ha trobat aquest sorteig. Potser es va fer abans de la base de dades permanent.")
        return
    nom_sorteig, participants = estat
    clau = clau_enllacos()

    st.subheader(f"Panell de l'organitzador: {nom_sorteig}")
    st.caption("Aquí no es veu qui regala a qui.")
    if not bd_permanent():
        st.warning("Mode de proves: les dades es guarden en un fitxer local i es poden perdre.")

    if enllac_org:
        with st.container(border=True):
            st.markdown("**🔑 El teu enllaç d'organitzador**")
            st.caption("Guarda'l: et permet tornar a aquest panell, reenviar enllaços i "
                       "recuperar PINs oblidats. **No el comparteixis.**")
            st.link_button("Enviar-me'l per WhatsApp",
                           url_whatsapp(f"Enllaç d'organitzador de «{nom_sorteig}» (no el comparteixis):\n\n{enllac_org}"))
            with st.expander("Copiar l'enllaç d'organitzador"):
                st.code(enllac_org, language=None)

    st.markdown("**Participants**")
    for p in participants:
        te_pin = p["pin_xifrat"] is not None
        with st.container(border=True):
            c1, c2 = st.columns([3, 2])
            estat_txt = "✅ Ja l'ha obert (té PIN)" if te_pin else "⏳ Encara no l'ha obert"
            c1.markdown(f"**{p['nom']}**  \n{estat_txt}")
            c2.link_button("Enviar per WhatsApp", url_whatsapp(text_whatsapp(p["nom"], nom_sorteig, p["enllac"])))
            with st.expander("Copiar l'enllaç"):
                st.code(p["enllac"], language=None)

            if te_pin:
                clau_veure = f"veure_pin_{p['id_enllac']}"
                b1, b2 = st.columns(2)
                if b1.button("👁️ Mostrar PIN", key=f"btn_{clau_veure}"):
                    st.session_state[clau_veure] = not st.session_state.get(clau_veure, False)
                if b2.button("🗑️ Esborrar PIN", key=f"esb_{p['id_enllac']}",
                             help="La propera persona que obri l'enllaç en podrà posar un de nou."):
                    magatzem().esborra_pin(p["id_enllac"])
                    st.session_state.pop(clau_veure, None)
                    st.rerun()
                if st.session_state.get(clau_veure):
                    st.info(f"PIN de {p['nom']}: **{desxifra_pin(clau, p['pin_xifrat'])}**")

    st.button("🔄 Actualitzar estat")  # qualsevol clic torna a executar la pàgina


def mostra_des_d_enllac(token: str) -> None:
    """Entrada per l'enllaç d'organitzador (?o=...)."""
    clau = clau_enllacos()
    dades = llegeix_token(clau, token) if clau else None
    if not dades or dades.get("r") != "org":
        st.error("Aquest enllaç d'organitzador no és vàlid.")
        return
    st.title("🎁 Amic invisible")
    mostra_panell(dades["i"])
