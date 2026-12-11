#!/usr/bin/env python3
"""Genera los banners de proyectos del README.

Requisitos:
  - Python 3.8+
  - Google Chrome o Microsoft Edge instalado (o define CHROME_PATH)
  - Pillow (recomendado) para exportar JPEG; en Windows se usa
    System.Drawing como respaldo si Pillow no esta instalado.

Uso:
  python scripts/build_banner.py sedec
  python scripts/build_banner.py casa-estructural
  python scripts/build_banner.py --list
"""

from __future__ import annotations

import os
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.request
import zlib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
SCRIPTS = ROOT / "scripts"

CARD_W, CARD_H, SCALE = 1000, 380, 2
SHOT_W, SHOT_H = 1280, 820
INK = (39, 37, 37)

CHROME_CANDIDATES = [
    os.environ.get("CHROME_PATH"),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]


@dataclass(frozen=True)
class BannerProject:
    key: str
    site_url: str
    template: Path
    output: Path
    background: tuple[int, int, int]
    logo_url: str | None = None
    recolor_logo: bool = False


PROJECTS: dict[str, BannerProject] = {
    "sedec": BannerProject(
        key="sedec",
        site_url="https://sedecmorelia.com/",
        template=SCRIPTS / "sedec-banner.html",
        output=ASSETS / "sedec-banner.jpg",
        background=(248, 247, 245),
        logo_url="https://sedecmorelia.com/img/logo-sedec.png",
        recolor_logo=True,
    ),
    "casa-estructural": BannerProject(
        key="casa-estructural",
        site_url="https://casaestructural.com/",
        template=SCRIPTS / "casa-estructural-banner.html",
        output=ASSETS / "casa-estructural-banner.jpg",
        background=(245, 248, 247),
    ),
}


def find_chrome() -> str:
    for candidate in CHROME_CANDIDATES:
        if candidate and Path(candidate).is_file():
            return candidate
    raise SystemExit(
        "No se encontro Chrome ni Edge. Instala uno o define la variable CHROME_PATH."
    )


