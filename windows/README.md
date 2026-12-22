# Windows x64

Desde la raíz del proyecto usa Python 3.14, las dependencias de requirements.txt y PyInstaller 6.22.3. El empaquetado utiliza el compilador de C# de .NET Framework 4.x. Compila en una carpeta de trabajo limpia.

~~~powershell
python -m pip install pyinstaller==6.22.3
.\windows\compilar.cmd
.\dist\NexusFinanzas\NexusFinanzas.exe --demo-test
.\windows\empaquetar.ps1
.\dist\Nexus-Setup.exe --test
~~~

El instalador por usuario extrae el ZIP en %LOCALAPPDATA%/Programs/NexusFinanzas/0.2.1 y crea los accesos de Inicio y escritorio. El parámetro --test usa una carpeta temporal sin crear accesos. El ZIP y el instalador incluyen el mismo programa. No están firmados digitalmente.

Para desinstalar desactiva primero el inicio con Windows en la aplicación, cierra Nexus y retira los accesos directos y la carpeta de la versión instalada. Los registros del hogar y el token se conservan por separado en %LOCALAPPDATA%/NexusTelegram. Si quieres borrarlos, haz antes una copia y revoca el token en BotFather.
