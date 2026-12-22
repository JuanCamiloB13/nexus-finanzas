# Nexus Finanzas 0.2 · Guía de uso

**Primer uso en Windows.** Tras instalar, abre Nexus Demo para explorar 228 registros temporales sin conectar tu Telegram. Cierra la ventana de la demo para descartarlos. Para crear un hogar persistente abre Nexus Finanzas en Inicio. Las dos personas de referencia se llaman Camilo y Diana.

La versión compilada incluye Python. Si quieres reconocer fotos, instala Tesseract OCR con español. Para transcribir audio pulsa Preparar voz una vez. La descarga de Whisper small ocupa unos 484 MB. Estos componentes no hacen falta para la demo ni para registrar por texto.

**Actualización.** Cierra la versión anterior antes de iniciar esta. Usa una sola instancia por token. Reutiliza los datos de NexusTelegram del usuario actual. Haz una copia local antes de actualizar. La ventana de Windows permite abrir el panel actualizado. Las pestañas anteriores apuntan al servidor anterior.

Si lo ejecutas desde el código fuente, instala Python 3.14 de 64 bits y Tesseract con español, y abre Preparar.cmd. Continúa con las instrucciones de vinculación al final. No hay API de IA externa. Necesitas internet para Telegram. El panel, las reglas, la transcripción y el reconocimiento de imágenes corren en el equipo.

## Consultas en lenguaje natural

Escribe o dicta las preguntas en privado. En grupo responde a un mensaje del bot. El panel también tiene una sección Asistente. Las preguntas consultan el historial sin guardar movimientos ni descartar borradores.

| Pregunta | Qué consulta |
|---|---|
| ¿Cuánto gastamos en transporte este mes? | Total del hogar y desglose |
| ¿Cuánto gasté en restaurantes la semana pasada? | Movimientos que registraste tú |
| ¿Cuánto gastó Diana en salud en los últimos 30 días? | Autora y período |
| ¿Cuánto gastamos en mercado en noviembre? | Subcategoría y mes |
| ¿Cuánto en comida fuera de casa ayer? | Restaurantes |
| ¿Cuánto gastamos del 01/10/2026 al 31/10/2026? | Intervalo inclusivo |
| ¿Cuánto ingresamos y cuánto ahorramos? | Total de ingresos, gastos y resultado |
| ¿Cuánto debemos? | Saldo con signo de las cuentas de deuda |
| ¿Qué pagos vencen? | Obligaciones de los próximos 31 días |
| ¿Cuánto gastamos en transporte este mes comparado con el anterior? | Mes actual frente al mes completo anterior |

Las consultas funcionan con reglas en español. Usa una intención, una categoría y un período por pregunta. Revisa el período y el filtro que aparecen en la respuesta. No se admiten todas las formas del lenguaje ni seguimiento de preguntas anteriores. Sin período se usa el mes en curso hasta hoy, en Ecuador continental. Las semanas empiezan en lunes. Los últimos N meses incluyen el actual. Para gastos, Camilo y Diana se distinguen por quien registra, no por titularidad de la cuenta. Las cifras en COP se convierten usando la tasa registrada. El patrimonio usa la tasa de configuración.

## Preferencias personales

Dos gastos consecutivos del mismo comercio identificado, con cuenta y subcategoría coincidentes, crean una sugerencia para esa persona. Solo se aprende de movimientos ya guardados que tengan comercio identificado en esta versión. No se aprende de facturas divididas. Las reglas de Camilo y Diana son independientes. Cuando se aplica una sugerencia automática, Nexus pide confirmación. Si una regla falla, cancela el borrador y actualízala explícitamente.

- **/preferencias** muestra tus reglas en el chat privado.
- **/recordar supermaxi | mercado | pichincha** crea o reemplaza una regla. Usa los nombres de tus cuentas y subcategorías.
- **/olvidar supermaxi** desactiva la sugerencia y el aprendizaje de ese comercio.
- Una cuenta explícita tiene prioridad. Si dices «Gasté 18 en Supermaxi», la regla puede sugerir Mercado y Pichincha. Revisa y envía **/confirmar**.

## Voz, comprobantes y facturas

Nexus presenta la transcripción para revisión y arma un concepto con categoría, comercio o motivo detectado, cuenta e importe. Para una transferencia identifica origen y destino. Puedes enviar **/detalle Taxi desde el aeropuerto hasta casa** antes de confirmar un registro individual. Usa **/cancelar** si el importe o una cuenta son incorrectos.

