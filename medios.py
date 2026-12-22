"""Reconocimiento en el equipo, sin subir el archivo a otro servicio."""

import os, sys, shutil, subprocess, io
from pathlib import Path
from functools import lru_cache


def tesseract():
    return shutil.which("tesseract") or str(
        Path(os.getenv("ProgramFiles", "C:/Program Files"))
        / "Tesseract-OCR"
        / "tesseract.exe"
    )


def photo(raw):
    from PIL import Image, ImageOps

    with Image.open(io.BytesIO(raw)) as im:
        if (
            im.format not in ("PNG", "JPEG", "WEBP")
            or im.width * im.height > 20_000_000
        ):
            raise ValueError("Formato o tamaño")
        im = ImageOps.exif_transpose(im).convert("L")
        im.thumbnail((2400, 3200))
        if im.width < 1000:
            im = im.resize((im.width * 2, im.height * 2))
        if im.resize((1, 1)).getpixel((0, 0)) < 105:
            im = ImageOps.invert(im)
        out = io.BytesIO()
        ImageOps.autocontrast(im).save(out, format="PNG")
    return subprocess.run(
        [tesseract(), "stdin", "stdout", "-l", "spa", "--psm", "6"],
        input=out.getvalue(),
        capture_output=True,
        timeout=40,
        check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ).stdout.decode("utf8", "replace")[:8000]


@lru_cache(maxsize=1)
def model():
    from faster_whisper import WhisperModel

    return WhisperModel(
        "small", device="cpu", compute_type="int8", cpu_threads=4, local_files_only=True
    )


def voice(raw):
    import av, numpy as np

    parts = []
    with av.open(io.BytesIO(raw)) as src:
        res = av.AudioResampler(format="s16", layout="mono", rate=16000)
        samples = 0
        for frame in src.decode(audio=0):
            for f in res.resample(frame):
                samples += f.samples
                if samples > 16000 * 121:
                    raise ValueError("Audio largo")
                parts.append(f.to_ndarray().flatten())
    data = np.concatenate(parts).astype(np.float32) / 32768
    seg, _ = model().transcribe(
        data, language="es", beam_size=3, condition_on_previous_text=False
    )
    return " ".join(s.text for s in seg).strip()


if __name__ == "__main__":
    from faster_whisper import WhisperModel

    WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4)
    print("Modelo preparado para transcribir sin conexión.")
