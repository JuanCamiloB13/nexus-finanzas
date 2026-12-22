from datetime import datetime, timedelta, timezone
from consultas import resumen, vencen, usd


def config(c, u, q, private):
    choices = ["diario", "semanal", "mensual", "pagos", "presupuestos"]
    if not private:
        return "Configura informes desde tu chat privado con Nexus."
    parts = q.split()
    if len(parts) == 2 and parts[1] in choices + ["todo", "nada"]:
        if parts[1] == "nada":
            c.execute("DELETE FROM avisos WHERE usuario=?", (u,))
        else:
            for key in choices if parts[1] == "todo" else parts[1:]:
                c.execute("INSERT OR IGNORE INTO avisos VALUES(?,?)", (u, key))
    active = ", ".join(
        r[0] for r in c.execute("SELECT tipo FROM avisos WHERE usuario=?", (u,))
    )
    return (
        "Activos: "
        + (active or "ninguno")
        + "\n/avisos todo · /avisos nada\nTambién puedes activar diario, semanal, mensual, pagos o presupuestos."
    )


def notifications(d, tipo, h):
    a = h.replace(day=1)
    yesterday = h - timedelta(days=1)
    if tipo == "diario":
        yield str(h), resumen(d, yesterday, yesterday)
    if tipo == "semanal":
        end = h - timedelta(days=h.weekday() + 1)
        yield str(end), resumen(d, end - timedelta(days=6), end)
    if tipo == "mensual":
        end = a - timedelta(days=1)
        yield str(end), resumen(d, end.replace(day=1), end)
    if tipo == "pagos":
        for dt, name, v in vencen(d, h, 3):
            if (dt - h).days in (0, 1, 3):
                yield f"{h}-{dt}-{name}", f"Pago previsto · {dt} · {name} · {v:.2f} USD"
    if tipo == "presupuestos":
        for i, limit in enumerate(d["budgets"]):
            if not limit or i >= len(d["cats"]):
                continue
            val = sum(
                usd(x, d)
                for x in d["tx"]
                if x["t"] == 0 and x["c"] == i and str(a) <= x["date"] <= str(h)
            )
            pct = 100 * val / limit
            if pct >= 80:
                yield f"{a}-{i}-{100 if pct>=100 else 80}", f"{d['cats'][i][0]} · {pct:.0f}% del límite mensual ({val:.2f} de {limit:.2f} USD)"


def tick(bot):
    now = datetime.now(timezone(timedelta(hours=-5)))
    if now.hour < 8:
        return
    with bot.db.lock() as c:
        targets = c.execute(
            "SELECT usuario,tipo FROM avisos JOIN permisos ON usuario=id WHERE persona>=0"
        ).fetchall()
        if not targets:
            return
        d, _ = bot.db.read(c)
    for u, t in targets:
        for k, text in notifications(d, t, now.date()):
            if bot.stop.is_set():
                return
            with bot.db.lock() as c:
                if (
                    bot.access(c, u, u) is None
                    or c.execute(
                        "SELECT 1 FROM enviados WHERE usuario=? AND tipo=? AND clave=?",
                        (u, t, k),
                    ).fetchone()
                ):
                    continue
            try:
                bot.api("sendMessage", chat_id=u, text="Nexus · " + t + "\n" + text)
            except Exception:
                continue
            with bot.db.lock() as c:
                c.execute("INSERT OR IGNORE INTO enviados VALUES(?,?,?)", (u, t, k))