def read_png(path: Path) -> tuple[int, int, list[bytearray]]:
    """Decodifica un PNG RGBA de 8 bits."""
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path} no es un PNG valido")

    pos, idat, width, height = 8, b"", 0, 0
    bit_depth = color_type = interlace = None
    while pos < len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        kind = data[pos + 4 : pos + 8]
        chunk = data[pos + 8 : pos + 8 + length]
        if kind == b"IHDR":
            width, height, bit_depth, color_type, _, _, interlace = struct.unpack(
                ">IIBBBBB", chunk
            )
        elif kind == b"IDAT":
            idat += chunk
        pos += 12 + length

    if bit_depth != 8 or color_type != 6 or interlace != 0:
        raise ValueError("Se esperaba un PNG RGBA de 8 bits sin entrelazado")

    raw = zlib.decompress(idat)
    stride = width * 4
    rows: list[bytearray] = []
    prev = bytearray(stride)
    pos = 0
    for _ in range(height):
        filt = raw[pos]
        pos += 1
        line = bytearray(raw[pos : pos + stride])
        pos += stride
        for i in range(stride):
            a = line[i - 4] if i >= 4 else 0
            b = prev[i]
            c = prev[i - 4] if i >= 4 else 0
            if filt == 1:
                line[i] = (line[i] + a) & 0xFF
            elif filt == 2:
                line[i] = (line[i] + b) & 0xFF
            elif filt == 3:
                line[i] = (line[i] + ((a + b) // 2)) & 0xFF
            elif filt == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                predictor = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + predictor) & 0xFF
            elif filt != 0:
                raise ValueError(f"Filtro PNG no soportado: {filt}")
        rows.append(line)
        prev = line
    return width, height, rows


def write_png(path: Path, width: int, height: int, rows: list[bytearray]) -> None:
    raw = b"".join(b"\x00" + bytes(row) for row in rows)

    def chunk(kind: bytes, body: bytes) -> bytes:
        return (
            struct.pack(">I", len(body))
            + kind
            + body
            + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def recolor_logo(src: Path, dst: Path) -> None:
    """Cambia el texto blanco del logo a tinta para que se lea sobre claro."""
    width, height, rows = read_png(src)
    for row in rows:
        for i in range(0, width * 4, 4):
            if row[i + 3] == 0:
                continue
            r, b = row[i], row[i + 2]
            # El ornamento azul (#57B9EC) se conserva; el texto claro pasa a tinta.
            if b - r < 45:
                row[i], row[i + 1], row[i + 2] = INK
    write_png(dst, width, height, rows)


def chrome(chrome_bin: str, profile: Path, *args: str) -> None:
    cmd = [
        chrome_bin,
        "--headless=new",
        "--disable-gpu",
        "--disable-extensions",
        "--no-first-run",
        "--hide-scrollbars",
        "--user-data-dir=" + str(profile),
        *args,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def capture_site(chrome_bin: str, profile: Path, site_url: str, out: Path) -> None:
    chrome(
        chrome_bin,
        profile,
        "--force-device-scale-factor=1",
        f"--window-size={SHOT_W},{SHOT_H}",
        "--virtual-time-budget=10000",
        f"--screenshot={out}",
        site_url,
    )


def render_banner(chrome_bin: str, profile: Path, html: Path, out: Path) -> None:
    chrome(
        chrome_bin,
        profile,
        f"--force-device-scale-factor={SCALE}",
        f"--window-size={CARD_W},{CARD_H}",
        "--virtual-time-budget=9000",
        f"--screenshot={out}",
        html.as_uri(),
    )


def png_to_jpeg(src: Path, dst: Path, background: tuple[int, int, int]) -> None:
    try:
        from PIL import Image  # type: ignore

        with Image.open(src) as image:
            image.convert("RGB").save(
                dst, "JPEG", quality=88, optimize=True, progressive=True
            )
        return
    except ImportError:
        pass

    if os.name != "nt":
        raise SystemExit(
            "Pillow no esta instalado y no hay respaldo para JPEG en este sistema. "
            "Instala Pillow: pip install pillow"
        )

    fill = "#{:02x}{:02x}{:02x}".format(*background)
    ps = f"""
Add-Type -AssemblyName System.Drawing
$img = [System.Drawing.Image]::FromFile('{src}')
$bmp = New-Object System.Drawing.Bitmap($img.Width, $img.Height)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.Clear([System.Drawing.ColorTranslator]::FromHtml('{fill}'))
$g.DrawImage($img, 0, 0, $img.Width, $img.Height)
$codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object {{ $_.MimeType -eq 'image/jpeg' }}
$params = New-Object System.Drawing.Imaging.EncoderParameters(1)
$params.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]88)
$bmp.Save('{dst}', $codec, $params)
$g.Dispose(); $bmp.Dispose(); $img.Dispose()
"""
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def build(project: BannerProject, chrome_bin: str) -> None:
    if not project.template.is_file():
        raise SystemExit(f"No se encontro la plantilla: {project.template}")
    ASSETS.mkdir(parents=True, exist_ok=True)

    work = Path(tempfile.mkdtemp(prefix=f"{project.key}-banner-"))
    try:
        logo_uri = ""
        if project.logo_url:
            print(f"Descargando logo de {project.key}...")
            logo_raw = work / "logo-raw.png"
            with urllib.request.urlopen(project.logo_url, timeout=30) as response:
                logo_raw.write_bytes(response.read())
            if project.recolor_logo:
                logo = work / "logo.png"
                recolor_logo(logo_raw, logo)
                logo_uri = logo.as_uri()
            else:
                logo_uri = logo_raw.as_uri()

        print(f"Capturando {project.site_url} ...")
        shot = work / "site.png"
        profile = work / "chrome-profile"
        capture_site(chrome_bin, profile, project.site_url, shot)

        html = work / "banner.html"
        html.write_text(
            project.template.read_text(encoding="utf-8")
            .replace("{{LOGO}}", logo_uri)
            .replace("{{SCREENSHOT}}", shot.as_uri()),
            encoding="utf-8",
        )

        print("Renderizando banner...")
        png = work / "banner.png"
        render_banner(chrome_bin, profile, html, png)

        png_to_jpeg(png, project.output, project.background)
        size_kb = project.output.stat().st_size / 1024
        print(f"Listo: {project.output.relative_to(ROOT)} ({size_kb:.0f} KB)")
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main(argv: list[str] | None = None) -> None:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in {"--list", "-l", "help", "--help"}:
        names = ", ".join(PROJECTS)
        raise SystemExit(f"Proyectos disponibles: {names}\nUso: python scripts/build_banner.py <proyecto>")

    key = args[0]
    if key not in PROJECTS:
        raise SystemExit(
            f"Proyecto desconocido: {key}. Disponibles: {', '.join(PROJECTS)}"
        )

    build(PROJECTS[key], find_chrome())


if __name__ == "__main__":
    main()
