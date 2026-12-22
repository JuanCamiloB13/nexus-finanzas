"""Validación y selección de tarjeta para compras diferidas."""

from datetime import date, timedelta
import re
from interpretar import category, clean
from preferencias import plan


def eligible(a):
    return a["type"] == 3 and a["cur"] == "USD"


def options(d):
    return "\n".join(
        f"{i+1}. {a['name']}" for i, a in enumerate(d["accounts"]) if eligible(a)
    )


def help_text(d, h):
    cards = options(d)
    return (
        f"/cuotas 350 | 6 | 12 | {h+timedelta(days=30)} | Visa | ropa | Abrigo\n"
        "Importe USD | meses | tasa nominal anual % | primer vencimiento | tarjeta | subcategoría | descripción.\n"
        + (
            "Tarjetas USD disponibles (nombre o número de lista):\n" + cards
            if cards
            else "No hay tarjetas en USD. Usa un alias como Visa y te propondré crearla. Nunca envíes el número real."
        )
    )


def draft(txt, d, h):
    vals = [v.strip() for v in txt.split(None, 1)[1].split("|")]
    if len(vals) != 7:
        raise ValueError(
            "Se requieren 7 campos separados por |. Usa /cuotas para ver el formato."
        )
    v, n, r, first, card, sub, name = vals
    name = name.rstrip(chr(92)).strip()
    if not name:
        raise ValueError("Falta el concepto de la compra.")
    if not card or len(card) > 40 or re.search(r"(?:\d[ -]*){6}", card):
        raise ValueError(
            "Usa un alias de tarjeta, por ejemplo Visa. No ingreses datos bancarios."
        )
    if not re.fullmatch(r"\d{1,9}([.,]\d{1,2})?", v) or float(v.replace(",", ".")) <= 0:
        raise ValueError("El importe debe ser positivo en USD, por ejemplo 350,50.")
    v = float(v.replace(",", "."))
    if not re.fullmatch(r"\d{1,3}", n) or not 1 <= int(n) <= 120:
        raise ValueError("Indica entre 1 y 120 cuotas enteras.")
    n = int(n)
    r = r.rstrip("%").strip().replace(",", ".")
    if not re.fullmatch(r"\d{1,3}([.]\d{1,6})?", r) or float(r) > 150:
        raise ValueError(
            "Usa una tasa nominal anual de 0 a 150 %. Para meses sin interés escribe 0."
        )
    r = float(r)
    try:
        first = date.fromisoformat(first)
    except ValueError:
        raise ValueError("El primer vencimiento debe ser una fecha válida AAAA-MM-DD.")
    if first < h:
        raise ValueError(f"El primer vencimiento debe ser el {h} o después.")
    c, s = category(clean(sub), d)
    if c in (None, 7, 8) or s is None:
        raise ValueError(
            "No reconocí la subcategoría de gasto. Prueba ropa, mercado, taxi o farmacia."
        )
    try:
        plan(v, n, r, first.isoformat())
    except (ValueError, ZeroDivisionError, OverflowError):
        raise ValueError("No se puede repartir ese importe con este plazo y tasa.")
    return dict(
        v=v,
        t=0,
        a=None,
        to=None,
        c=c,
        s=s,
        name=name[:75],
        currency="USD",
        kind="text",
        date=str(h),
        rate=d["rate"],
        review=True,
        plan=[n, r, str(first)],
        card=card,
        file=None,
    )


def select(x, d, value=None):
    card = x["card"] if value is None else value.strip()
    q = clean(card)
    exact = [i for i, a in enumerate(d["accounts"]) if clean(a["name"]) == q]
    valid = [i for i, a in enumerate(d["accounts"]) if eligible(a)]
    match = [i for i in valid if i in exact]
    if q.isdecimal() and len(q) < 4:
        match = [i for i in valid if i + 1 == int(q)]
    if len(match) == 1:
        x["a"] = match[0]
        return
    available = options(d)
    reason = f"No encontré una tarjeta en USD llamada «{x['card']}»."
    if not valid:
        reason = "Aún no tienes una cuenta de tipo Tarjeta en USD."
    if available:
        reason += "\nResponde con el número de lista o nombre exacto:\n" + available
    if (
        not any(clean(a["name"]) == clean(x["card"]) for a in d["accounts"])
        and not x["card"].isdecimal()
    ):
        reason += f"\nO escribe /crear para preparar «{x['card']}» a tu nombre con saldo inicial 0 USD. Solo se guardará junto con la compra al confirmar."
        x["allow_create"] = True
    else:
        reason += "\nTambién puedes crear una tarjeta en Cuentas → Nueva cuenta y responder con su nombre."
    return reason
