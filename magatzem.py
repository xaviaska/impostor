"""Base de dades dels sortejos amb enllaços (lògica pura, sense Streamlit).

- Amb `url_bd` (PostgreSQL, p. ex. Neon): dades permanents. És el que cal a
  Streamlit Cloud, on els fitxers locals s'esborren quan l'app es reinicia.
- Sense `url_bd`: fitxer SQLite local, útil per provar a l'ordinador.

Taules:
  sorteigs      (id, nom, creat)
  participants  (id_enllac, id_sorteig, ordre, nom, enllac)   — mai qui regala a qui
  pins          (id_enllac, pin_xifrat, creat)
"""
import datetime as dt
import sqlite3
from contextlib import contextmanager
from pathlib import Path

TAULES = [
    """CREATE TABLE IF NOT EXISTS sorteigs (
           id    TEXT PRIMARY KEY,
           nom   TEXT NOT NULL,
           creat TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS participants (
           id_enllac  TEXT PRIMARY KEY,
           id_sorteig TEXT NOT NULL,
           ordre      INTEGER NOT NULL,
           nom        TEXT NOT NULL,
           enllac     TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS pins (
           id_enllac  TEXT PRIMARY KEY,
           pin_xifrat TEXT NOT NULL,
           creat      TEXT NOT NULL)""",
]


def _ara() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


class Magatzem:
    def __init__(self, url_bd: str | None = None, ruta_sqlite: str | Path = "dades/sorteigs.sqlite"):
        self.pg = bool(url_bd)
        self.url_bd = url_bd
        self.ruta_sqlite = Path(ruta_sqlite)
        with self._connexio() as con:
            for sql in TAULES:
                con.execute(sql)

    @contextmanager
    def _connexio(self):
        """Una connexió per operació; desa els canvis en acabar sense errors."""
        if self.pg:
            import psycopg  # només cal si es fa servir PostgreSQL

            with psycopg.connect(self.url_bd, connect_timeout=20) as con:
                yield con
        else:
            self.ruta_sqlite.parent.mkdir(parents=True, exist_ok=True)
            con = sqlite3.connect(self.ruta_sqlite, timeout=10)
            try:
                with con:
                    yield con
            finally:
                con.close()

    def _executa(self, con, sql: str, params: tuple = ()):
        # SQLite fa servir "?" i PostgreSQL "%s" per als paràmetres.
        if self.pg:
            sql = sql.replace("?", "%s")
        return con.execute(sql, params)

    # ---------- Sortejos ----------

    def desa_sorteig(self, id_sorteig: str, nom: str, participants: list[tuple[str, str, str]]) -> None:
        """participants: llista de (id_enllac, nom, enllac), en ordre."""
        with self._connexio() as con:
            self._executa(con, "INSERT INTO sorteigs (id, nom, creat) VALUES (?, ?, ?)",
                          (id_sorteig, nom, _ara()))
            for ordre, (id_enl, nom_p, enllac) in enumerate(participants):
                self._executa(
                    con,
                    "INSERT INTO participants (id_enllac, id_sorteig, ordre, nom, enllac) VALUES (?, ?, ?, ?, ?)",
                    (id_enl, id_sorteig, ordre, nom_p, enllac),
                )

    def estat_sorteig(self, id_sorteig: str) -> tuple[str, list[dict]] | None:
        """Retorna (nom del sorteig, participants amb el seu PIN xifrat o None)."""
        with self._connexio() as con:
            fila = self._executa(con, "SELECT nom FROM sorteigs WHERE id = ?", (id_sorteig,)).fetchone()
            if not fila:
                return None
            files = self._executa(
                con,
                """SELECT p.id_enllac, p.nom, p.enllac, pins.pin_xifrat
                   FROM participants p LEFT JOIN pins ON pins.id_enllac = p.id_enllac
                   WHERE p.id_sorteig = ? ORDER BY p.ordre""",
                (id_sorteig,),
            ).fetchall()
        participants = [
            {"id_enllac": f[0], "nom": f[1], "enllac": f[2], "pin_xifrat": f[3]} for f in files
        ]
        return fila[0], participants

    # ---------- PIN ----------

    def pin_xifrat(self, id_enllac: str) -> str | None:
        with self._connexio() as con:
            fila = self._executa(con, "SELECT pin_xifrat FROM pins WHERE id_enllac = ?", (id_enllac,)).fetchone()
        return fila[0] if fila else None

    def fixa_pin(self, id_enllac: str, pin_xifrat: str) -> bool:
        """Desa el PIN només si encara no n'hi ha cap. Retorna True si s'ha desat."""
        with self._connexio() as con:
            cur = self._executa(
                con,
                "INSERT INTO pins (id_enllac, pin_xifrat, creat) VALUES (?, ?, ?) ON CONFLICT (id_enllac) DO NOTHING",
                (id_enllac, pin_xifrat, _ara()),
            )
            return cur.rowcount == 1

    def esborra_pin(self, id_enllac: str) -> None:
        """L'organitzador esborra el PIN: el pròxim que obri l'enllaç en posarà un de nou."""
        with self._connexio() as con:
            self._executa(con, "DELETE FROM pins WHERE id_enllac = ?", (id_enllac,))
