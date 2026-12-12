import asyncio
import csv
import io
import json
import os
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional

import yaml
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

APP_TITLE = "OmniConvert Conversion API"
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "100"))
CONVERSION_TIMEOUT = int(os.getenv("CONVERSION_TIMEOUT_SECONDS", "180"))
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024

FORMAT_GROUPS = {
    "images": set("png jpg jpeg bmp gif webp avif heic heif tiff tif svg ico psd dds exr hdr raw dng nef cr2 cr3 arw orf rw2 raf pcx pgm ppm pbm jp2 apng jpe jfif dib cur psb tga sgi ras pnm pcd xbm xpm xwd j2k jpf jpx jpm jng mng 3fr mef iiq kdc dcr erf mrw sr2 srf x3f pef crw k25".split()),
    "audio": set("mp3 wav flac aac m4a ogg opus wma aiff au caf amr ac3 dts ape wv mp2 mid midi voc aifc amb cdda gsm snd cvsd htk ircam nist paf pvf sd2 sln w64 wve".split()),
    "video": set("mp4 mov mkv webm avi wmv flv 3gp 3g2 mpeg mpg m2ts ts vob ogv rm asf divx mxf dv hevc av1 swf ogm wtv mod tod m1v mpeg2 m2v mts f4v mpe rmvb xvid yuv".split()),
    "documents": set("pdf txt rtf doc docx odt ott html htm xml ps eps tex md markdown djvu xps docm dot dotm dotx abw wpd wps xhtml mht mhtml org rst adoc asciidoc latex oxps".split()),
    "spreadsheets": set("csv tsv xls xlsx ods ots numbers dbf dif xlsm xlsb xlt xltx xltm prn sylk slk fods gnumeric".split()),
    "presentations": set("ppt pptx pptm pot potx pps ppsx odp otp key potm ppsm".split()),
    "ebooks": set("epub mobi azw azw3 prc pdb fb2 lrf lit cbz cbr rb snb tcr cb7 kfx".split()),
    "archives": set("zip 7z rar tar gz tgz bz2 xz zst cab iso arj lzh wim deb rpm dmg cpio jar tbz2 txz lzma lzo xpi zipx z taz".split()),
    "fonts": set("ttf otf woff woff2 eot dfont pfa pfb cff pt3 t11 t42 sfd ufo afm".split()),
    "vectors": set("ai eps svg emf wmf cdr cgm dxf dwg stl obj fbx dae 3ds blend gltf glb ply step iges 3mf skp ifc ccx cdt dst exp pcs pes sk sk1 3dm sat sab ipt iam gcode nc sldprt sldasm x_t x_b 3dxml vrml wrl x3d".split()),
    "data": set("json jsonl ndjson xml yaml yml toml ini sql db sqlite parquet avro geojson kml shp proto bin dat log css js ts tsx jsx py java c cpp cs go rs php rb swift ps1 sh wasm sqlitedb db3 duckdb ipynb r rdata rds sas7bdat sav dta mat h5 hdf5 fits fit gpx pbf osm".split()),
}

ALL_FORMATS = set().union(*FORMAT_GROUPS.values())
TEXT_DATA_FORMATS = {"txt", "md", "markdown", "html", "htm", "json", "jsonl", "ndjson", "csv", "tsv", "xml", "yaml", "yml"}
ARCHIVE_CREATE_TYPES = {"zip": "zip", "7z": "7z", "tar": "tar", "gz": "gzip", "bz2": "bzip2", "xz": "xz"}
EXCLUDED_EXECUTABLES = {"exe", "dll", "com", "msi", "apk", "app", "dmg", "deb", "rpm", "sh", "bat", "cmd", "ps1"}

app = FastAPI(title=APP_TITLE, version="1.0.0", docs_url="/api/docs", redoc_url=None)

allowed_origins = [
    item.strip()
    for item in os.getenv(
        "ALLOWED_ORIGINS",
        "https://yeoldmutantcarp.github.io,http://localhost:8000,http://127.0.0.1:8000",
    ).split(",")
    if item.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)


def safe_filename(value: str) -> str:
    base = Path((value or "upload.bin").replace("\\\\", "/")).name
    cleaned = "".join(ch for ch in base if ch.isalnum() or ch in "._- ")
    cleaned = cleaned.strip(" .")
    return cleaned[:140] or "upload.bin"


def extension(filename: str) -> str:
    return Path(filename).suffix.lower().lstrip(".")


