import tkinter as tk
from tkinter import messagebox, simpledialog
import os, sys, socket
from pathlib import Path
import movil


def startup():
    import winreg

    with winreg.CreateKey(
        winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run"
    ) as key:
        try:
            val = winreg.QueryValueEx(key, "NexusFinanzas")[0]
        except FileNotFoundError:
            val = None
        if val and messagebox.askyesno(
            "Nexus", "¿Desactivar el inicio al entrar a Windows?"
        ):
            winreg.DeleteValue(key, "NexusFinanzas")
        elif not val and messagebox.askyesno(
            "Nexus", "¿Abrir Nexus al iniciar sesión en Windows con este usuario?"
        ):
            exe = Path(sys.executable).with_name("pythonw.exe")
            script = Path(__file__).resolve().with_name("Nexus.py")
            winreg.SetValueEx(
                key,
                "NexusFinanzas",
                0,
                winreg.REG_SZ,
                (
                    f'"{sys.executable}" --minimizado'
                    if getattr(sys, "frozen", False)
                    else f'"{exe}" "{script}" --minimizado'
                ),
            )


def mobile(root, db):
    addresses = [
        ip
        for ip in socket.gethostbyname_ex(socket.gethostname())[2]
        if not ip.startswith("127.")
    ]
    ip = simpledialog.askstring(
        "Vista móvil · 15 minutos",
        "Usa solo tu Wi-Fi privada. IP local del PC (IPv4):",
        initialvalue=addresses[0] if addresses else "",
    )
    if not ip:
        return
    try:
        srv, fp = movil.start(db, ip)
    except Exception:
        return messagebox.showerror(
            "Nexus", "Comprueba la IP de tu Wi-Fi y la instalación de cryptography."
        )
    win = tk.Toplevel(root)
    win.title("Nexus · Acceso móvil")
    win.transient(root)
    info = f"https://{ip}:{srv.server_port}/\n\nClave temporal: {srv.key}\n\nSHA-256\n{fp[:48]}\n{fp[48:]}"
    tk.Label(
        win,
        text="Solo lectura · 15 minutos · Cierra esta ventana para desconectar",
        pady=16,
        padx=14,
    ).pack()
    tk.Label(
        win,
        text=info,
        font=("Consolas", 12),
        bg="#181f42",
        fg="white",
        padx=18,
        pady=22,
    ).pack(fill="x")
    tk.Label(
        win,
        text="El certificado es local. Verifica toda la huella en el móvil. Si no puedes verificarla, no continúes.",
        wraplength=430,
        pady=14,
    ).pack()

    def close():
        srv.key = os.urandom(24).hex()
        srv.shutdown()
        srv.server_close()
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", close)
    tk.Button(win, text="Desconectar", command=close).pack(pady=10)
    win.after(900000, close)
