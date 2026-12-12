# OmniConvert

**OmniConvert is a standalone, browser-first file conversion workspace.** It is separate from Utility Hub.

## Live site

https://yeoldmutantcarp.github.io/OmniConvert/

## Features

- Modern responsive conversion workspace with drag-and-drop and a batch queue.
- Searchable catalogue of **354 listed extensions** in 11 groups.
- Browser-side conversion for common raster images, CSV, TSV, JSON, JSONL/NDJSON, XML, HTML and text pairs.
- Per-file progress, error explanations and individual downloads.
- Optional Python API for formats that need native conversion engines.
- Extra text, data, unit, colour, date, number and image tools on the extra-tools page.
- No account required.

## Browser conversions

These run locally in the browser. Supported pairs include raster images to PNG/JPEG/WebP; CSV/TSV to JSON; JSON arrays to CSV/TSV; JSONL/NDJSON to JSON; XML to JSON/text; JSON to XML; HTML to text; and text/data formats to plain text or HTML. Matching input/output extensions are copied without re-encoding.

The format catalogue is deliberately broader than the browser engine. A format appearing in the picker does **not** mean every conversion involving it is supported.

## Advanced conversion API

GitHub Pages serves static files and does not execute the Python API. The optional server source and Dockerfile are in the server folder. The API has not been hosted automatically as part of publishing the website.

To run it locally:

    cd server
    docker build -t omniconvert-api .
    docker run --rm -p 8080:8080 -e ALLOWED_ORIGINS=https://yeoldmutantcarp.github.io omniconvert-api

Then open Engine on the website and connect http://localhost:8080 while testing locally, or the public HTTPS URL of a deployed API.

- Health: /api/health
- Formats: /api/formats
- API docs: /api/docs

### Environment settings

- ALLOWED_ORIGINS: comma-separated browser origins; the default includes this GitHub Pages site.
- MAX_UPLOAD_MB: upload size limit (default 100).
- CONVERSION_TIMEOUT_SECONDS: per-conversion process timeout (default 180).

Public deployments should add rate limits, resource limits and abuse monitoring. Real compatibility depends on source/target support in the installed tools and the contents of each file. No converter supports every possible format pair.
