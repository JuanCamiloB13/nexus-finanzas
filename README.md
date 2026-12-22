![Nexus Finanzas](docs/banner.png)

[English](README.en.md) · [Descargar para Windows](https://github.com/JuanCamiloB13/nexus-finanzas/releases/latest) · [Guía de instalación y uso](docs/guia.md) · [Arquitectura](#arquitectura)

# Nexus Finanzas

Una aplicación local para registrar gastos desde Telegram y entender a dónde va el dinero del hogar. Acepta texto, notas de voz y fotos de comprobantes. El panel permite explorar categorías, conciliar cuentas y planificar pagos en USD y COP.

**¿Cuánto gastamos en transporte en noviembre?** En el hogar ficticio de la captura, Nexus encuentra cinco registros por **118,33 USD**. El desglose distingue 80,35 en combustible y 37,98 en taxis. Puedes comprobar cada importe desde el historial.

![Panel de demostración con ingresos, gastos, ahorro, categorías y próximos pagos](docs/panel.png)

## Prueba la demo sin conectar Telegram

1. Descarga [Nexus-Setup.exe](https://github.com/JuanCamiloB13/nexus-finanzas/releases/latest/download/Nexus-Setup.exe) para Windows x64. El instalador es de uso personal y no está firmado digitalmente.
2. Abre **Nexus Demo**. Se generan 228 movimientos sintéticos en una base SQLite temporal, con 12 meses de historial y cinco cuentas. Las fechas se ajustan al mes de ejecución.
3. Selecciona una categoría del gráfico, abre una compra y cambia su importe. En **Asistente** pregunta «¿Cuánto gastamos en transporte el mes pasado?».
4. Cierra la ventana de la demo para descartar los cambios. El acceso **Nexus Finanzas** del menú Inicio abre el hogar persistente.

También puedes descomprimir el [ZIP portátil](https://github.com/JuanCamiloB13/nexus-finanzas/releases/latest/download/Nexus-Windows.zip) y ejecutar `NexusFinanzas.exe --demo`. Mantén la carpeta completa. La demo no necesita Python instalado, token, internet ni un modelo descargado.

## Del mensaje al registro

Estos ejemplos reproducen el flujo de la aplicación con datos ficticios. Los archivos de prueba están en [pruebas](pruebas/).

| Entrada en Telegram | Qué hace Nexus |
|---|---|
| «Gasté 14 en taxi» | Pregunta por la cuenta. Al responder «Pichincha» registra el gasto en Transporte. |
| [Nota de voz](pruebas/voz.ogg) | Whisper transcribe localmente. El bot propone 20 USD de combustible y espera confirmación. |
| [Factura](pruebas/factura.jpg) | Tesseract lee el total de 12,50 USD. Separa fruta y arroz si los precios suman el total. |
| [Transferencia](pruebas/transferencia.jpg) | Propone mover 45,80 USD entre cuentas del hogar sin sumarlos al gasto. |

> **Camilo** · Gasté 18 en Supermaxi.  
> **Nexus** · Mercado · Ahorros Camilo · 18,00 USD. ¿Guardar?  
> **Camilo** · /confirmar

La sugerencia se activa cuando dos registros compatibles coinciden en comercio, cuenta y subcategoría. Cada persona puede consultar, modificar o desactivar sus reglas.

![Consultas del hogar por período y persona](docs/consulta.png)

## Decisiones de diseño

- **Ingresos y gastos.** El resultado del período es la diferencia entre ambos. Una transferencia interna cambia saldos sin duplicar ingresos.
- **Crédito.** El consumo se registra el día de la compra. Al pagar una cuota se distingue el capital del gasto por intereses. Los calendarios son estimaciones que se deben conciliar con el extracto.
- **Moneda.** Cada movimiento conserva su tasa COP/USD. El patrimonio se calcula con la tasa manual vigente.
- **Consistencia.** El panel y el bot comparten una base SQLite. Una revisión de escritura impide que un formulario antiguo sobrescriba operaciones nuevas.
- **Privacidad.** La demo usa una carpeta temporal. El modo real guarda datos en el perfil local de Windows y protege el token con DPAPI. La base financiera no está cifrada por la aplicación.

<details>
<summary>Ver análisis por persona y categoría</summary>

![Comparación de ingresos y gastos por persona](docs/analisis.png)

</details>

## Arquitectura

~~~mermaid
flowchart LR
    A[Telegram] -->|Long polling| B[Bot en Python]
    B -->|Audio| C[Whisper local]
    B -->|Imagen| D[Tesseract OCR]
    C --> E[Interpretación y reglas]
    D --> E
    B -->|Texto| E
    E --> F{Validación}
    F -->|Faltan datos| B
    F -->|Registro válido| G[(SQLite)]
    G <--> H[Servidor local]
    H <--> I[Panel web]
    G --> J[Vista móvil HTTPS opcional]
    G --> K[Informes y avisos]
    K --> B
~~~

| Área | Código |
|---|---|
| Interpretación, preferencias y consultas en español | [interpretar.py](interpretar.py) · [preferencias.py](preferencias.py) · [consultas.py](consultas.py) |
| Bot, voz y OCR | [telegram_nexus.py](telegram_nexus.py) · [medios.py](medios.py) |
| Persistencia, cuotas e informes | [registro.py](registro.py) · [cuotas.py](cuotas.py) · [avisos.py](avisos.py) |
| Interfaz y acceso móvil | [index.html](index.html) · [servidor.py](servidor.py) · [movil.py](movil.py) |

## Desarrollo

Desde una terminal en Windows x64, con Python 3.14 y Tkinter, puedes ejecutar la demo directamente.

~~~powershell
python Nexus.py --demo
~~~

Para usar voz y OCR instala Tesseract con español y prepara el entorno. El modelo Whisper small se descarga una vez y requiere unos 484 MB adicionales.

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python medios.py
python -X utf8 -m unittest -v
python Nexus.py
~~~

Las [12 pruebas](test_nexus.py) usan bases temporales y mensajes simulados. Los motores de voz y OCR procesan los archivos sintéticos reales. Para crear el paquete, consulta [Windows](windows/README.md).

## Alcance

El bot requiere internet y que el equipo esté encendido. Telegram procesa los mensajes que le envías. El análisis se ejecuta en el equipo sin API de IA de pago. Las consultas usan reglas en español y pueden necesitar reformulación. No hay acceso bancario, transferencias reales ni sincronización con Google. Verifica cada propuesta antes de confirmarla. La vista móvil es opcional, temporal y de solo lectura.

**Autor** · [Juan Camilo Borras](https://github.com/JuanCamiloB13) · [LinkedIn](https://www.linkedin.com/in/camilo-borras/)
