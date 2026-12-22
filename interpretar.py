import re, unicodedata, math
from datetime import datetime, timedelta, timezone


def clean(s):
    return "".join(
        c
        for c in unicodedata.normalize("NFD", s.lower())
        if not unicodedata.combining(c)
    ).strip()


def day(stamp):
    return datetime.fromtimestamp(stamp, timezone(timedelta(hours=-5))).date()


def number(s):
    s = s.replace(" ", "")
    s = re.sub(r"[.,](?=\d{3}(?:[.,]|$))", "", s)
    return float(s.replace(",", "."))


NUM = r"(?<![\w/])\d+(?:[.,]\d{3})*(?:[.,]\d{1,2})?(?![\w/])"


def amount(q, image=False):
    if image:
        for line in reversed(q.splitlines()):
            if re.search(
                r"\b(total|importe|monto|valor|enviado|transferido|recibido|transferiste|enviaste)\b",
                line,
            ) and not re.search(
                r"subtotal|comision|saldo|impuesto|iva|descuento", line
            ):
                hits = re.findall(NUM, line)
                if len(hits) == 1:
                    return number(hits[0])
        hits = re.findall(r"(?:\$|usd|cop)\s*(" + NUM + r")", q)
        return number(hits[0]) if len(hits) == 1 else None
    q = re.sub(r"(?<=\d)k\b", " mil", q)
    hits = list(re.finditer(NUM, q))
    if len(hits) == 1:
        m = hits[0]
        return number(m.group()) * (
            1000 if re.match(r"\s*(mil|lucas|k)\b", q[m.end() :]) else 1
        )
    if hits:
        return None
    words = "cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciseis diecisiete dieciocho diecinueve veinte veintiuno veintidos veintitres veinticuatro veinticinco veintiseis veintisiete veintiocho veintinueve".split()
    nums = {w: i for i, w in enumerate(words)}
    nums.update(
        dict(
            treinta=30,
            cuarenta=40,
            cincuenta=50,
            sesenta=60,
            setenta=70,
            ochenta=80,
            noventa=90,
            cien=100,
            ciento=100,
        )
    )
    total = 0
    for w in re.findall(r"[a-z]+", q):
        if w in nums:
            total += nums[w]
        if w == "mil":
            total *= 1000
    return total or None


RULES = [
    ("sueldo|nomina|salario", 7, 0),
    ("freelance", 7, 2),
    ("venta", 7, 1),
    ("arriendo|alquiler", 0, 0),
    ("internet|luz|agua", 0, 1),
    ("restaurante|comer fuera|almuerzo|cena|desayuno", 1, 1),
    ("cafe|cafeteria", 1, 2),
    ("domicilio|rappi", 1, 3),
    ("supermaxi|mercado|supermercado|megamaxi|tia|d1|despensa", 1, 0),
    ("gasolina|combustible|primax", 2, 0),
    ("uber|taxi|cabify|didi", 2, 1),
    ("bus|metro", 2, 2),
    ("peaje", 2, 3),
    ("farmacia|medicina|medicamentos", 3, 0),
    ("medico|consulta", 3, 1),
    ("cine|cinemark", 4, 0),
    ("netflix|spotify", 4, 1),
    ("zapatos|tenis", 5, 0),
    ("ropa|camisa|pantalon", 5, 1),
    ("interes|intereses", 6, 0),
    ("comision", 6, 1),
]


def category(q, D):
    for pat, c, s in RULES:
        if re.search(r"\b(" + pat + r")\b", q):
            return c, s
    for i, cat in enumerate(D["cats"]):
        if i == 8:
            continue
        for j, name in enumerate(cat[3].split("|")):
            if clean(name) and clean(name) in q:
                return i, j
    return None, None


def accounts(q, D):
    found = []
    for i, a in enumerate(D["accounts"]):
        for key in [a["name"], a["bank"], a["bank"].removeprefix("Banco ")]:
            name = clean(key)
            if name and name != "otra entidad":
                pos = q.find(name)
                if pos >= 0:
                    found.append((pos, i))
                    break
    return [i for pos, i in sorted(found)]


def parse(text, D, stamp, kind="text", caption=""):
    image = kind == "photo"
    q = clean(text)
    cap = clean(caption)
    dt = day(stamp)
    if "ayer" in q:
        dt -= timedelta(days=1)
    m = re.search(r"\b(\d{1,4})[/-](\d{1,2})[/-](\d{1,4})\b", q)
    if m:
        try:
            dt = datetime.strptime(
                m.group().replace("/", "-"),
                "%Y-%m-%d" if len(m[1]) == 4 else "%d-%m-%Y",
            ).date()
        except ValueError:
            pass
        q = q.replace(m.group(), "")
    full = cap + " " + q
    c, s = category(full, D)
    a = accounts(cap, D) or accounts(q, D)
    v = amount(q, image)
    if v is None and cap:
        v = amount(cap)
    if re.search(
        r"\b(transferencia|transferi|transfiere|traspase|pase|envie|transferiste|enviaste|retiro|retire)\b",
        full,
    ):
        t = 2
    elif re.search(r"\b(ingreso|recibi|cobre|me pagaron|me llego)\b", full) or c == 7:
        t = 1
    elif (
        c is not None
        or image
        or re.search(r"\b(gaste|pague|compre|gasto|pago)\b", full)
    ):
        t = 0
    else:
        t = None
    if cap.startswith("gasto"):
        t = 0
    if cap.startswith("ingreso"):
        t = 1
    if t == 1 and c != 7:
        c, s = 7, 1 if "venta" in full else None
    if t == 2:
        c, s = 8, 0
        if (
            len(a) == 1
            and re.search(r"\b(destino|beneficiario|hacia)\b", q)
            and not cap
        ):
            a = []
    if t == 0 and c == 7:
        c, s = None, None
    currency = (
        "USD"
        if re.search(r"\b(usd|dolares|dolar)\b", full)
        else "COP" if re.search(r"\b(cop|pesos)\b", full) else None
    )
    return dict(
        t=t,
        v=v,
        a=a[0] if a and (len(a) == 1 or t == 2 and len(a) == 2) else None,
        to=a[1] if t == 2 and len(a) == 2 else None,
        c=c,
        s=s,
        date=str(dt),
        kind=kind,
        currency=currency,
        rate=D["rate"],
        name=(text.strip()[:75] if kind == "text" else ""),
        review=kind != "text"
        or t == 2
        or bool(m)
        or not re.search(
            r"\b(gaste|compre|pague|recibi|ingreso|gasto|cobre|venta|sueldo)\b", full
        ),
    )
