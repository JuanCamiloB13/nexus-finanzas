"""Consultas sin red. Solo lee la copia del hogar recibida."""

from datetime import date, timedelta
import re, calendar
from interpretar import clean, category, accounts

MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()


def prev(m, n=1):
    k = m.year * 12 + m.month - 1 - n
    return date(k // 12, k % 12 + 1, 1)


def periodo(q, h):
    ini = h.replace(day=1)
    fechas = re.findall(r"\b(?:\d{4}-\d\d-\d\d|\d{1,2}/\d{1,2}/\d{4})\b", q)
    if fechas:

        def fecha(t):
            return date(*map(int, t.split("-") if "-" in t else t.split("/")[::-1]))

        return fecha(fechas[0]), fecha(fechas[-1])
    z = re.search(r"ultim[oa]s?\s+(\d+|dos|tres|seis|doce)\s+(dias?|meses|semanas)", q)
    if z:
        n = int({"dos": 2, "tres": 3, "seis": 6, "doce": 12}.get(z[1], z[1]))
        if not 1 <= n <= 3650:
            raise ValueError()
        return (
            prev(ini, n - 1)
            if z[2] == "meses"
            else h - timedelta(days=n * (7 if "sem" in z[2] else 1) - 1)
        ), h
    if "anteayer" in q:
        return (h - timedelta(days=2),) * 2
    if "ayer" in q:
        return (h - timedelta(days=1),) * 2
    if "hoy" in q:
        return h, h
    if "semana" in q:
        a = h - timedelta(days=h.weekday())
        return (
            (a - timedelta(days=7), a - timedelta(days=1))
            if re.search("semana (pasada|anterior)", q)
            else (a, h)
        )
    if "compar" in q and ("este mes" in q or "mes actual" in q):
        return ini, h
    if re.search("mes (pasado|anterior)|pasado mes", q):
        return prev(ini), ini - timedelta(days=1)
    year = re.search(r"\b(20\d\d)\b", q)
    found = [i + 1 for i, m in enumerate(MESES) if re.search(r"\b" + m + r"\b", q)]
    if found:
        y = int(year[1]) if year else h.year - (found[0] > h.month)
        a = date(y, found[0], 1)
        b = date(y + (found[-1] < found[0]), found[-1], 1)
        return a, prev(b, -1) - timedelta(days=1)
    if year or "ano" in q:
        y = int(year[1]) if year else h.year - ("ano pasado" in q)
        return date(y, 1, 1), date(y, 12, 31) if y != h.year else h
    return ini, h


def usd(x, d):
    return x["v"] / (x["rate"] if d["accounts"][x["a"]]["cur"] == "COP" else 1)


def fondos(d, end):
    a = [x["start"] for x in d["accounts"]]
    for x in d["tx"]:
        if x["date"] > str(end):
            continue
        a[x["a"]] += x["v"] * (1 if x["t"] == 1 else -1)
        if x["t"] == 2:
            a[x["to"]] += usd(x, d) * (
                x["rate"] if d["accounts"][x["to"]]["cur"] == "COP" else 1
            )
    return a


def resumen(d, a, b):
    rows = [x for x in d["tx"] if str(a) <= x["date"] <= str(b)]
    income, cost = [sum(usd(x, d) for x in rows if x["t"] == t) for t in (1, 0)]
    return f"{a} → {b} · USD\nIngresos {income:,.2f}\nGastos {cost:,.2f}\nResultado {income-cost:,.2f}"


def is_query(q):
    return (
        "?" in q
        or "¿" in q
        or bool(
            re.search(
                r"\b(cuanto\w*|saldo\w*|debemos|debo|resumen|consulta|muestra\w*|dime|compara\w*|disponible|que gaste|en que|cuales|como van|que pagos|que debo|que tengo|top|que categoria|quien gasto)\b",
                q,
            )
            or re.match(
                r"^(?:(?:mis|nuestros|los|las) )?(gastos|ingresos|deudas|presupuestos?|vencimientos|movimientos|ahorro|balance)\b",
                q,
            )
        )
    )


def coincide(q, d):
    tags = [
        ("comida fuera|fuera de casa|comer fuera|restaurantes?|comida por fuera", 1, 1),
        ("comida en casa|comer en casa|mercado|supermercado", 1, 0),
        ("salud", 3, None),
        ("transporte", 2, None),
        ("ropa|vestuario", 5, None),
        ("comida|alimentos|alimentacion", 1, None),
    ]
    for pat, c, s in tags:
        if re.search(r"\b(" + pat + r")\b", q):
            return c, s
    for i, cat in enumerate(d["cats"]):
        if i not in (7, 8) and re.search(r"\b" + re.escape(clean(cat[0])) + r"\b", q):
            return i, None
    return category(q, d)


def query(q, d, h, p):
    q = (
        clean(q)
        .replace("comida fuera de casa", "comida fuera")
        .replace("comer por fuera", "comida fuera")
        .replace("comer fuera de casa", "comida fuera")
        .replace("la semana anterior", "la semana pasada")
    )
    if q in ("que puedo preguntar", "ayuda"):
        return "Prueba ¿Cuánto gastamos en mercado este mes?"
    try:
        a, b = periodo(q, h)
    except (ValueError, OverflowError):
        return "Revisa las fechas. Ejemplo: del 01/01/2026 al 31/01/2026."
    if a > b:
        return "Revisa el orden de las fechas."
    who = (
        0
        if "camilo" in q
        else (
            1
            if "diana" in q
            else (
                p
                if re.search(
                    r"\b(mis|yo|gaste|pague|recibi|ingrese|compre|me he gastado|he gastado|he pagado)\b",
                    q,
                )
                else None
            )
        )
    )
    if "camilo" in q and "diana" in q:
        who = None
    idx = accounts(q, d)
    if len(idx) > 1:
        return "Hay varias cuentas posibles. Indica el nombre exacto de una sola."
    if re.search(
        r"\b(que debo pagar|proximos pagos|pagos pendientes|vencimientos)\b", q
    ):
        return (
            "\n".join(
                f"{dt} · {name} · {v:.2f} USD" for dt, name, v in vencen(d, h, 31)
            )
            or "Sin vencimientos próximos en 31 días."
        )
    if re.search(
        r"\b(debo|debemos|deuda\w*|saldo\w*|disponible|dinero tengo|dinero tenemos|tengo en|tenemos en|patrimonio)\b",
        q,
    ):
        vals = fondos(d, b)
        debt = bool(re.search("debemos|deuda|debo", q))
        arr = []
        total = 0
        for j, x in enumerate(d["accounts"]):
            if idx and j != idx[0]:
                continue
            if not idx and who != None and who != x["person"]:
                continue
            if (
                not idx
                and "patrimonio" not in q
                and (x["type"] not in (3, 4) if debt else x["type"] >= 3)
            ):
                continue
            v = vals[j]
            arr.append(f"{x['name']} · {v:,.2f} {x['cur']}")
            total += v / (d["rate"] if x["cur"] == "COP" else 1)
        return f"Saldo al {b} · {total:,.2f} USD\n" + (
            "\n".join(arr) or "Sin cuentas coincidentes."
        )
    if "venc" in q or "proximos pagos" in q or "que pagos" in q:
        return (
            "\n".join(
                f"{dt} · {name} · {v:.2f} USD" for dt, name, v in vencen(d, h, 31)
            )
            or "Sin vencimientos próximos en 31 días."
        )
    if re.search("resumen|balance|ahorr|resultado", q):
        rows = [
            x
            for x in d["tx"]
            if (who is None or who == x["p"]) and (not idx or x["a"] == idx[0])
        ]
        return resumen(dict(d, tx=rows), a, b)
    c, s = coincide(q, d)
    if "supermaxi" in q or "megamaxi" in q:
        c, s = None, None
    if "gastos fijos" in q:
        return (
            "Para consultar las obligaciones registradas pregunta por próximos pagos."
        )

    t = (
        1
        if c == 7 or re.search("ingres|recib|ganamos|gane|cobram|sueldo|salario", q)
        else 2 if "transfer" in q else 0
    )
    label = ["Gastos", "Ingresos", "Transferencias"][t]
    if c != None:
        label += " · " + (
            d["cats"][c][3].split("|")[s] if s != None else d["cats"][c][0]
        )
    candidates = [
        x
        for x in d["tx"]
        if x["t"] == t
        and (who is None or x["p"] == who)
        and (not idx or idx[0] in (x["a"], x.get("to")))
        and (c is None or c == x["c"])
        and (s is None or s == x["s"])
    ]
    if c is None and not idx:
        words = re.findall(r"\b[a-z]{3,}\b", q)
        extra = [
            w
            for w in words
            if len(w) >= 3
            and w not in MESES
            and not re.fullmatch(
                r"(cuant\w*|gast\w*|ingres\w*|pag\w*|gan\w*|recib\w*|compr\w*|transfer\w*|diana|camilo|este|esta|estos|estas|ano|mes|meses|los|las|del|por|con|que|hoy|ayer|anteayer|semana\w*|ultimo\w*|ultima\w*|anterior|pasad\w*|tres|dos|seis|doce|dias?|desde|hasta|entre|familia\w*|hogar|total|mas|dinero|mis|categorias?|top|compara\w*|movimientos?|dime|muestra\w*|hemos|nuestro|llevamos|llevo|acumulado|hubo|hice|hicimos|suman|meses|hogar|usado|solo|fueron|fue|como|van|nuestros|presupuesto\w*|cuales|usd|dolares)",
                w,
            )
        ]
        if extra:
            matches = [
                x for x in candidates if any(w in clean(x["name"]) for w in extra)
            ]
            if not matches:
                return "No reconozco ese filtro. Prueba «¿Cuánto gastamos en transporte este mes?» o /cuentas."
            candidates = matches
            label += " · " + " ".join(extra)
    rows = [x for x in candidates if str(a) <= x["date"] <= str(b)]
    total = sum(usd(x, d) for x in rows)
    if who != None:
        label += " · " + ["Camilo", "Diana"][who]
    if idx:
        label += " · " + d["accounts"][idx[0]]["name"]
    out = f"{label}\n{a} → {b}\n{total:,.2f} USD · {len(rows)} registros"
    if len(rows) == 1:
        out = out.replace("1 registros", "1 registro")
    groups = {}
    for x in rows:
        cat = d["cats"][x["c"]]
        k = cat[0] if c == None else cat[3].split("|")[x["s"]]
        groups[k] = groups.get(k, 0) + usd(x, d)
    for k, v in sorted(groups.items(), key=lambda z: -z[1])[:6]:
        out += f"\n• {k}: {v:,.2f}"
    if "presupuesto" in q and c != None and c < len(d["budgets"]) and d["budgets"][c]:
        out += f"\nLímite mensual de la categoría: {d['budgets'][c]:.2f} USD"
    if "compar" in q and "compra" not in q:
        old = prev(a.replace(day=1))
        val = sum(
            usd(x, d)
            for x in candidates
            if str(old) <= x["date"] < str(a.replace(day=1))
        )
        out += f"\nMes previo completo ({old:%Y-%m}): {val:,.2f} USD"
    return out


def vencen(d, h, n):
    result = []
    for i, bill in enumerate(d["bills"]):
        for m in [h.replace(day=1), prev(h.replace(day=1), -1)]:
            key = str(m)[:7]
            if (
                bill.get("start")
                and bill["start"] > key
                or bill.get("until")
                and bill["until"] < key
            ):
                continue
            dt = m.replace(
                day=min(bill["day"], calendar.monthrange(m.year, m.month)[1])
            )
            if not h <= dt <= h + timedelta(days=n):
                continue
            if any(x.get("bill") == i and x.get("period") == key for x in d["tx"]):
                continue
            if bill["a"] >= 0 and fondos(d, h)[bill["a"]] >= -0.005:
                continue
            result.append((dt, bill["name"], bill["v"]))
    return sorted(result)
