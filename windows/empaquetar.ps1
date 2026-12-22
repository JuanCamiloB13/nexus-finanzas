$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot/.."
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip = Join-Path $PWD 'dist/Nexus-Windows.zip'
[IO.Compression.ZipFile]::CreateFromDirectory((Resolve-Path 'dist/NexusFinanzas').Path,$zip)
& "$env:WINDIR/Microsoft.NET/Framework64/v4.0.30319/csc.exe" /nologo /target:winexe /platform:x64 /reference:System.IO.Compression.dll /reference:System.IO.Compression.FileSystem.dll '/resource:dist\Nexus-Windows.zip,payload' '/out:dist\Nexus-Setup.exe' '.\windows\Setup.cs'
if($LASTEXITCODE){throw 'Error al compilar Setup'}

