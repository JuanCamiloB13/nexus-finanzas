"""Registro local. La interfaz y Telegram comparten una revisión transaccional."""

import json, sqlite3, os, secrets, time
from pathlib import Path
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parent
HOME = Path(os.getenv("LOCALAPPDATA", Path.home())) / "NexusTelegram"


def initial():
    accounts = [
        ("Ahorros Camilo", 0, "Banco Pichincha", 0, "USD"),
        ("Ahorros Diana", 1, "Banco Guayaquil", 0, "USD"),
        ("Caja del hogar", 2, "Efectivo", 1, "USD"),
        ("Nequi Diana", 1, "Nequi", 2, "COP"),
    ]
    return dict(
        accounts=[
            dict(name=n, person=p, bank=b, type=t, start=0, cur=c)
            for n, p, b, t, c in accounts
        ],
        tx=[],
        rate=4100,
        cats=json.loads((ROOT / "categorias.json").read_text("utf8")),
        budgets=[0] * 9,
        goals=[],
        bills=[],
        checks=[],
        version=1,
    )


class Store:
    def __init__(self, folder=HOME):
        folder.mkdir(parents=True, exist_ok=True)
        self.path = folder / "hogar.sqlite3"
        with self.lock() as con:
            con.executescript("""
             CREATE TABLE IF NOT EXISTS memoria(usuario INTEGER,clave TEXT,a INTEGER,cat INTEGER,sub INTEGER,PRIMARY KEY(usuario,clave));
             CREATE TABLE IF NOT EXISTS avisos(usuario INTEGER,tipo TEXT,PRIMARY KEY(usuario,tipo));
             CREATE TABLE IF NOT EXISTS enviados(usuario INTEGER,tipo TEXT,clave TEXT,PRIMARY KEY(usuario,tipo,clave));
             CREATE TABLE IF NOT EXISTS hogar(id INTEGER PRIMARY KEY, datos TEXT,rev INTEGER);
             CREATE TABLE IF NOT EXISTS permisos(id INTEGER PRIMARY KEY, persona INTEGER);
             CREATE TABLE IF NOT EXISTS sesiones(chat INTEGER, usuario INTEGER,vence INTEGER,datos TEXT,PRIMARY KEY(chat,usuario));
             CREATE TABLE IF NOT EXISTS recibidos(bot INTEGER,msg INTEGER,respuesta TEXT,PRIMARY KEY(bot,msg));
             CREATE TABLE IF NOT EXISTS estado(bot INTEGER PRIMARY KEY,ultimo INTEGER);
             """)
            con.execute(
                "INSERT OR IGNORE INTO hogar VALUES(1,?,1)", (json.dumps(initial()),)
            )

    @contextmanager
    def lock(self):
        c = sqlite3.connect(self.path, timeout=15)
        try:
            with c:
                c.execute("BEGIN IMMEDIATE")
                yield c
        finally:
            c.close()

    def read(self, c):
        s, n = c.execute("SELECT datos,rev FROM hogar").fetchone()
        return json.loads(s), n

    def write(self, c, data, rev):
        return (
            c.execute(
                "UPDATE hogar SET datos=?,rev=rev+1 WHERE rev=?",
                (json.dumps(data, ensure_ascii=False), rev),
            ).rowcount
            == 1
        )

    def backup(self):
        with sqlite3.connect(self.path) as src, sqlite3.connect(
            self.path.with_name("copia-" + time.strftime("%Y%m%d-%H%M%S") + ".sqlite3")
        ) as dst:
            src.backup(dst)
