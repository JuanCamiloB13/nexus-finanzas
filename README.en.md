![Nexus Finanzas](docs/banner.png)

[Español](README.md) · [Windows download](https://github.com/JuanCamiloB13/nexus-finanzas/releases/latest) · [Architecture diagram](README.md#arquitectura) · [Full guide in Spanish](docs/guia.md)

# Nexus Finanzas

A local household finance app. Record purchases through a Telegram bot and explore spending, account balances and installment schedules in a browser. The interface and natural-language rules are in Spanish.

In the sample household, five transportation expenses add up to **USD 118.33** in November 2026. The assistant breaks that amount into USD 80.35 for fuel and USD 37.98 for taxis. The transaction history lets you check the underlying entries.

![Household dashboard with synthetic income and expense data](docs/panel.png)

## Try it without an account

1. Download the unsigned [Windows x64 installer](https://github.com/JuanCamiloB13/nexus-finanzas/releases/latest/download/Nexus-Setup.exe) and open **Nexus Demo**. Alternatively, extract the portable ZIP and run `NexusFinanzas.exe --demo`.
2. Explore 228 synthetic entries across 12 months. Dates follow the current month. Click a chart category to inspect individual purchases.
3. Open **Asistente** and ask *¿Cuánto gastamos en transporte el mes pasado?* to check last month's transportation spending.
4. Close the demo window to discard changes. **Nexus Finanzas** in the Start menu opens the persistent household instead.

The demo requires no Telegram account, Python installation, internet access or AI model download.

## How it works

- **Text** · Send *Gasté 14 en taxi*. The bot asks which account you used. Reply *Pichincha* to record the expense.
- **Voice** · Local Whisper transcription produces a draft for review. Try the [synthetic voice note](pruebas/voz.ogg).
- **Receipts** · Tesseract extracts the total and proposes line items only if they add up. Try the [sample receipt](pruebas/factura.jpg).
- **Transfers** · Moving money between household accounts preserves total cash. Try the [transfer example](pruebas/transferencia.jpg).
- **Preferences** · Matching purchases can suggest a personal account and category. Users can inspect, override or disable their own suggestions.
- **Credit** · Purchases count as spending once. Installment payments separate principal from interest. Estimates should be checked against actual statements.

![Spanish queries by category, date and household member](docs/consulta.png)

## Run from source

Windows x64 with Python 3.14 and Tkinter. Run `python Nexus.py --demo` for the offline demo. For all features, install Tesseract with Spanish language data and run the following commands.

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python medios.py
python -X utf8 -m unittest -v
python Nexus.py
~~~

The voice model requires a one-time download of approximately 484 MB. The installer includes Python. In the installed app, use **Preparar voz** to download the model. Tesseract is a separate installation.

For a live bot, create one through [BotFather](https://t.me/BotFather), enter the token only in the desktop app and choose **Guardar y conectar**. Select a household member and send the one-time pairing command in a private chat. The example roles are Camilo and Diana. Use **/cuentas** to verify access. See the [Spanish guide](docs/guia.md) for group setup, reports, account configuration and backups.

## Privacy and limits

The app stores persistent data in SQLite under the Windows user profile. It protects the token with Windows DPAPI. The database itself is unencrypted. Telegram handles messages and attachments externally. The bot requires internet access and a running host. OCR, speech recognition and rule-based queries run locally. No paid AI API or bank connection is required. The optional mobile dashboard provides temporary, read-only access over a private network.

The [test suite](test_nexus.py) uses temporary databases, simulated Telegram updates and real local media processing. See [Windows packaging](windows/README.md) for build steps.

[Juan Camilo Borras](https://github.com/JuanCamiloB13) · [LinkedIn](https://www.linkedin.com/in/camilo-borras/)
