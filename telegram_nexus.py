import cuotas
from consultas import query, is_query
import preferencias as pref
import avisos

"""Bot Telegram con recepción por long polling, sin servidor web público."""

import json, secrets, time, threading, urllib.request, urllib.error, uuid, re, hashlib
from interpretar import clean, parse, amount, accounts, category, day
from medios import voice, photo

HELP = """Nexus · Un movimiento por mensaje
Gasté 14 en taxi con Pichincha
Recibí 900 de sueldo en Guayaquil
Transferí 25 de Pichincha a efectivo
También leo notas de voz, tickets y comprobantes.
/cuentas · /resumen · /cancelar
¿Cuánto gastamos en comida este mes?
/preferencias · /avisos · /cuotas
En grupos usa /nexus seguido del mensaje o responde a un mensaje mío."""
TYPES = ["Gasto", "Ingreso", "Transferencia interna"]
MAX = 12 * 1024 * 1024


def names(D):
    return "\n".join(
        f"{i+1}. {a['name']} · {a['bank']} ({a['cur']})"
        for i, a in enumerate(D["accounts"])
    )


def choices(D, t):
    return [
        (c, s, n)
        for c, cat in enumerate(D["cats"])
        if c != 8 and (c == 7) == (t == 1)
        for s, n in enumerate(cat[3].split("|"))
    ]


def question(x, D):
    if x["t"] is None:
        return "t", "¿Gasto, ingreso o transferencia interna?"
    if not x["v"] or not 0 < x["v"] < 1e12:
        return "v", "¿Cuál es el importe? Escribe solo el valor positivo."
    if x["a"] is None:
        return "a", (
            "¿En qué cuenta entró?" if x["t"] == 1 else "¿De qué cuenta salió?"
        ) + "\n" + names(D)
    a = D["accounts"][x["a"]]
    if x["currency"] and x["currency"] != a["cur"]:
        x["a"] = None
        return "a", "La moneda indicada no coincide. Selecciona una cuenta en " + x[
            "currency"
        ] + " o usa /cancelar.\n" + names(D)
    if x["t"] == 2:
        if x["to"] is None or x["to"] == x["a"]:
            return (
                "to",
                "¿A qué cuenta propia llegó? Para pagos a terceros responde «gasto» o «ingreso».\n"
                + names(D),
            )
        if D["accounts"][x["to"]]["cur"] != a["cur"] and not x.get("fx"):
            return (
                "fx",
                "¿Cuántos COP por USD se aplicaron? Escribe la tasa real, por ejemplo 4100.",
            )
    if x["s"] is None or x["c"] is None:
        return "cat", "¿Qué subcategoría corresponde?\n" + "\n".join(
            f"{i+1}. {n}" for i, (_, _, n) in enumerate(choices(D, x["t"]))
        )
    return None, None


def fill(x, q, D):
    k = x.get("field")
    v = clean(q)
    ix = int(v) - 1 if re.fullmatch(r"\d{1,3}", v) else -1
    if k in ("t", "to") and v in (
        "gasto",
        "ingreso",
        "transferencia",
        "transferencia interna",
    ):
        x["t"] = ["gasto", "ingreso", "transferencia"].index(v.split()[0])
        x["c"], x["s"] = (8, 0) if x["t"] == 2 else (None, None)
        x["to"] = None
    elif k in ("v", "fx"):
        n = amount(v)
        if n and 0 < n < 1e12:
            if k == "v":
                x["v"] = n
            else:
                x.update(fx=True, rate=n)
    elif k in ("a", "to"):
        found = accounts(v, D)
        if 0 <= ix < len(D["accounts"]):
            x[k] = ix
        elif len(found) == 1:
            x[k] = found[0]
    elif k == "cat":
        arr = choices(D, x["t"])
        c, s = category(v, D)
        if 0 <= ix < len(arr):
            c, s, _ = arr[ix]
        if any((c, s) == a[:2] for a in arr):
            x.update(c=c, s=s)


