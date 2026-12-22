import ctypes as ct
import opciones
import os, re, sys, threading, queue, webbrowser
import tkinter as tk
from tkinter import messagebox
from registro import Store, HOME, ROOT
from telegram_nexus import Bot
from servidor import start


class Blob(ct.Structure):
    _fields_ = [("size", ct.c_uint32), ("data", ct.c_void_p)]


def protect(raw, decode=False):
    buf = ct.create_string_buffer(raw)
    src = Blob(len(raw), ct.addressof(buf))
    out = Blob()
    fn = (
        ct.windll.crypt32.CryptUnprotectData
        if decode
        else ct.windll.crypt32.CryptProtectData
    )
    if not fn(ct.byref(src), None, None, None, None, 1, ct.byref(out)):
        raise OSError("No se pudo acceder al secreto local")
    try:
        return ct.string_at(out.data, out.size)
    finally:
        ct.windll.kernel32.LocalFree(ct.c_void_p(out.data))


def main():
    if "--test-voice" in sys.argv:
        from medios import voice
        assert "20" in voice((ROOT / "pruebas" / "voz.ogg").read_bytes())
        return
    if "--demo" in sys.argv or "--demo-test" in sys.argv:
        from demo import launch

        return launch("--demo-test" in sys.argv)
    root = tk.Tk()
    root.title("Nexus Finanzas 0.2   /   Telegram")
    root.configure(bg="#f2f5fa")
    root.geometry("680x750")
    root.option_add("*Font", "{Segoe UI} 10")
    db = Store()
    if "--test" not in sys.argv:
        ct.windll.kernel32.CreateMutexW.restype = ct.c_void_p
        handle = ct.windll.kernel32.CreateMutexW(None, False, "Local\\NexusFinanzas02")
        if ct.windll.kernel32.GetLastError() == 183:
            messagebox.showinfo("Nexus", "Nexus ya se está ejecutando.")
            return
    server = start(db)
    messages = queue.Queue()
    keyfile = HOME / "telegram.dpapi"
    bot = Bot(db, status=messages.put)

    def label(text, size=10, bold=False):
        w = tk.Label(
            root,
            text=text,
            bg="#f2f5fa",
            fg="#162447",
            justify="left",
            anchor="w",
            wraplength=585,
            font=("Segoe UI", size, "bold" if bold else "normal"),
        )
        w.pack(fill="x", padx=24, pady=4)
        return w

    def button(parent, text, fn):
        b = tk.Button(
            parent,
            text=text,
            bg="#574add",
            fg="white",
            relief="flat",
            bd=0,
            command=fn,
            cursor="hand2",
            padx=12,
            pady=8,
        )
        b.pack(side="left", padx=3)
        return b

    def bar():
        frame = tk.Frame(root, bg="#f2f5fa")
        frame.pack(fill="x", padx=20, pady=7)
        return frame

    def download_voice():
        if not messagebox.askyesno(
            "Whisper",
            "¿Descargar Whisper small desde Hugging Face? Aproximadamente 484 MB. No se envían audios.",
        ):
            return

        def prepare():
            try:
                from faster_whisper import WhisperModel

                WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4)
                root.after(
                    0,
                    lambda: messagebox.showinfo(
                        "Voz", "Modelo disponible en el equipo."
                    ),
                )
            except Exception:
                root.after(
                    0,
                    lambda: messagebox.showerror(
                        "Voz",
                        "No se pudo preparar Whisper. Verifica la conexión y las dependencias.",
                    ),
                )

        threading.Thread(target=prepare, daemon=True).start()

    def say(t):
        status.config(text=t)
        root.title(
            "Nexus Finanzas 0.2   /   "
            + ("Conectado" if t.startswith("Conectado") else "Telegram")
        )

    def launch():
        if getattr(bot, "started", False):
            return
        bot.started = True
        say("Consultando a Telegram…")
        threading.Thread(target=bot.run, daemon=True).start()

    def connect():
        value = token.get().strip()
        if not re.fullmatch(r"\d{5,16}:[A-Za-z0-9_-]{25,100}", value):
            return messagebox.showerror(
                "Token", "Pega solo el token entregado por BotFather."
            )
        try:
            keyfile.write_bytes(protect(value.encode()))
        except OSError:
            return messagebox.showerror("Token", "No se pudo proteger el token.")
        token.delete(0, "end")
        if getattr(bot, "started", False):
            return messagebox.showinfo(
                "Token actualizado",
                "Cierra Nexus y vuelve a abrirlo para cambiar de bot.",
            )
        bot.token = value
        launch()

    def invite(p):
        if not bot.ident:
            return messagebox.showinfo(
                "Vinculación", "Conecta primero el bot y espera el nombre de usuario."
            )
        text = ("/grupo " if p == -1 else "/vincular ") + bot.invite(p)
        code.set(text)
        root.clipboard_clear()
        root.clipboard_append(text)
        hint.config(
            text="Copiado. Pégalo en "
            + (
                "el grupo privado desde tu usuario vinculado."
                if p == -1
                else "el chat privado del bot desde la cuenta de "
                + ["Camilo", "Diana"][p]
                + "."
            )
        )

    def update():
        while not messages.empty():
            say(messages.get())
        with db.lock() as c:
            roles = {r[0] for r in c.execute("SELECT persona FROM permisos")}
        roleslabel.config(
            text="Vinculados: "
            + (
                ", ".join(
                    n
                    for i, n in [(0, "Camilo"), (1, "Diana"), (-1, "Grupo")]
                    if i in roles
                )
                or "ninguno"
            )
        )
        root.after(1800, update)

    def revoke():
        if messagebox.askyesno(
            "Accesos",
            "¿Desvincular a todos los usuarios y al grupo? No borra movimientos.",
        ):
            with db.lock() as c:
                c.execute("DELETE FROM permisos")
                c.execute("DELETE FROM sesiones")
                c.execute("DELETE FROM avisos")
            with bot.guard:
                bot.codes.clear()
            code.set("")

    def stop():
        bot.stop.set()
        server.shutdown()
        server.server_close()
        root.destroy()

    tk.Label(
        root,
        text="  NEXUS    /    Finanzas y Telegram",
        anchor="w",
        bg="#161d3b",
        fg="white",
        font=("Segoe UI", 17, "bold"),
        pady=16,
    ).pack(fill="x")
    label("1    Conecta tu bot", 13, True)
    label(
        "Crea el bot con /newbot en @BotFather. Pega el token aquí. Se protege con tu perfil de Windows."
    )
    row = bar()
    token = tk.Entry(row, show="●", width=42, relief="flat", font=("Segoe UI", 12))
    token.pack(side="left", fill="x", expand=True, ipady=6)
    button(row, "Guardar y conectar", connect)
    status = label("Sin token. Puedes abrir el panel local.", 10, True)
    label("2    Vincula a cada persona por separado", 13, True)
    label(
        "Pulsa un nombre para copiar un comando de un solo uso. Caduca a los 10 minutos. El grupo es opcional."
    )
    row = bar()
    for p, n in [(0, "Camilo"), (1, "Diana"), (-1, "Grupo privado")]:
        button(row, n, lambda p=p: invite(p))
    button(row, "Revocar accesos", revoke)
    code = tk.StringVar()
    tk.Entry(root, textvariable=code, state="readonly", font=("Consolas", 12)).pack(
        fill="x", padx=24, pady=5
    )
    hint = label("Los códigos personales se envían en privado, nunca al grupo.")
    roleslabel = label("", 10, True)
    label("3    Abre tu hogar", 13, True)
    label(
        "Nexus 0.2 · Usa /preferencias y /avisos en privado. Mantén esta ventana abierta o minimizada."
    )
    row = bar()
    button(row, "Abrir panel", lambda: webbrowser.open("http://" + server.host))
    button(row, "Copia local", lambda: (db.backup(), os.startfile(HOME)))
    button(
        row, "Guía paso a paso", lambda: webbrowser.open((ROOT / "Guia.html").as_uri())
    )
    button(row, "BotFather", lambda: webbrowser.open("https://t.me/BotFather"))
    label(
        "Solo el procesamiento es local. Los mensajes y archivos enviados a Telegram pasan por sus servidores."
    )
    row = bar()
    button(row, "Vista móvil", lambda: opciones.mobile(root, db))
    button(row, "Inicio con Windows", opciones.startup)
    button(row, "Preparar voz", download_voice)
    if "--minimizado" in sys.argv:
        root.iconify()
    if keyfile.exists() and "--test" not in sys.argv:
        try:
            bot.token = protect(keyfile.read_bytes(), True).decode()
            launch()
        except Exception:
            say("No se pudo abrir el token. Vuelve a introducirlo.")
    root.protocol("WM_DELETE_WINDOW", stop)
    update()
    if "--test" in sys.argv:
        root.after(700, stop)
    root.mainloop()


if __name__ == "__main__":
    main()
