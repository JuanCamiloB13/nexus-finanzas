@echo off
cd /d "%~dp0.."
python -m PyInstaller --noconfirm --onedir --windowed --name NexusFinanzas --add-data "categorias.json:." --add-data "index.html:." --add-data "Guia.html:." --add-data "Lucide.txt:." --add-data "Manrope.txt:." --collect-data faster_whisper --collect-all ctranslate2 --collect-binaries onnxruntime --exclude-module numba --exclude-module scipy --exclude-module llvmlite --exclude-module IPython --exclude-module sklearn --exclude-module jupyter --exclude-module cv2 --exclude-module sympy --exclude-module transformers --add-data "pruebas:pruebas" --copy-metadata huggingface_hub --exclude-module torch --exclude-module tensorflow --exclude-module matplotlib --exclude-module pandas Nexus.py

