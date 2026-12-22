"""Hogar temporal para explorar el panel sin configurar Telegram."""

from datetime import datetime, timezone, timedelta
from pathlib import Path
from random import Random
import tempfile, webbrowser
from registro import Store, initial
from consultas import prev
from servidor import start


def seed(db, h):
    d = initial()
    rng = Random(2026)
    for a, v in zip(d["accounts"], [1250, 850, 220, 650000]):
        a["start"] = v
    d["accounts"].append(
        dict(
            name="Visa familiar",
            bank="Tarjeta manual",
            type=3,
            cur="USD",
            start=-620,
            person=2,
        )
    )
    d["budgets"] = [800, 520, 150, 100, 90, 110, 80, 0, 0]
    d["goals"] = [
        dict(name="Viaje a Cuenca", target=1200, saved=850),
        dict(name="Fondo de emergencia", target=4000, saved=2250),
    ]
    d["bills"] = [
        dict(name="Visa familiar", day=25, v=135, a=4, interest=12),
        dict(name="Internet", day=26, v=32, a=-1, interest=0),
    ]
    for i in range(11, -1, -1):
        m = prev(h.replace(day=1), i)

        def add(day, label, val, person, c, s, t=0, to=-1):
            d["tx"].append(
                dict(
                    id="demo-" + str(len(d["tx"])),
                    date=str(min(h, m.replace(day=day))),
                    name=label,
                    v=round(val, 2),
                    p=person,
                    a=person,
                    c=c,
                    s=s,
                    t=t,
                    to=to,
                    rate=4100,
                )
            )

        add(1, "Nómina Camilo", 1400, 0, 7, 0, 1)
        add(2, "Nómina Diana", 1250, 1, 7, 0, 1)
        add(3, "Diseño independiente", rng.randint(80, 760), 1, 7, 2, 1)
        add(4, "Arriendo", 680, 0, 0, 0)
        for j in range(4):
            add(5 + j * 4, "Mercado semanal", rng.uniform(57, 120), 1, 1, 0)
            add(6 + j * 4, "Taxi al centro", rng.uniform(4, 16), 0, 2, 1)
        add(7, "Compra de ropa", rng.uniform(35, 145), 1, 5, 1)
        add(9, "Concierto", rng.uniform(35, 90), 0, 4, 0)
        add(12, "Transferencia familiar", 160, 0, 8, 0, 2, 1)
        add(16, "Farmacia", rng.uniform(15, 60), 1, 3, 0)
        add(18, "Almuerzo familiar", rng.uniform(26, 70), 0, 1, 1)
        add(19, "Gasolina", rng.uniform(40, 90), 0, 2, 0)
        add(20, "Supermaxi · Fruta y arroz", 12.50, 1, 1, 0)
    with db.lock() as c:
        db.write(c, d, 1)


def launch(test=False):
    import tkinter as tk
    from urllib.request import urlopen

    with tempfile.TemporaryDirectory() as tmp:
        db = Store(Path(tmp))
        seed(db, datetime.now(timezone(timedelta(hours=-5))).date())
        server = start(db)
        server.demo = True
        url = "http://" + server.host
        try:
            if test:
                import json

                assert len(json.load(urlopen(url + "/data"))["data"]["tx"]) == 228
                assert b"Demo" in urlopen(url).read()
                return
            root = tk.Tk()
            root.title("Nexus · Demo")
            tk.Label(
                root,
                text="Nexus Finanzas  /  Demo local",
                bg="#14203b",
                fg="white",
                font=("Segoe UI", 16),
                padx=34,
                pady=18,
            ).pack(fill="x")
            tk.Label(
                root,
                text="Datos ficticios. Al cerrar esta ventana se descartan los cambios.",
                padx=20,
                pady=15,
            ).pack()
            tk.Button(
                root, text="Abrir el panel", command=lambda: webbrowser.open(url)
            ).pack(pady=12)
            webbrowser.open(url)
            root.mainloop()
        finally:
            server.shutdown()
            server.server_close()
