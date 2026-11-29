#!/usr/bin/env python3
"""Siapkan folder engine/ untuk build Windows dari Linux (padanan fetch-engine.ps1).

Bedanya dari skrip PowerShell: python.exe Windows tidak bisa dijalankan di sini,
jadi wheel Windows (win_amd64, cp311) diunduh dengan pip download lalu diekstrak
manual ke Lib/site-packages. Isi akhir engine sama seperti build Windows resmi.
"""
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENGINE = ROOT / "engine"
DL = ROOT / ".download"
PY_VER = "3.11.9"
FF_VER = "7.1"


def get(url: str, out: Path):
    if out.exists() and out.stat().st_size > 0:
        print("sudah ada", out.name)
        return
    print("download", url)
    req = urllib.request.Request(url, headers={"User-Agent": "cuanvid-build"})
    with urllib.request.urlopen(req) as r, open(out, "wb") as f:
        shutil.copyfileobj(r, f, 1024 * 512)


def main():
    if ENGINE.exists():
        shutil.rmtree(ENGINE)
    (ENGINE / "bin").mkdir(parents=True)
    (ENGINE / "models").mkdir()
    (ENGINE / "fonts").mkdir()
    (ENGINE / "backend").mkdir()
    DL.mkdir(exist_ok=True)

    # 1. Python embeddable
    py_zip = DL / f"python-{PY_VER}-embed-amd64.zip"
    get(f"https://www.python.org/ftp/python/{PY_VER}/python-{PY_VER}-embed-amd64.zip", py_zip)
    py_dir = ENGINE / "python"
    py_dir.mkdir()
    with zipfile.ZipFile(py_zip) as z:
        z.extractall(py_dir)
    pth = next(py_dir.glob("python*._pth"))
    stem = pth.name.split(".")[0]  # python311
    pth.write_text(f"{stem}.zip\n.\nLib\\site-packages\n..\\backend\nimport site\n", encoding="ascii")
    assert (py_dir / f"{stem}.zip").exists(), "zip stdlib tidak ada"
    print("python embed OK:", pth.name)

    # 2. Wheel Windows untuk semua requirements + pywin32-ctypes (dependensi keyring di Windows)
    wheels = DL / "wheels"
    if wheels.exists():
        shutil.rmtree(wheels)
    wheels.mkdir()
    cmd = [
        sys.executable, "-m", "pip", "download",
        "-r", str(ROOT / "backend" / "requirements.txt"),
        "pywin32-ctypes",
        "--only-binary=:all:",
        "--platform", "win_amd64",
        "--python-version", "3.11",
        "--implementation", "cp",
        "--abi", "cp311",
        "--dest", str(wheels),
    ]
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True)
    site = py_dir / "Lib" / "site-packages"
    site.mkdir(parents=True)
    n = 0
    for whl in sorted(wheels.glob("*.whl")):
        with zipfile.ZipFile(whl) as z:
            for name in z.namelist():
                # Lewati skrip launcher .data (dibuang juga oleh skrip resmi)
                if ".data/" in name or name.endswith(".data/"):
                    continue
                z.extract(name, site)
        n += 1
    print(f"{n} wheel diekstrak ke site-packages")
    for pkg in ("fastapi", "uvicorn", "yt_dlp", "cv2", "keyring", "numpy", "faster_whisper", "ctranslate2"):
        assert (site / pkg).exists(), f"paket hilang: {pkg}"
    print("paket inti lengkap")

    # 3. ffmpeg + ffprobe (gyan.dev essentials)
    ff_zip = DL / f"ffmpeg-{FF_VER}-essentials_build.zip"
    get(f"https://github.com/GyanD/codexffmpeg/releases/download/{FF_VER}/ffmpeg-{FF_VER}-essentials_build.zip", ff_zip)
    ff_tmp = DL / "ffmpeg-x"
    if ff_tmp.exists():
        shutil.rmtree(ff_tmp)
    with zipfile.ZipFile(ff_zip) as z:
        z.extractall(ff_tmp)
    for exe in ("ffmpeg.exe", "ffprobe.exe"):
        src = next(ff_tmp.rglob(exe))
        shutil.copy2(src, ENGINE / "bin" / exe)
    print("ffmpeg OK")

    # 4. deno
    deno_zip = DL / "deno.zip"
    get("https://github.com/denoland/deno/releases/latest/download/deno-x86_64-pc-windows-msvc.zip", deno_zip)
    with zipfile.ZipFile(deno_zip) as z:
        z.extractall(ENGINE / "bin")
    assert (ENGINE / "bin" / "deno.exe").exists()
    print("deno OK")

    # 5. Model YuNet
    yunet = ENGINE / "models" / "face_detection_yunet_2023mar.onnx"
    get("https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx", yunet)
    assert yunet.stat().st_size > 100_000, "YuNet tidak valid"
    print("yunet OK", yunet.stat().st_size)

    # 5b. Font caption
    fonts = {
        "Poppins-ExtraBold.ttf": "ofl/poppins/Poppins-ExtraBold.ttf",
        "Poppins-SemiBold.ttf": "ofl/poppins/Poppins-SemiBold.ttf",
        "Anton-Regular.ttf": "ofl/anton/Anton-Regular.ttf",
        "BebasNeue-Regular.ttf": "ofl/bebasneue/BebasNeue-Regular.ttf",
        "ArchivoBlack-Regular.ttf": "ofl/archivoblack/ArchivoBlack-Regular.ttf",
    }
    for name, rel in fonts.items():
        f = DL / name
        get(f"https://raw.githubusercontent.com/google/fonts/main/{rel}", f)
        assert f.stat().st_size > 20_000, f"font tidak valid: {name}"
        shutil.copy2(f, ENGINE / "fonts" / name)
    get("https://raw.githubusercontent.com/google/fonts/main/ofl/poppins/OFL.txt", ENGINE / "fonts" / "OFL-Poppins.txt")
    print("fonts OK")

    # 6. Kode backend
    for f in list((ROOT / "backend").glob("*.py")) + list((ROOT / "backend").glob("*.sql")):
        shutil.copy2(f, ENGINE / "backend" / f.name)
    print("backend OK")

    # 7. Audit exe di engine: hanya yang diharapkan
    expected = {"python.exe", "pythonw.exe", "ffmpeg.exe", "ffprobe.exe", "deno.exe"}
    extra = [str(p) for p in ENGINE.rglob("*.exe") if p.name not in expected]
    assert not extra, f"exe tambahan: {extra}"
    total = sum(p.stat().st_size for p in ENGINE.rglob("*") if p.is_file()) / 1e6
    print(f"ENGINE SIAP: {total:.0f} MB")


if __name__ == "__main__":
    main()