def engine_status():
    candidates = {
        "ffmpeg": ["ffmpeg"],
        "imagemagick": ["magick", "convert"],
        "libreoffice": ["soffice"],
        "pandoc": ["pandoc"],
        "ebook-convert": ["ebook-convert"],
        "7zip": ["7zz", "7z"],
        "ghostscript": ["gs"],
        "poppler": ["pdftotext", "pdftoppm"],
        "inkscape": ["inkscape"],
        "assimp": ["assimp"],
        "fontforge": ["fontforge"],
    }
    return {
        name: next((shutil.which(binary) for binary in binaries if shutil.which(binary)), None)
        for name, binaries in candidates.items()
    }


def run_command(args: list[str], workdir: Path, timeout: Optional[int] = None) -> None:
    try:
        result = subprocess.run(
            args,
            cwd=str(workdir),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout or CONVERSION_TIMEOUT,
            check=False,
            env={**os.environ, "HOME": str(workdir), "TMPDIR": str(workdir)},
        )
    except FileNotFoundError as exc:
        raise RuntimeError(f"Required conversion engine is not installed: {args[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Conversion timed out. Try a smaller file or a simpler format.") from exc

    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "The conversion engine could not convert this file.").strip()
        raise RuntimeError(detail[-1200:])


def convert_data(source: Path, destination: Path, src_ext: str, dst_ext: str) -> bool:
    # Do not read large binary uploads into RAM just to discover that a text
    # conversion handler does not apply. PDF-to-text is handled by Poppler.
    if src_ext not in TEXT_DATA_FORMATS:
        return False

    if src_ext == dst_ext:
        shutil.copyfile(source, destination)
        return True

    raw = source.read_text(encoding="utf-8-sig", errors="replace")

    if src_ext == "json" and dst_ext in {"yaml", "yml"}:
        data = json.loads(raw)
        destination.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
        return True

    if src_ext in {"jsonl", "ndjson"} and dst_ext in {"json", "yaml", "yml"}:
        data = [json.loads(line) for line in raw.splitlines() if line.strip()]
        if dst_ext == "json":
            destination.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        else:
            destination.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
        return True

    if src_ext in {"yaml", "yml"} and dst_ext == "json":
        data = yaml.safe_load(raw)
        destination.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return True

    if src_ext in {"csv", "tsv"} and dst_ext == "json":
        delimiter = "\t" if src_ext == "tsv" else ","
        rows = list(csv.DictReader(io.StringIO(raw), delimiter=delimiter))
        destination.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
        return True

    if src_ext == "json" and dst_ext in {"csv", "tsv"}:
        data = json.loads(raw)
        if not isinstance(data, list) or any(not isinstance(row, dict) for row in data):
            raise RuntimeError("JSON-to-CSV requires an array of objects.")
        columns = list(dict.fromkeys(key for row in data for key in row.keys()))
        delimiter = "\t" if dst_ext == "tsv" else ","
        with destination.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=columns, delimiter=delimiter, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(data)
        return True

    if src_ext == "xml" and dst_ext == "json":
        root = ET.fromstring(raw)

        def element_to_value(node):
            result = {}
            for key, value in node.attrib.items():
                result["@" + key] = value
            for child in list(node):
                value = element_to_value(child)
                if child.tag in result:
                    if not isinstance(result[child.tag], list):
                        result[child.tag] = [result[child.tag]]
                    result[child.tag].append(value)
                else:
                    result[child.tag] = value
            text_value = (node.text or "").strip()
            if text_value:
                if result:
                    result["#text"] = text_value
                else:
                    return text_value
            return result or text_value

        payload = {root.tag: element_to_value(root)}
        destination.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return True

    if src_ext == "json" and dst_ext == "xml":
        data = json.loads(raw)

        def value_to_element(parent, key, value):
            if isinstance(value, list):
                for item in value:
                    value_to_element(parent, key, item)
                return
            child = ET.SubElement(parent, str(key))
            if isinstance(value, dict):
                for subkey, subvalue in value.items():
                    if not str(subkey).startswith("@") and subkey != "#text":
                        value_to_element(child, subkey, subvalue)
            elif value is not None:
                child.text = str(value)

        root = ET.Element("root")
        if isinstance(data, dict):
            for key, value in data.items():
                value_to_element(root, key, value)
        else:
            value_to_element(root, "item", data)
        destination.write_bytes(ET.tostring(root, encoding="utf-8", xml_declaration=True))
        return True

    if src_ext in {"txt", "md", "markdown", "html", "htm"} and dst_ext in {"txt", "md", "html", "htm"}:
        if src_ext in {"html", "htm"} and dst_ext in {"txt", "md"}:
            # Strip markup conservatively; this is a text extraction, not a browser renderer.
            import re
            text = re.sub(r"(?is)<(script|style).*?>.*?</\1>", "", raw)
            text = re.sub(r"(?s)<[^>]+>", " ", text)
            text = re.sub(r"\s+", " ", text).strip()
            destination.write_text(text, encoding="utf-8")
        elif dst_ext in {"html", "htm"}:
            import html
            destination.write_text(
                "<!doctype html><meta charset=\"utf-8\"><pre>" + html.escape(raw) + "</pre>",
                encoding="utf-8",
            )
        else:
            destination.write_text(raw, encoding="utf-8")
        return True

    return False


