import re, uuid, calendar
from datetime import date
from interpretar import category, clean, accounts, number
from consultas import prev

shops = [
    "supermaxi",
    "megamaxi",
    "mi comisariato",
    "tia",
    "santa maria",
    "akí",
    "uber",
    "cabify",
    "primax",
    "netflix",
    "spotify",
    "cruz azul",
    "fybeca",
    "farmacias economicas",
    "d1",
    "ara",
    "rappi",
    "pedidosya",
    "mcdonalds",
    "kfc",
    "didi",
]


def ident(q):
    for s in shops:
        if re.search(r"\b" + clean(s) + r"\b", q):
            return clean(s)
    match = re.search(r"\ben ([a-z]{4,}(?: [a-z]{4,})?)", q)
    if match and match[1] not in (
        "efectivo",
        "pichincha",
        "guayaquil",
        "nequi",
        "cuotas",
        "casa",
        "cash",
    ):
        return match[1]
    return ""


def prefs(c, user):
    return c.execute(
        "SELECT clave,a,cat,sub FROM memoria WHERE usuario=?", (user,)
    ).fetchall()


def command(c, user, q, d):
    if q == "/preferencias":
        return (
            "Preferencias personales\n"
            + (
                "\n".join(
                    f"{k} → "
                    + (
                        d["accounts"][a]["name"]
                        + " · "
                        + d["cats"][cat][3].split("|")[s]
                        if a >= 0
                        else "No aprender"
                    )
                    for k, a, cat, s in prefs(c, user)
                )
                or "Aún no hay reglas."
            )
            + "\n/recordar supermaxi | mercado | pichincha\n/olvidar supermaxi"
        )
    if q.startswith("/olvidar "):
        k = q.split(" ", 1)[1].strip()
        c.execute("INSERT OR REPLACE INTO memoria VALUES(?,?,-1,0,0)", (user, k))
        return "Regla desactivada. Puedes reactivarla con /recordar."
    if q.startswith("/recordar "):
        fields = [s.strip() for s in q[10:].split("|")]
        if len(fields) == 3:
            k, label, a = fields
            matches = accounts(a, d)
            cat, s = category(label, d)
            if len(matches) == 1 and cat not in (None, 7, 8) and 2 <= len(k) <= 45:
                c.execute(
                    "INSERT OR REPLACE INTO memoria VALUES(?,?,?,?,?)",
                    (user, k, matches[0], cat, s),
                )
                return "Preferencia guardada · " + k
        return "Ejemplo: /recordar supermaxi | mercado | pichincha"


def enrich(x, txt, caption, d, c, user, p):
    q = clean(caption + " " + txt)
    rules = prefs(c, user)
    rule = next(
        (
            r
            for r in sorted(rules, key=lambda r: -len(r[0]))
            if re.search(r"\b" + re.escape(r[0]) + r"\b", q)
        ),
        None,
    )
    key = rule[0] if rule else ident(q)
    if key:
        x["merchant"] = key
    if rule and rule[1] >= 0 and x["t"] in (None, 0):
        _, a, cat, s = rule
        used = False
        if not accounts(q, d) and x["a"] == None:
            x["a"] = a
            used = True
        if (
            x["c"] == None
            or clean(key) in shops
            and category(q.replace(key, ""), d) == (None, None)
        ):
            x.update(c=cat, s=s, t=0)
            used = True
        if used:
            x.update(review=True, hint=key)
    if x["kind"] == "voice":
        x["name"] = " ".join(txt.split())[:145]
    if x["kind"] == "photo":
        if x["t"] == 2:
            x["name"] = caption[:65] or "Comprobante de transferencia"
        else:
            items = []
            for line in txt.splitlines():
                m = re.match(
                    r"^\s*([\wÁ-ÿ .-]{2,50}?)\s+\$?\s*([0-9]+[.,:]\d\d)\s*$", line
                )
                if not m or re.search(
                    r"total|saldo|iva|impuesto|descuento|cambio|efectivo|tarjeta|fecha|pago|vuelto|comision|valor|importe|monto",
                    clean(line),
                ):
                    continue
                name = m[1].strip()
                v = number(m[2].replace(":", "."))
                if v <= 0:
                    continue
                cat, s = category(clean(name), d)
                if re.search(
                    r"arroz|fruta|leche|huevos|pan |carne|queso|cereal|tomate|agua mineral",
                    clean(name),
                ):
                    cat, s = 1, 0
                if re.search(
                    "detergente|desinfectante|jabon|limpiador|papel higienico",
                    clean(name),
                ):
                    cat, s = 0, 2
                if re.search(r"perro|gato|mascota|croqueta", clean(name)):
                    cat, s = "Mascotas", 0
                items.append([name, v, cat, s])
            desc = caption.strip() or key.title() or "Factura"
            if not key and not caption:
                line = next(
                    (
                        r.strip()
                        for r in txt.splitlines()[:4]
                        if 4 <= len(r.strip()) < 45
                        and not re.search(
                            r"\d|factura|recibo|comprobante|transferencia|nombre|cliente|direccion|ruc|cedula|telefono",
                            clean(r),
                        )
                    ),
                    "",
                )
                if line:
                    desc = "Factura · " + line
            if items:
                desc += " · " + ", ".join(i[0] for i in items[:5])
                if (
                    len(items) <= 25
                    and x["v"]
                    and abs(sum(i[1] for i in items) - x["v"]) < 0.004
                    and x["t"] == 0
                ):
                    if all(i[2] != None for i in items) and x["c"] == None:
                        x["c"], x["s"] = 1, 0
                    x["items"] = items
                else:
                    x["warn"] = "Detalle sin cuadrar. Solo se registrará el total."
            x["name"] = desc[:155]
    return x


