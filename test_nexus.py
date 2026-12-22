import unittest, tempfile, time, json, urllib.request, urllib.error
from pathlib import Path
from registro import Store, ROOT
from telegram_nexus import Bot
import servidor


class NexusTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Store(Path(tmp.name))
        self.bot = Bot(self.db)
        self.bot.ident = 42
        self.n = 0
        self.msg("/vincular " + self.bot.invite(0))

    def msg(self, text="", user=1, chat=None, file=None):
        self.n += 1
        m = {
            "from": {"id": user},
            "chat": {"id": chat or user},
            "date": int(time.time()),
            "text": text,
        }
        if file:
            self.bot.download = lambda obj: (ROOT / "pruebas" / file).read_bytes()
            if file.endswith("ogg"):
                m["voice"] = {"file_id": "ejemplo"}
            else:
                m["photo"] = [{"file_id": "ejemplo"}]
        self.last = {"message": m, "update_id": self.n}
        return self.bot.process(self.last)

    def data(self):
        with self.db.lock() as c:
            return self.db.read(c)[0]["tx"]

    def test_privacidad(self):
        self.msg("Gasté 12 en taxi con Pichincha", 2)
        self.msg("/nexus Gasté 12 en taxi con Pichincha", chat=-7)
        self.assertEqual(self.data(), [])
        self.msg("/grupo " + self.bot.invite(-1), chat=-7)
        self.msg("/nexus Gasté 12 en taxi con Pichincha", 2, -7)
        self.assertEqual(self.data(), [])
        self.msg("/nexus Gasté 12 en taxi con Pichincha", chat=-7)
        self.assertEqual(len(self.data()), 1)

    def test_aclaracion(self):
        self.assertIn("cuenta", self.msg("Gasté 14 en taxi"))
        self.bot.process(self.last)
        self.msg("Pichincha")
        self.bot.process(self.last)
        self.assertEqual(len(self.data()), 1)
        self.assertIn("duplicado", self.msg("Gasté 14 en taxi con Pichincha"))
        self.msg("/cancelar")
        self.assertEqual(self.data()[0]["v"], 14)
        self.msg("/vincular " + self.bot.invite(1), 2)
        self.msg("Recibí 2.000,50 de sueldo en Guayaquil", 2)
        self.assertEqual(self.data()[1]["v"], 2000.50)
        self.assertEqual(self.data()[1]["p"], 1)

    def test_cambio(self):
        self.assertIn("COP", self.msg("Transferí 10 de Pichincha a Nequi"))
        self.msg("4100")
        self.msg("/confirmar")
        self.assertEqual(self.data()[0]["to"], 3)

    def test_medios(self):
        for f, v, t in [
            ("factura.jpg", 12.5, 0),
            ("transferencia.jpg", 45.8, 2),
            ("voz.ogg", 20, 0),
        ]:
            r = self.msg(file=f)
            print(f, r)
            self.assertIn("/confirmar", r)
            self.msg("/confirmar")
            if f == "factura.jpg":
                self.assertEqual([z["v"] for z in self.data()], [5.2, 7.3])
                self.assertAlmostEqual(sum(z["v"] for z in self.data()), v)
            else:
                self.assertEqual(self.data()[-1]["v"], v)
            self.assertEqual(self.data()[-1]["t"], t)
            self.assertIn("ya se registró", self.msg(file=f))

    def test_conflicto(self):
        server = servidor.start(self.db)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        host = "http://" + server.host
        url = host + "/data"
        data = json.load(urllib.request.urlopen(url))
        post = urllib.request.Request(
            url,
            data=json.dumps(data["data"]).encode(),
            headers={
                "Origin": host,
                "Content-Type": "application/json",
                "If-Match": "1",
            },
        )
        self.assertEqual(urllib.request.urlopen(post).status, 200)
        self.msg("Gasté 14 en taxi con Pichincha")
        with self.assertRaises(urllib.error.HTTPError) as err:
            urllib.request.urlopen(post)
        self.assertEqual(err.exception.code, 409)
        err.exception.close()
        self.assertEqual(len(json.load(urllib.request.urlopen(url))["data"]["tx"]), 1)

    def test_preguntas(self):
        self.msg("Gasté 14 en taxi con Pichincha")
        self.msg("Compré 18 en Supermaxi con efectivo")
        self.msg("/vincular " + self.bot.invite(1), 2)
        self.msg("Gasté 50 en farmacia con Guayaquil", 2)
        for q, val in [
            ("¿Cuánto gastamos en transporte este mes?", 14),
            ("¿Cuánto gastó Diana en salud?", 50),
            ("¿Cuánto gasté en salud?", 0),
            ("¿Cuánto gastamos en comida en casa?", 18),
            ("Mis gastos de los últimos 30 días", 32),
            ("¿Cuánto gastamos en Uber el mes pasado?", 0),
        ]:
            answer = self.msg(q)
            self.assertIn(f"{val:.2f} USD", answer, q + " " + answer)
        self.assertEqual(len(self.data()), 3)
        self.msg("Gasté 17 en taxi")
        self.msg("¿Cuánto gastamos en transporte?")
        self.msg("efectivo")
        self.assertEqual(len(self.data()), 4)

    def test_reglas(self):
        self.msg("Gasté 12 en Supermaxi con Pichincha")
        self.msg("Gasté 24 en Supermaxi con Pichincha")
        self.assertIn("supermaxi", self.msg("/preferencias"))
        self.assertIn("Ahorros Camilo", self.msg("Gasté 15 en Supermaxi"))
        self.msg("/confirmar")
        self.assertEqual(self.data()[-1]["a"], 0)
        self.msg("/vincular " + self.bot.invite(1), 2)
        self.assertIn("cuenta", self.msg("Gasté 10 en Supermaxi", 2))
        self.msg("/olvidar supermaxi")
        self.assertIn("cuenta", self.msg("Gasté 2 en Supermaxi"))

    def test_plan(self):
        from datetime import date, timedelta

        with self.db.lock() as c:
            d, rev = self.db.read(c)
            d["accounts"].append(
                dict(name="Visa", bank="Tarjeta", cur="USD", type=3, start=0, person=0)
            )
            self.db.write(c, d, rev)
        first = date.today() + timedelta(days=30)
        res = self.msg(f"/cuotas 350 | 6 | 12 | {first} | Visa | ropa | Abrigo")
        self.assertIn("/confirmar", res)
        self.msg("/confirmar")
        with self.db.lock() as c:
            d, _ = self.db.read(c)
        self.assertEqual(len(d["bills"]), 6)
        self.assertAlmostEqual(sum(b["v"] - b["interest"] for b in d["bills"]), 350)
        self.assertEqual(len(self.data()), 1)

    def test_informes(self):
        import avisos
        from datetime import date

        self.msg("Gasté 14 en taxi con Pichincha")
        self.msg("/avisos todo")
        sent = []
        self.bot.api = lambda *a, **kw: sent.append(kw["text"])
        avisos.tick(self.bot)
        n = len(sent)
        avisos.tick(self.bot)
        self.assertEqual(n, len(sent))
        with self.db.lock() as c:
            d, _ = self.db.read(c)
        d["budgets"][2] = 15
        self.assertTrue(
            list(
                avisos.notifications(
                    d, "presupuestos", date.fromisoformat(self.data()[0]["date"])
                )
            )
        )
        self.msg("/avisos nada")

    def test_movil(self):
        import movil, ssl, hashlib

        srv, fp = movil.start(self.db, "127.0.0.1")
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        url = f"https://127.0.0.1:{srv.server_port}"
        pem = ssl.get_server_certificate(("127.0.0.1", srv.server_port))
        self.assertEqual(
            hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest().upper(),
            fp.replace(":", ""),
        )
        ctx = ssl.create_default_context(cadata=pem)
        req = urllib.request.Request(url + "/ver", data=b"")
        with self.assertRaises(urllib.error.HTTPError) as err:
            urllib.request.urlopen(req, context=ctx)
        self.assertEqual(err.exception.code, 403)
        err.exception.close()
        req.add_header("X-Nexus", srv.key)
        with urllib.request.urlopen(req, context=ctx) as res:
            data = json.load(res)
        self.assertIn("saldos", data)
        self.assertNotIn("tx", data)

    def test_mixto(self):
        import preferencias
        from interpretar import parse

        t = "Supermaxi\nLeche 5.00\nAlimento perro 6.50\nTotal USD 11.50\nEfectivo"
        with self.db.lock() as c:
            d, _ = self.db.read(c)
            x = parse(t, d, time.time(), "photo")
            preferencias.enrich(x, t, "", d, c, 1, 0)
            self.assertEqual(len(x["items"]), 2)
            self.assertEqual(x["items"][1][2], "Mascotas")
            y = parse(t.replace("11.50", "15.00"), d, time.time(), "photo")
            preferencias.enrich(y, t, "", d, c, 1, 0)
            self.assertNotIn("items", y)
            self.assertIn("warn", y)

    def test_corregir(self):
        self.msg("Transferí 50 de Pichincha a Guayaquil")
        self.msg("/detalle Aporte del viaje")
        self.msg("/confirmar")
        self.assertEqual(self.data()[0]["name"], "Aporte del viaje")

    def test_sin_tarjeta(self):
        from datetime import date, timedelta

        first = date.today() + timedelta(days=30)
        cmd = f"/cuotas 350 | 6 | 12 | {first} | Visa | ropa | Abrigo" + chr(92)
        self.assertIn("/crear", self.msg(cmd))
        res = self.msg("/crear")
        print(res)
        self.assertIn("/confirmar", res)
        with self.db.lock() as c:
            self.assertEqual(len(self.db.read(c)[0]["accounts"]), 4)
        self.msg("/cancelar")
        self.assertFalse(self.data())
        self.msg(cmd)
        self.msg("/crear")
        self.msg("/confirmar")
        with self.db.lock() as c:
            d, _ = self.db.read(c)
        self.assertEqual(d["accounts"][-1]["name"], "Visa")
        self.assertEqual(d["tx"][0]["name"], "Abrigo")
        self.assertEqual(len(d["bills"]), 6)
        self.assertIn("número de lista", self.msg(cmd.replace("Visa", "Mastercard")))
        self.assertIn("/confirmar", self.msg("5"))

    def test_errores_cuotas(self):
        self.assertIn(
            "fecha", self.msg("/cuotas 10 | 3 | 12 | 2027-13-20 | Visa | ropa | Abrigo")
        )
        self.assertIn(
            "entre 1 y 120",
            self.msg("/cuotas 10 | 0 | 12 | 2027-01-20 | Visa | ropa | Abrigo"),
        )
