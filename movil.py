"""Panel temporal de lectura para una Wi-Fi privada. No comparte la base completa."""

import secrets, socket, ssl, tempfile, threading, time, ipaddress, json, hashlib
from pathlib import Path
from datetime import datetime, timezone, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from consultas import resumen, vencen, fondos, usd


def snapshot(d, h):
    first = h.replace(day=1)
    tx = [x for x in d["tx"] if str(first) <= x["date"] <= str(h)]
    by = {}
    for x in tx:
        if x["t"] == 0:
            name = d["cats"][x["c"]][0]
            by[name] = by.get(name, 0) + usd(x, d)
    return dict(
        resumen=resumen(d, first, h),
        gastos=sorted(by.items(), key=lambda z: -z[1]),
        saldos=[[a["name"], v, a["cur"]] for a, v in zip(d["accounts"], fondos(d, h))],
        pagos=[[str(dt), n, v] for dt, n, v in vencen(d, h, 31)],
    )


HTML = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Nexus · Hogar</title>
<style>body{background:#101932;color:#edf4ff;margin:6% auto;max-width:580px;font:16px system-ui;padding:18px}h1{color:#85eed5}small{color:#9eaccc}input,button,section{border:0;padding:14px;border-radius:14px;background:#222f50;color:white;font:inherit;margin:5px 0;box-sizing:border-box}input{width:100%}button,#summary{background:#6254d7}section{white-space:pre-line;line-height:1.8}b{float:right;color:#94e6df}progress{width:100%;accent-color:#40c4ab}</style>
<h1>Nexus</h1><small>HOGAR    /    SOLO LECTURA</small><p>Verifica la huella del certificado en el PC antes de escribir la clave.</p>
<form><input type=password placeholder="Clave temporal" autocomplete=off><button>Consultar</button></form><main></main>
<script>
document.querySelector('form').onsubmit=async e=>{e.preventDefault()
const main=document.querySelector('main');main.textContent='Consultando…'
try{let r=await fetch('/ver',{method:'POST',headers:{'X-Nexus':document.querySelector('input').value.trim()}})
if(!r.ok)throw Error()
let d=await r.json();main.textContent=''
function el(tag,text,parent=main){let n=document.createElement(tag);n.textContent=text;parent.append(n);return n}
el('section',d.resumen).id='summary'
for(let [title,rows] of [['Gastos del mes',d.gastos],['Saldos',d.saldos],['Pagos previstos',d.pagos]]){
el('h3',title);if(!rows.length)el('small','Sin registros')
for(let [n,v,c] of rows){let box=el('section',typeof v==='string'?n+' · '+v:n);el('b',typeof v==='string'?c.toFixed(2)+' USD':v.toFixed(2)+' '+(c||'USD'),box);if(rows===d.gastos){let bar=el('progress','',box);bar.max=rows[0][1]||1;bar.value=v}}}
document.querySelector('button').textContent='Actualizar'}catch{main.textContent='Comprueba la clave o vuelve a abrir el acceso desde el PC.'}}
</script>"""


class Reader(BaseHTTPRequestHandler):
    timeout = 8

    def handle(self):
        try:
            super().handle()
        except (ConnectionError, ssl.SSLError, TimeoutError):
            pass

    def log_message(self, *args):
        pass

    def send(self, body, mime):
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body.encode())

    def do_GET(self):
        if self.path != "/":
            return self.send_error(404)
        self.send(HTML, "text/html")

    def do_POST(self):
        if (
            self.path != "/ver"
            or time.monotonic() > self.server.until
            or not secrets.compare_digest(
                self.headers.get("X-Nexus", "").encode(), self.server.key.encode()
            )
        ):
            return self.send_error(403)
        with self.server.db.lock() as c:
            d, _ = self.server.db.read(c)
        self.send(
            json.dumps(snapshot(d, datetime.now(timezone(timedelta(hours=-5))).date())),
            "application/json",
        )


def start(db, ip):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec

    ip = ipaddress.IPv4Address(ip)
    if not any(
        ip in ipaddress.ip_network(net)
        for net in ["192.168.0.0/16", "172.16.0.0/12", "10.0.0.0/8", "127.0.0.0/8"]
    ):
        raise ValueError()
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "Nexus local")])
    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(hours=1))
        .add_extension(
            x509.SubjectAlternativeName([x509.IPAddress(ip)]), critical=False
        )
        .sign(key, hashes.SHA256())
    )
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "server.pem"
        f.write_bytes(
            cert.public_bytes(serialization.Encoding.PEM)
            + key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            )
        )
        ctx.load_cert_chain(str(f))
    srv = ThreadingHTTPServer((str(ip), 0), Reader)
    srv.socket = ctx.wrap_socket(
        srv.socket, server_side=True, do_handshake_on_connect=False
    )
    srv.db = db
    srv.key = secrets.token_hex(8)
    srv.until = time.monotonic() + 900
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, cert.fingerprint(hashes.SHA256()).hex(":").upper()