def convert_with_engine(source: Path, outdir: Path, src_ext: str, dst_ext: str) -> Path:
    """Convert a file using only an engine that can read/write the requested pair."""
    destination = outdir / f"converted.{dst_ext}"

    if src_ext in EXCLUDED_EXECUTABLES:
        raise RuntimeError("Executable and installer formats are not accepted as conversion inputs.")

    # A same-extension conversion is a lossless copy and never needs an engine.
    if src_ext == dst_ext:
        shutil.copyfile(source, destination)
        return destination

    if convert_data(source, destination, src_ext, dst_ext):
        return destination

    source_group = next((name for name, values in FORMAT_GROUPS.items() if src_ext in values), "")
    target_group = next((name for name, values in FORMAT_GROUPS.items() if dst_ext in values), "")
    attempts: list[str] = []

    def attempt(label: str, args: list[str]) -> Optional[Path]:
        try:
            if destination.exists():
                destination.unlink()
            run_command(args, outdir)
            if destination.exists() and destination.is_file() and destination.stat().st_size > 0:
                return destination
            attempts.append(f"{label}: no output file was produced")
        except (RuntimeError, OSError) as exc:
            attempts.append(f"{label}: {str(exc)[-450:]}")
        return None

    # PDF text extraction is a distinct operation, not a generic Office conversion.
    if src_ext == "pdf" and dst_ext == "txt" and shutil.which("pdftotext"):
        result = attempt("Poppler", ["pdftotext", "-layout", str(source), str(destination)])
        if result:
            return result

    # FFmpeg is appropriate when at least one side is an audio/video format.
    if source_group in {"audio", "video"} or target_group in {"audio", "video"}:
        ffmpeg = shutil.which("ffmpeg")
        if ffmpeg:
            args = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-i", str(source)]
            if target_group == "audio":
                args += ["-vn", "-map", "0:a:0"]
                if dst_ext == "mp3":
                    args += ["-c:a", "libmp3lame", "-q:a", "2"]
            result = attempt("FFmpeg", args + [str(destination)])
            if result:
                return result

    # ImageMagick is tried only for image pairs.
    if source_group == "images" and target_group == "images":
        magick = shutil.which("magick") or shutil.which("convert")
        if magick:
            result = attempt("ImageMagick", [magick, str(source), str(destination)])
            if result:
                return result

    # LibreOffice handles many common office document formats.
    office_groups = {"documents", "spreadsheets", "presentations"}
    if source_group in office_groups and target_group in office_groups:
        soffice = shutil.which("soffice")
        if soffice:
            try:
                if destination.exists():
                    destination.unlink()
                profile = outdir / "lo-profile"
                run_command(
                    [
                        soffice,
                        "--headless",
                        "-env:UserInstallation=" + profile.as_uri(),
                        "--convert-to",
                        dst_ext,
                        "--outdir",
                        str(outdir),
                        str(source),
                    ],
                    outdir,
                )
                candidates = [p for p in outdir.glob(f"*.{dst_ext}") if p.is_file() and p.stat().st_size > 0]
                if candidates:
                    return candidates[0]
                attempts.append("LibreOffice: no output file was produced")
            except (RuntimeError, OSError) as exc:
                attempts.append(f"LibreOffice: {str(exc)[-450:]}")

        pandoc_sources = {"txt", "md", "markdown", "html", "htm", "rst", "adoc", "docx", "odt"}
        pandoc = shutil.which("pandoc")
        if pandoc and src_ext in pandoc_sources:
            result = attempt("Pandoc", [pandoc, str(source), "--output", str(destination)])
            if result:
                return result

    # Calibre supports selected ebook pairs; unsupported pairs are reported below.
    if source_group == "ebooks" and target_group == "ebooks":
        ebook = shutil.which("ebook-convert")
        if ebook:
            result = attempt("Calibre", [ebook, str(source), str(destination)])
            if result:
                return result

    # Archive creation only. This endpoint does not unpack uploaded archives.
    if target_group == "archives" and dst_ext in ARCHIVE_CREATE_TYPES:
        seven = shutil.which("7zz") or shutil.which("7z")
        if seven:
            archive_type = ARCHIVE_CREATE_TYPES[dst_ext]
            result = attempt("7-Zip", [seven, "a", "-t" + archive_type, str(destination), str(source)])
            if result:
                return result

    # Inkscape handles selected vector-document conversions.
    inkscape_pairs = {
        "svg", "pdf", "png", "eps", "ps", "emf", "wmf"
    }
    if src_ext in inkscape_pairs and dst_ext in inkscape_pairs:
        inkscape = shutil.which("inkscape")
        if inkscape:
            result = attempt("Inkscape", [inkscape, str(source), "--export-filename=" + str(destination)])
            if result:
                return result

    # Assimp converts a narrower set of 3D model formats.
    assimp_formats = {"stl", "obj", "fbx", "dae", "3ds", "ply", "gltf", "glb", "blend"}
    if src_ext in assimp_formats and dst_ext in assimp_formats:
        assimp = shutil.which("assimp")
        if assimp:
            result = attempt("Assimp", [assimp, "export", str(source), str(destination)])
            if result:
                return result

    # FontForge is used only for font-to-font conversions.
    if source_group == "fonts" and target_group == "fonts":
        fontforge = shutil.which("fontforge")
        if fontforge:
            script = 'Open($1); Generate($2);'
            result = attempt("FontForge", [fontforge, "-lang=ff", "-c", script, str(source), str(destination)])
            if result:
                return result

    if attempts:
        details = " | ".join(attempts[-4:])
        raise RuntimeError(
            f"{src_ext.upper()} to {dst_ext.upper()} could not be completed. "
            f"The available converters reported: {details}"
        )
    raise RuntimeError(
        f"{src_ext.upper()} to {dst_ext.upper()} is not supported by the installed conversion engines. "
        "The file extension is listed, but this conversion pair may not be compatible."
    )