En tickets simples con nombre de producto y precio final en líneas separadas, Nexus propone las partidas cuando suman exactamente el total. Una sola confirmación guarda los artículos en un grupo sin sumar el importe dos veces. Cada partida cuenta como registro. Los productos no identificados heredan la clasificación general. Aseo doméstico se registra inicialmente como mantenimiento del hogar. El alimento de mascotas puede crear su categoría. Si hay descuentos, columnas complejas o líneas ilegibles puede conservarse solo el total. Revisa el desglose y corrige partidas individuales desde Movimientos. Eliminar una partida del ticket no elimina las demás.

## Recordatorios e informes personales

La entrega es privada y voluntaria. Escribe **/avisos todo** al bot para activar todos los informes para tu Telegram. Cada usuario decide por separado. **/avisos** muestra el estado y **/avisos nada** detiene todos. Para seleccionar solo algunos, desactiva todos y añade uno por uno.

| Comando | Contenido |
|---|---|
| /avisos diario | Día anterior |
| /avisos semanal | Última semana completa |
| /avisos mensual | Mes anterior completo |
| /avisos pagos | Pagos previstos a 3 días, 1 día y el día de vencimiento |
| /avisos presupuestos | Avisos al alcanzar el 80 % o el 100 % del límite de la categoría |

Se revisan desde las 08:00 de Ecuador continental mientras Nexus está conectado, aproximadamente cada dos minutos. Al activar los informes se puede recibir de inmediato el último período completo. No se reconstruyen todos los avisos perdidos si el PC estaba apagado.

## Tarjetas y compras diferidas

Si no hay una tarjeta en USD, envía el comando con un alias. El bot te ofrecerá /crear para preparar una tarjeta manual a tu nombre con saldo inicial cero. Solo /confirmar guarda la tarjeta y la compra juntas. Usa /cancelar para descartar ambas. Si ya tienes tarjetas, responde con el número de lista o el nombre exacto. No compartas el número real de la tarjeta. También puedes crear una cuenta de tipo Tarjeta en USD desde Cuentas. Ponle un nombre único, por ejemplo Visa. Desde Deudas y tarjetas pulsa **Diferir**. También puedes escribir **/cuotas** para ver el formato en Telegram.

**/cuotas 350 | 6 | 12 | 2027-01-20 | Visa | ropa | Abrigo**

El ejemplo registra una compra de USD 350, seis meses, tasa nominal anual del 12 %, primer vencimiento el 20 de enero de 2027, tarjeta Visa y categoría de ropa. Sustituye la fecha por una igual o posterior a la compra. Usa 0 para meses sin interés. Revisa el borrador y confirma solo si coincide.

El cargo se registra una vez en la fecha de compra. Cada vencimiento incluye capital e interés estimados por cuota fija, con ajuste final de redondeo. Paga desde Calendario para evitar duplicados. La amortización de capital reduce la deuda y solo el interés es gasto adicional. No crees además una cuota recurrente por la misma compra. Contrasta intereses y cargos con tu extracto. El plan no se reajusta automáticamente después de abonos extraordinarios. Para revertir una compra, revierte antes sus pagos registrados.

## Windows y panel móvil

- **Inicio con Windows** activa o desactiva el inicio minimizado al entrar a tu sesión de Windows. Guarda la carpeta en su ubicación definitiva antes de activarlo. No funciona con el equipo apagado.
- **Vista móvil** abre un acceso de 15 minutos, de solo lectura, en tu Wi-Fi privada. Selecciona la IP privada del PC. Si Windows pide permisos de red, usa solo la red privada de confianza. No abras puertos en el router.
- En el celular conectado a esa misma red abre la dirección HTTPS exacta. El certificado temporal se genera en el PC. Verifica la huella SHA-256 completa del certificado contra la que muestra Nexus antes de introducir la clave. Si tu navegador no permite comprobarla, no continúes. No instales certificados raíz ni desactives protecciones.
- La vista muestra resumen mensual, categorías, cuentas y próximos pagos. Pulsa Actualizar para refrescar. Cierra la ventana de acceso en el PC para desconectar. Cierra también la pestaña del teléfono para ocultar los datos que ya se mostraron.
- El acceso móvil está desactivado por defecto. No se guarda la clave temporal en el repositorio. No compartas la captura de la ventana de acceso.

---

# Nexus Finanzas · Telegram

**Guía para Camilo y Diana · Windows · Ecuador continental**

## 1. Abre Nexus

Descomprime la carpeta completa y abre **Iniciar.cmd** con doble clic. Para el instalador usa los accesos directos descritos al principio. Mantén una sola instancia abierta. Pulsa **Abrir panel**. No uses el ejecutable de la demo ni abras index.html directamente.