class Bot:
    def __init__(self, db, token="", status=print):
        self.db, self.token, self.status = db, token, status
        self.codes = {}
        self.guard = threading.Lock()
        self.ident = 0
        self.stop = threading.Event()

    def invite(self, person):
        with self.guard:
            code = secrets.token_hex(6)
            self.codes = {
                k: v
                for k, v in self.codes.items()
                if v[0] != person and v[1] > time.time()
            }
            self.codes[code] = (person, time.time() + 600)
            return code

    def api(self, method, **data):
        req = urllib.request.Request(
            "https://api.telegram.org/bot" + self.token + "/" + method,
            data=json.dumps(data).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=42) as r:
            return json.load(r)["result"]

    def download(self, obj):
        f = self.api("getFile", file_id=obj["file_id"])
        if f.get("file_size", 0) > MAX:
            raise ValueError()
        with urllib.request.urlopen(
            "https://api.telegram.org/file/bot" + self.token + "/" + f["file_path"],
            timeout=35,
        ) as r:
            raw = r.read(MAX + 1)
        if len(raw) > MAX:
            raise ValueError()
        return raw

    def access(self, c, chat, user):
        person = c.execute(
            "SELECT persona FROM permisos WHERE id=? AND persona>=0", (user,)
        ).fetchone()
        if not person:
            return None
        if (
            chat == user
            or chat < 0
            and c.execute(
                "SELECT 1 FROM permisos WHERE id=? AND persona=-1", (chat,)
            ).fetchone()
        ):
            return person[0]
        return None

    def process(self, u):
        m = u.get("message", {})
        if not m or "from" not in m or m["from"].get("is_bot") or m.get("sender_chat"):
            return ""
        chat = m["chat"]["id"]
        user = m["from"]["id"]
        key = (self.ident, u["update_id"])
        txt = m.get("text", "").strip()
        cmd = re.sub(r"^(/\w+)@\w+", r"\1", txt).strip()
        with self.db.lock() as c:
            prev = c.execute(
                "SELECT respuesta FROM recibidos WHERE bot=? AND msg=?", key
            ).fetchone()
            if prev:
                return prev[0] if self.access(c, chat, user) != None else ""
            p = self.access(c, chat, user)
            if p is None:
                if chat == user and cmd.startswith("/vincular "):
                    with self.guard:
                        grant = self.codes.pop(cmd.split()[-1], None)
                    if grant and grant[1] > time.time() and grant[0] >= 0:
                        c.execute("DELETE FROM permisos WHERE persona=?", (grant[0],))
                        c.execute(
                            "INSERT OR REPLACE INTO permisos VALUES(?,?)",
                            (user, grant[0]),
                        )
                        return "Vinculación correcta. " + HELP
                if (
                    chat < 0
                    and cmd.startswith("/grupo ")
                    and self.access(c, user, user) != None
                ):
                    with self.guard:
                        grant = self.codes.pop(cmd.split()[-1], None)
                    if grant and grant[1] > time.time() and grant[0] == -1:
                        c.execute("DELETE FROM permisos WHERE persona=-1")
                        c.execute("INSERT INTO permisos VALUES(?,-1)", (chat,))
                        return (
                            "Grupo autorizado. Solo registraré mensajes de miembros vinculados. "
                            + HELP
                        )
                return (
                    "Vincula tu usuario desde la aplicación local de Nexus con /vincular CODIGO."
                    if chat == user
                    else ""
                )
        if (
            chat < 0
            and not cmd.startswith("/")
            and m.get("reply_to_message", {}).get("from", {}).get("id") != self.ident
        ):
            return ""
        txt = re.sub(r"^/nexus\s+", "", cmd)
        kind = "text"
        obj = m.get("voice") or m.get("audio")
        if obj:
            kind = "voice"
        elif m.get("photo"):
            kind, obj = "photo", m["photo"][-1]
        elif m.get("document", {}).get("mime_type", "") in (
            "image/png",
            "image/jpeg",
            "image/webp",
        ):
            kind, obj = "photo", m["document"]
        elif not txt:
            return "Usa texto, voz, una foto o un archivo PNG/JPG."
        fingerprint = None
        if obj:
            if obj.get("duration", 0) > 120 or obj.get("file_size", 0) > MAX:
                return "Máximo 120 segundos y 12 MB."
            try:
                raw = self.download(obj)
                fingerprint = hashlib.sha256(raw).hexdigest()
                txt = (voice if kind == "voice" else photo)(raw)
                if not txt.strip():
                    return (
                        "No reconocí el archivo. Prueba con texto o una foto más clara."
                    )
            except Exception:
                return "No pude procesarlo. Revisa el modelo de voz o Tesseract con español, o envía el movimiento por texto."
        with self.db.lock() as c:
            if self.access(c, chat, user) != p:
                return ""
            d, rev = self.db.read(c)
            reply = self.act(c, chat, user, p, m, d, rev, txt, kind, fingerprint)
            c.execute("INSERT INTO recibidos VALUES(?,?,?)", (*key, reply))
            return reply

    def act(self, c, chat, user, p, m, d, rev, txt, kind, fingerprint):
        ids = (chat, user)
        session = c.execute(
            "SELECT datos FROM sesiones WHERE chat=? AND usuario=? AND vence>?",
            (*ids, time.time()),
        ).fetchone()
        if txt in ("/ayuda", "/start", "/nexus"):
            return HELP
        if txt == "/cuentas":
            return names(d)
        q = clean(txt).strip()
        h = day(m["date"])
        if kind != "photo":
            if q.startswith("/avisos"):
                return avisos.config(c, user, q, chat == user)
            if (
                re.search(r"\b(cuotas|meses sin intereses)\b", q)
                and not q.startswith("/")
                and not is_query(q)
            ):
                return "Para no duplicar una compra diferida usa /cuotas. No registré el mensaje."
            if q == "/cuotas":
                return cuotas.help_text(d, h)
            if chat < 0 and q.startswith(("/preferencias", "/recordar", "/olvidar")):
                return "Gestiona tus preferencias por privado."
            cmd = pref.command(c, user, q, d)
            if cmd:
                return cmd
            if not q.startswith("/cuotas ") and (is_query(q) or q == "/resumen"):
                return query(q, d, h, p)
        c.execute("DELETE FROM sesiones WHERE chat=? AND usuario=?", ids)
        if clean(txt) in ("/cancelar", "cancelar", "no"):
            return "Borrador cancelado."

        def pending(x, field, msg):
            x["field"] = field
            c.execute(
                "INSERT OR REPLACE INTO sesiones VALUES(?,?,?,?)",
                (*ids, time.time() + 900, json.dumps(x)),
            )
            return msg + "\n/cancelar para descartar."

        accept = False
        if session:
            x = json.loads(session[0])
            if kind != "text":
                return pending(
                    x,
                    x["field"],
                    "Ya hay un borrador. Responde por texto o cancela primero.",
                )
            if x["field"] == "card":
                if q == "/crear" and x.get("allow_create"):
                    x["create"] = True
                else:
                    reason = cuotas.select(x, d, txt)
                    if reason:
                        return pending(x, "card", reason)
            elif x["field"] == "ok":
                if q.startswith("/detalle ") and not x.get("items"):
                    x["name"] = txt.split(" ", 1)[1].strip()[:145]
                    x["described"] = True
                    return pending(
                        x,
                        "ok",
                        "Descripción actualizada: "
                        + x["name"]
                        + "\nPara guardar usa /confirmar.",
                    )
                if clean(txt) not in ("si", "confirmar", "/confirmar"):
                    return pending(
                        x,
                        "ok",
                        "Confirma con /confirmar o descarta y envía el movimiento corregido.",
                    )
                accept = True
            else:
                fill(x, txt, d)
        else:
            if (txt.startswith("/") and not q.startswith("/cuotas ")) or clean(txt) in (
                "si",
                "confirmar",
            ):
                return "Sin borrador activo. " + HELP
            if kind == "text" and re.search(
                r"\b(no|cancelado|rechazado|pendiente|fallido)\b", clean(txt)
            ):
                return "No registrado. Envía solo operaciones completadas."
            if kind == "text" and (
                "?" in txt or re.search(r"\b(cuanto|cuantos|saldo)\b", clean(txt))
            ):
                return "Consulta con /resumen o /cuentas."
            if kind == "photo" and re.search(
                r"\b(rechazada|fallida|pendiente|anulada|cancelada|rechazado)\b",
                clean(txt),
            ):
                return "La imagen parece indicar una operación pendiente o fallida. No la registré."
            if fingerprint and any(r.get("archivo") == fingerprint for r in d["tx"]):
                return "Este archivo ya se registró. No lo duplico."
            if q.startswith("/cuotas "):
                try:
                    x = cuotas.draft(txt, d, h)
                except ValueError as issue:
                    return str(issue)
                reason = cuotas.select(x, d)
                if reason:
                    return pending(x, "card", reason)
            else:
                caption = m.get("caption", "")
                x = parse(txt, d, m["date"], kind, caption)
                pref.enrich(x, txt, caption, d, c, user, p)
                if (
                    kind == "photo"
                    and x.get("items")
                    and all(z[2] != None for z in x["items"])
                ):
                    x["c"], x["s"] = 1, 0
            x["file"] = fingerprint
        if x.get("create"):
            if any(clean(a["name"]) == clean(x["card"]) for a in d["accounts"]):
                return "La tarjeta ya existe. Repite el comando para usarla. No se guardó la compra."
            x["a"] = len(d["accounts"])
            d["accounts"].append(
                dict(
                    name=x["card"],
                    bank="Tarjeta manual",
                    cur="USD",
                    type=3,
                    start=0,
                    person=p,
                )
            )
        field, msg = question(x, d)
        if field:
            return pending(x, field, msg)
        a = d["accounts"][x["a"]]
        to = x["to"] if x["t"] == 2 else -1
        label = d["cats"][x["c"]][3].split("|")[x["s"]]
        detail = f"{TYPES[x['t']]} · {x['v']:,.2f} {a['cur']}\n{x['date']} · {label}\n{a['name']}"
        if to >= 0:
            dest = d["accounts"][to]
            val = (
                x["v"]
                if a["cur"] == dest["cur"]
                else x["v"] * (x["rate"] if a["cur"] == "USD" else 1 / x["rate"])
            )
            detail += f" → {dest['name']} ({val:,.2f} {dest['cur']})"
        if x.get("items"):
            detail = detail.replace(" · " + label, " · Factura desglosada")
        if x.get("hint"):
            detail += "\nPreferencia personal: " + x["hint"]
        if x.get("plan"):
            plan = pref.plan(x["v"], *x["plan"])
            if x.get("create"):
                detail += (
                    "\nNueva tarjeta USD · "
                    + ["Camilo", "Diana"][p]
                    + " · saldo inicial 0"
                )
            detail += f"\n{len(plan)} cuotas desde {x['plan'][2]} · primera {plan[0][2]:.2f} USD · intereses {sum(z[3] for z in plan):.2f} USD"
            detail += f"\nTotal estimado {sum(z[2] for z in plan):.2f} USD · última cuota {plan[-1][2]:.2f} USD"
        if (
            x["kind"] == "photo"
            and to >= 0
            and x["name"] == "Comprobante de transferencia"
        ):
            x["name"] = (
                f"Transferencia de {a['name']} a {dest['name']} · {x['v']:.2f} {a['cur']}"
            )
        if x["kind"] == "voice":
            if not x.get("described"):
                original = x.get("name", "")
                concept = x.get("merchant", "").title()
                extra = re.search(
                    r"\b(?:para|por|desde|hacia|hasta) .+", original, re.I
                )
                descriptor = " · ".join(
                    v for v in [concept, extra[0][:75] if extra else ""] if v
                )
                x["name"] = " · ".join(
                    v
                    for v in [label, descriptor, a["name"], f"{x['v']:,.2f} {a['cur']}"]
                    if v
                )
                if original:
                    detail += "\nTranscripción para revisar: " + original
                x["described"] = True
        if x.get("name"):
            detail += "\n" + x["name"]
        if x.get("items"):
            detail += "\n" + "\n".join(
                f"• {name}: {v:.2f} · {lbl}"
                for name, v, cc, ss, lbl in pref.split_items(x, d)
            )
        if x.get("warn"):
            detail += "\n" + x["warn"]
        same = [
            z for z in d["tx"] if all(z.get(k) == x[k] for k in ("t", "v", "a", "date"))
        ]
        if x["file"] and any(r.get("archivo") == x["file"] for r in d["tx"]):
            return "Este archivo ya se registró."
        if x["t"] == 2 and d["accounts"][to]["type"] in (3, 4):
            detail += "\nSolo capital. Registra los intereses por separado."
        if (
            same
            and (not accept or len(same) != x.get("count"))
            or (not accept and x["review"])
        ):
            x["count"] = len(same)
            return pending(
                x,
                "ok",
                ("Posible duplicado.\n" if same else "")
                + detail
                + (
                    "\n/detalle texto para cambiar la descripción"
                    if not x.get("items")
                    else ""
                )
                + "\n¿Guardar? /confirmar",
            )
        row = {k: x[k] for k in ("date", "v", "a", "c", "s", "t", "rate")}
        row.update(
            id=str(uuid.uuid4()),
            name=x["name"] or label + " · Telegram",
            to=to,
            p=p,
            archivo=x["file"],
            fuente=x["kind"],
        )
        if x.get("plan"):
            pref.installments(d, row, *x["plan"])
        else:
            pref.commit(d, row, x)
        detail += pref.learn(c, user, x, p, d)
        self.db.write(c, d, rev)
        return "✅ Guardado · " + ["Camilo", "Diana"][p] + "\n" + detail

    def run(self):
        while not self.stop.is_set():
            try:
                me = self.api("getMe")
                self.ident = me["id"]
                self.status("Conectado · @" + me["username"])
                with self.db.lock() as c:
                    row = c.execute(
                        "SELECT ultimo FROM estado WHERE bot=?", (self.ident,)
                    ).fetchone()
                offset = row[0] if row else 0
                last_check = 0
                while not self.stop.is_set():
                    if time.monotonic() - last_check > 120:
                        last_check = time.monotonic()
                        try:
                            avisos.tick(self)
                        except Exception:
                            self.status("Avisos en pausa. Revisa los datos.")
                    updates = self.api(
                        "getUpdates",
                        timeout=25,
                        offset=offset,
                        allowed_updates=["message"],
                    )
                    for u in updates:
                        if self.stop.is_set():
                            return
                        try:
                            reply = self.process(u)
                        except Exception:
                            reply = (
                                "No pude registrar esa operación. Revisa Nexus y usa /cancelar."
                                if u.get("message")
                                else ""
                            )
                        if reply:
                            try:
                                self.api(
                                    "sendMessage",
                                    chat_id=u["message"]["chat"]["id"],
                                    text=reply[:4000],
                                )
                            except urllib.error.HTTPError as err:
                                if err.code not in (400, 403):
                                    raise
                        offset = u["update_id"] + 1
                        with self.db.lock() as c:
                            c.execute(
                                "INSERT OR REPLACE INTO estado VALUES(?,?)",
                                (self.ident, offset),
                            )
                            c.execute(
                                "DELETE FROM recibidos WHERE bot=? AND msg<?",
                                (self.ident, offset - 100),
                            )
                            c.execute(
                                "DELETE FROM sesiones WHERE vence<?", (time.time(),)
                            )
            except Exception as e:
                code = getattr(e, "code", 0)
                self.status(
                    {
                        401: "Token inválido. Sustituye el token y reinicia.",
                        404: "Token no válido.",
                        409: "Conflicto de bot. Cierra otras instancias o revisa el webhook.",
                    }.get(code, "Sin conexión a Telegram. Reintentando…")
                )
                self.stop.wait(8)
