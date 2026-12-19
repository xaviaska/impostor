"""Enllaços privats (lògica pura, sense Streamlit).

El contingut de cada enllaç va xifrat amb una clau secreta del servidor:
sense la clau no es pot llegir ni falsificar.
- Enllaç de participant (?t=...): porta qui regala i a qui.
- Enllaç d'organitzador (?o=...): només porta l'identificador del sorteig.
"""
import json
import urllib.parse

from cryptography.fernet import Fernet, InvalidToken


# ---------- Xifrat ----------

def genera_clau() -> str:
    """Clau nova per posar a secrets.toml."""
    return Fernet.generate_key().decode()


def crea_token(clau: str, dades: dict) -> str:
    """Xifra un diccionari i el retorna com a text apte per a una URL."""
    brut = json.dumps(dades, ensure_ascii=False, separators=(",", ":")).encode()
    # Traiem el farciment "=" perquè cap aplicació talle l'enllaç.
    return Fernet(clau).encrypt(brut).decode().rstrip("=")


def llegeix_token(clau: str, token: str) -> dict | None:
    """Desxifra un token. Retorna None si és invàlid o s'ha manipulat."""
    token = token.strip()
    token += "=" * (-len(token) % 4)  # restaura el farciment
    try:
        return json.loads(Fernet(clau).decrypt(token.encode()))
    except (InvalidToken, ValueError):
        return None


def xifra_pin(clau: str, pin: str) -> str:
    """El PIN es guarda xifrat (no en clar) però es pot recuperar amb la clau."""
    return crea_token(clau, {"p": pin})


def desxifra_pin(clau: str, pin_xifrat: str) -> str | None:
    dades = llegeix_token(clau, pin_xifrat)
    return dades["p"] if dades else None


# ---------- URLs ----------

def url_participant(url_base: str, token: str) -> str:
    return f"{url_base.rstrip('/')}/?t={token}"


def url_organitzador(url_base: str, token: str) -> str:
    return f"{url_base.rstrip('/')}/?o={token}"


def url_whatsapp(text: str) -> str:
    """Obre WhatsApp amb el missatge escrit; només cal triar el contacte."""
    return "https://wa.me/?text=" + urllib.parse.quote(text)


def id_enllac(id_sorteig: str, nom: str) -> str:
    """Identificador estable de l'enllaç d'un participant."""
    return f"{id_sorteig}:{nom}"