En una instalación nueva la base empieza sin movimientos. En **Cuentas → Saldo inicial** registra el saldo que precede a tus operaciones. Los alias iniciales son Pichincha, Guayaquil, Efectivo y Nequi. Usa nombres únicos al agregar otras cuentas. En **Configuración → Editar tasa** cambia la tasa ilustrativa de 4 100 COP por USD. No se consultan cotizaciones en vivo.

## 2. Crea el bot

1. Abre [@BotFather en Telegram](https://t.me/BotFather) y comprueba que sea la cuenta oficial verificada.
2. Pulsa **Iniciar** o envía /start. Después envía **/newbot**.
3. Escribe el nombre visible **Nexus Finanzas** y elige un usuario disponible terminado en bot, por ejemplo NexusHogarEjemplo_bot.
4. BotFather devuelve un enlace al bot y un token. Copia solo el token. No lo compartas por chat ni lo subas al repositorio.
5. En la ventana del PC, pega el token en el campo oculto. Pulsa **Guardar y conectar** y espera a ver **Conectado · @tuusuario**. El secreto se cifra con DPAPI para tu usuario de Windows.
6. En Telegram abre el enlace de tu nuevo bot y pulsa **Iniciar**. Desde ahora escribe a tu bot, no a BotFather.

## 3. Autoriza a cada persona

1. En Nexus pulsa **Camilo**. Se copia un comando que empieza por /vincular. Es de un solo uso y caduca a los 10 minutos.
2. Desde el Telegram de Camilo, pega el comando completo en el chat privado del bot. Si estás en el teléfono puedes escribirlo manualmente.
3. Comprueba la respuesta y envía **/cuentas**.
4. Para Diana pulsa **Diana** y repite el proceso desde su propia cuenta. Cada persona necesita un código diferente. Nunca envíes un código personal al grupo.
5. **Revocar accesos** elimina todas las vinculaciones y borradores, sin borrar movimientos. Si necesitas cambiar la persona de una cuenta ya vinculada, revoca primero.

## 4. Registra y verifica

Las pruebas en tu chat sí generan movimientos. Para eliminarlos abre Movimientos, elige el registro y pulsa Eliminar movimiento. En la carpeta **pruebas** del repositorio hay un audio OGG sintético y dos imágenes ficticias.

| Mensaje o archivo | Respuesta esperada |
|---|---|
| Gasté 14 en taxi | Pregunta por la cuenta. Responde Pichincha o el número que muestra. |
| Recibí 900 de sueldo en Guayaquil | Ingreso directo. La persona que envía el mensaje queda como autora. |
| Nota de voz «Gasté veinte dólares en gasolina con Pichincha» | Propone 20 USD en combustible. Verifica y confirma. |
| Foto de una factura | Lee el total y trata de identificar cuenta y subcategoría. Puedes añadir el pie «mercado efectivo». |
| Captura de transferencia | Busca el monto y las cuentas. Responde a lo que falte y revisa la dirección. |
| Transferí 10 de Pichincha a Nequi | Pide la tasa en COP por USD. El importe va en la moneda de origen. |

- Usa un movimiento por mensaje. El texto explícito completo se guarda directamente. Los audios, fotos, transferencias y posibles duplicados requieren **/confirmar**. Usa **/cancelar** para descartar un borrador. Caduca a los 15 minutos.
- Para pagar a un tercero indica «gasto taxi Pichincha» en el pie. Para un cobro escribe «ingreso venta Guayaquil». Una transferencia interna mueve dinero entre dos cuentas del hogar.
- Envía fotos legibles con el total visible. Oculta números y datos privados. Se intenta separar las partidas cuando coinciden con el total. El bot no comprueba que el banco haya ejecutado la transferencia ni puede mover dinero.
- Máximo 120 segundos de audio y 12 MB por archivo. Fotos JPEG, PNG o WebP hasta 20 megapíxeles. No admite PDF. El primer audio demora más porque carga el modelo.
- Se usa la fecha del mensaje en Ecuador continental salvo que se detecte otra fecha. Puedes indicar ayer o 21/12/2026. Revisa los borradores. Si hay un error cancela y escribe la operación corregida.
- El panel se actualiza cada 4,5 segundos cuando no hay formularios abiertos. Elige el mes correspondiente. Si alguien guarda mientras estás editando, se rechaza el cambio antiguo. Recarga y repite la edición rechazada.

## 5. Agrega el bot a un grupo privado

1. Crea un grupo privado con Camilo y Diana. Todos los miembros verán los mensajes del bot.
2. En el nombre del grupo pulsa **Añadir miembros**. Busca el usuario del bot y agrégalo. No necesita permisos de administrador. Mantén activo el modo de privacidad. Si Telegram no permite agregarlo, revisa /mybots en BotFather → tu bot → Bot Settings → Allow Groups.
3. Con Camilo o Diana ya vinculados, pulsa **Grupo privado** en Nexus. Envía el comando completo **/grupo CODIGO** al grupo desde esa persona. Si hay varios bots usa /grupo@TuUsuarioBot CODIGO. Solo se admite un grupo a la vez.
4. Para enviar texto escribe **/nexus@TuUsuarioBot Gasté 8 en taxi con Pichincha**. Sustituye TuUsuarioBot por el usuario real.
5. Para voz, fotos y aclaraciones, utiliza **Responder** sobre un mensaje del bot. Puedes pedir uno con /ayuda@TuUsuarioBot. Las fotos sueltas y la conversación normal se ignoran.
6. Cada persona tiene su propio borrador por chat. Confirma en el mismo chat con /confirmar@TuUsuarioBot.

## 6. Comandos rápidos

| Comando | Uso |
|---|---|
| /start o /ayuda | Ejemplos |
| /cuentas | Números, nombres y monedas de cuentas |
| /resumen | Ingresos, gastos y resultado del mes actual en USD |
| /nexus seguido del mensaje | Registro en grupo |
| /confirmar | Guardar el borrador |
| /cancelar | Descartar el borrador |
| /vincular y /grupo | Vinculación mediante códigos emitidos por el PC |

## 7. Privacidad, continuidad y copias

El servidor escucha solo en 127.0.0.1. Cálculos, OCR, transcripción, permisos y almacenamiento se ejecutan en tu PC. Telegram es externo y recibe tus mensajes y archivos. No compartas PIN, contraseñas, números completos ni datos sensibles. No hay conexión bancaria, sincronización con Google ni API de IA de pago.

Mantén la ventana de Nexus abierta, el PC encendido, sin suspensión y con internet. Puedes cerrar el navegador. Al cerrar Nexus se detiene el bot. Telegram conserva mensajes pendientes de entrega como máximo 24 horas. Comprueba el registro en el panel antes de repetir una operación.

La base se guarda en %LOCALAPPDATA%/NexusTelegram/hogar.sqlite3. Contiene movimientos, permisos, borradores y respuestas recientes. No está cifrada por Nexus. Protege tu sesión de Windows y el disco. Las imágenes y audios se procesan en memoria. Se guarda una huella para evitar duplicados, pero una foto recomprimida puede producir una huella distinta. El token se guarda separado en telegram.dpapi. No publiques la carpeta de datos.

Pulsa **Copia local** para crear una instantánea y abrir su carpeta. Conserva otra copia en un soporte protegido. Para restaurar, cierra Nexus, respalda la base actual y reemplaza hogar.sqlite3 con una copia. Revisa permisos y movimientos posteriores a la copia. Si el token se filtra, revócalo en BotFather, revoca accesos en Nexus, guarda un token nuevo y reinicia.

## 8. Preparar otro equipo y resolver problemas

- Windows, Python 3.14 de 64 bits con Tkinter y Tesseract OCR con idioma español. Instala Tesseract en su ubicación habitual o añade su carpeta al PATH.
- Ejecuta **Preparar.cmd** una vez. Instala las bibliotecas y descarga Whisper small con unos 484 MB de pesos. La preparación requiere internet. El reconocimiento posterior funciona en el equipo.
- Si el bot no responde, comprueba conexión, vinculación, grupo, suspensión y que no haya otro programa usando el mismo bot. Un webhook anterior es incompatible con el sondeo. Usa un bot nuevo dedicado.
- Si falla la voz, ejecuta Preparar.cmd. Para el OCR comprueba que Tesseract tenga instalado spa.
- Abre una terminal en esta carpeta y ejecuta **python -X utf8 -m unittest -v** para probar con bases temporales y medios ficticios. El transporte de Telegram se simula. Whisper y Tesseract sí procesan los archivos.
- Nexus.py gestiona la ventana y el token. telegram_nexus.py recibe mensajes. interpretar.py aplica las reglas. medios.py procesa archivos. registro.py y servidor.py conectan SQLite con el panel.

## Documentación oficial

[Crear el bot](https://core.telegram.org/bots/tutorial) · [Privacidad de grupos](https://core.telegram.org/bots/faq) · [Bot API](https://core.telegram.org/bots/api#getupdates) · [Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html) · [faster-whisper](https://github.com/SYSTRAN/faster-whisper)


