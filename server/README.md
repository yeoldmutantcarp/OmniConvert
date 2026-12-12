# OmniConvert Conversion API

This API is the optional backend for the static OmniConvert frontend in the repository root.

## Conversion engines

- FFmpeg: compatible audio/video formats and codecs.
- ImageMagick: supported raster images and supported vector-backed image inputs.
- LibreOffice: many document, spreadsheet and presentation formats.
- Pandoc: selected text and document markup.
- Calibre: selected ebook conversions.
- 7-Zip: creation of selected archives from one uploaded file.
- Inkscape and Assimp: selected vector and 3D conversions.
- FontForge: selected font conversions.
- Python handlers: JSON, YAML, CSV, TSV and XML combinations.

The frontend lists 353 extensions. The catalogue is an input/output allowlist, **not** a claim that every pair works. Real compatibility depends on file contents, engine support, optional codecs, and installed tools.

## Local Docker run

From this directory:

```sh
docker build -t omniconvert-api .
docker run --rm -p 8080:8080 -e ALLOWED_ORIGINS=https://yeoldmutantcarp.github.io omniconvert-api
```

- Health: `http://localhost:8080/api/health`
- Formats: `http://localhost:8080/api/formats`
- API docs: `http://localhost:8080/api/docs`

After deploying the container to a host that supports Docker and long-running services, paste its public HTTPS URL into **Engine** on the website, test the connection, and save it. GitHub Pages does not host or execute this API.

## Environment

- `ALLOWED_ORIGINS`: comma-separated browser origins. Default includes `https://yeoldmutantcarp.github.io`.
- `MAX_UPLOAD_MB`: upload size limit; default 100.
- `CONVERSION_TIMEOUT_SECONDS`: process timeout; default 180.

## Safety and limitations

- Input and output extensions are validated against a format allowlist.
- Upload names are reduced to safe basenames.
- External tools are invoked with argument arrays, not shell command strings.
- Upload size and execution time are limited.
- Each job uses a temporary directory which is removed after the response.
- Executable and installer formats are rejected as input files.
- Archive extraction and arbitrary command execution are not exposed through this API.
- Public deployments should use hosting-level CPU/memory limits, rate limiting, request quotas and abuse monitoring.