@app.get("/api/health")
async def health():
    engines = engine_status()
    return {
        "status": "ok",
        "service": APP_TITLE,
        "max_upload_mb": MAX_UPLOAD_MB,
        "engines": engines,
        "available_engine_count": sum(bool(value) for value in engines.values()),
        "catalogue_extension_count": len(ALL_FORMATS),
    }


@app.get("/api/formats")
async def formats():
    return {
        "format_groups": {name: sorted(values) for name, values in FORMAT_GROUPS.items()},
        "unique_extension_count": len(ALL_FORMATS),
        "engines": engine_status(),
        "note": "The catalogue is not a guarantee that every format pair is compatible.",
    }


@app.post("/api/convert")
async def convert(file: UploadFile = File(...), target_format: str = Form(...)):
    src_name = safe_filename(file.filename or "upload.bin")
    src_ext = extension(src_name)
    dst_ext = target_format.lower().strip().lstrip(".")

    if not src_ext or src_ext not in ALL_FORMATS:
        raise HTTPException(status_code=415, detail="The input file extension is not in the supported format catalogue.")
    if not dst_ext or dst_ext not in ALL_FORMATS:
        raise HTTPException(status_code=415, detail="The requested output format is not in the supported format catalogue.")
    if src_ext in EXCLUDED_EXECUTABLES:
        raise HTTPException(status_code=415, detail="Executable and installer formats cannot be used as conversion inputs.")

    temp_root = Path(tempfile.mkdtemp(prefix="omniconvert-"))
    input_dir = temp_root / "input"
    output_dir = temp_root / "output"
    input_dir.mkdir()
    output_dir.mkdir()
    source = input_dir / ("source." + src_ext)

    try:
        total = 0
        with source.open("wb") as stream:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_UPLOAD_BYTES:
                    raise HTTPException(status_code=413, detail=f"File exceeds the {MAX_UPLOAD_MB} MB upload limit.")
                stream.write(chunk)

        if total == 0:
            raise HTTPException(status_code=400, detail="The uploaded file is empty.")

        try:
            output = await asyncio.to_thread(convert_with_engine, source, output_dir, src_ext, dst_ext)
        except RuntimeError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except (ValueError, yaml.YAMLError, ET.ParseError, csv.Error) as exc:
            raise HTTPException(status_code=422, detail=f"Invalid input data: {exc}") from exc

        if not output.exists() or not output.is_file():
            raise HTTPException(status_code=500, detail="The conversion engine did not create an output file.")

        download_name = safe_filename(Path(src_name).stem + "." + dst_ext)
        media_type = "application/octet-stream"
        return FileResponse(
            path=output,
            filename=download_name,
            media_type=media_type,
            background=BackgroundTask(shutil.rmtree, temp_root, ignore_errors=True),
        )
    except Exception:
        shutil.rmtree(temp_root, ignore_errors=True)
        raise
    finally:
        await file.close()
