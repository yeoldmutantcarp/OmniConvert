# OmniConvert Conversion API

Optional FastAPI backend for the static website in the repository root.

## Engines

- FFmpeg for supported audio/video formats and codecs.
- ImageMagick for supported image formats.
- LibreOffice for many office documents, spreadsheets and presentations.
- Pandoc for selected markup/document pairs.
- Calibre for supported ebook pairs.
- 7-Zip for creating supported archive formats from one input file.
- Inkscape and Assimp for selected vector and 3D pairs.
- FontForge for supported font pairs.
- Python handlers for JSON, JSONL/NDJSON, YAML, CSV, TSV and XML conversions.

The website lists 354 extensions. That is a catalogue, not a guarantee that every pair works. A file can be listed while its format, codec or specific pair is unsupported by installed engines.

## Run locally

From this directory:

    docker build -t omniconvert-api .
    docker run --rm -p 8080:8080 -e ALLOWED_ORIGINS=https://yeoldmutantcarp.github.io omniconvert-api

Health: /api/health  
Format information: /api/formats  
API docs: /api/docs

GitHub Pages does not host the API. Deploy this Docker service to a host that supports long-running containers, then paste its HTTPS URL into Engine on the website.

## Environment

- ALLOWED_ORIGINS: allowed browser origins.
- MAX_UPLOAD_MB: default 100.
- CONVERSION_TIMEOUT_SECONDS: default 180.

## Safety and limitations

Input/output extensions are checked against an allowlist. Upload names are reduced to safe basenames. External programs are invoked with argument arrays rather than shell command strings. Upload size and process duration are limited; each conversion uses a temporary directory. Executable/installer inputs and archive extraction are not supported. Add hosting-level rate limiting and resource quotas before exposing the API publicly.