def learn(c, user, x, p, d):
    key = x.get("merchant")
    if (
        not key
        or x["t"] != 0
        or x.get("items")
        or any(r[0] == key for r in prefs(c, user))
    ):
        return ""
    prior = [
        r
        for r in d["tx"]
        if r.get("merchant") == key
        and r["p"] == p
        and not r.get("group")
        and r["t"] == 0
    ]
    if len(prior) >= 2 and all(
        all(r[k] == x[k] for k in ["a", "c", "s"]) for r in prior[-2:]
    ):
        c.execute(
            "INSERT OR IGNORE INTO memoria VALUES(?,?,?,?,?)",
            (user, key, x["a"], x["c"], x["s"]),
        )
        return f"\nAprendí tu preferencia para {key}. Para quitarla: /olvidar {key}"
    return ""


def split_items(x, d):
    for name, v, c, s in x.get("items", []):
        if c is None:
            c, s = x["c"], x["s"]
        label = "Mascotas" if isinstance(c, str) else d["cats"][c][3].split("|")[s]
        yield name, v, c, s, label


def commit(d, row, x):
    row["merchant"] = x.get("merchant", "")
    if x.get("items"):
        for name, v, c, s, label in split_items(x, d):
            if isinstance(c, str):
                ix = next((j for j, z in enumerate(d["cats"]) if z[0] == c), None)
                if ix is None:
                    ix = len(d["cats"])
                    d["cats"].append([c, "Tag", "#847add", "Alimento"])
                    d["budgets"].extend([0] * (ix + 1 - len(d["budgets"])))
                c = ix
            d["tx"].append(
                dict(
                    row,
                    id=str(uuid.uuid4()),
                    group=row["id"],
                    c=c,
                    s=s,
                    v=v,
                    name=(x.get("merchant") or "Factura").title() + " · " + name,
                )
            )
    else:
        d["tx"].append(row)


def plan(total, n, annual, first):
    r = annual / 1200
    v = total / n if not r else total * r / (1 - (1 + r) ** -n)
    due = date.fromisoformat(first)
    left = round(total, 2)
    result = []
    for i in range(n):
        m = prev(due.replace(day=1), -i)
        interest = round(left * r, 2)
        principal = round(v - interest, 2) if i < n - 1 else left
        if principal <= 0 or principal > left:
            raise ValueError()
        result.append(
            (
                str(m)[:7],
                min(due.day, calendar.monthrange(m.year, m.month)[1]),
                round(interest + principal, 2),
                interest,
            )
        )
        left = round(left - principal, 2)
    return result


def installments(d, row, n, apr, first):
    schedule = plan(row["v"], n, apr, first)
    for i, (key, day, v, r) in enumerate(schedule, 1):
        d["bills"].append(
            dict(
                name=f"{row['name'][:42]} · {i}/{n}",
                day=day,
                v=v,
                a=row["a"],
                interest=r,
                start=key,
                until=key,
                purchase=row["id"],
            )
        )
    row["plan"] = n
    d["tx"].append(row)
