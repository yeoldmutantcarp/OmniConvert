# OmniConvert

**OmniConvert is a standalone, browser-first file conversion workspace.** This repository is separate from Utility Hub.

## Live site

Once GitHub Pages is enabled with **GitHub Actions** as the source:

- https://yeoldmutantcarp.github.io/OmniConvert/

The site files live at the repository root. The included workflow publishes the static frontend after pushes to `main`.

## Features

- Drag-and-drop upload and multi-file queue.
- Searchable format picker covering **353 listed extensions** across 11 groups.
- Per-file conversion status and downloadable outputs.
- Browser-side raster image conversion to PNG, JPEG and WebP, plus a small set of text/data conversions.
- Optional API connection for advanced server-side conversions.
- Separate `tools.html` page with additional text, data, unit, colour, date, number and image utilities.
- No account required by the static frontend.

## Important compatibility note

A format appearing in the picker does **not** mean every conversion involving that format is supported. Actual compatibility depends on the file's contents, whether the selected conversion engine can read and write both formats, and which codecs are installed. The browser handles only a limited set directly. Most audio, video, Office, ebook, archive, font, CAD and specialist conversions require the API server.

GitHub Pages serves static files only; it does not run the Python conversion API. The API source and Dockerfile are in `server/`. The API has **not been automatically hosted** by publishing this repository.

## Run the API locally

From the repository root:

```sh
cd server
docker build -t omniconvert-api .
docker run --rm -p 8080:8080 -e ALLOWED_ORIGINS=https://yeoldmutantcarp.github.io omniconvert-api
```

Then open OmniConvert, select **Engine**, enter `http://localhost:8080` (when using the site locally) or your deployed HTTPS API URL, select **Test connection**, and save it.

Health endpoint: `/api/health`  
Format information: `/api/formats`  
API documentation: `/api/docs`

## API configuration

- `ALLOWED_ORIGINS`: comma-separated list of allowed browser origins. The default includes the GitHub Pages origin.
- `MAX_UPLOAD_MB`: upload size limit (default: 100 MB).
- `CONVERSION_TIMEOUT_SECONDS`: per-conversion process timeout (default: 180 seconds).

Use hosting-level resource limits, request-rate limits and abuse monitoring before making a conversion server public. This project does not promise compatibility with every file format or every pair of formats.


## Publishing status

The static site is published from the repository root by the GitHub Actions workflow in `.github/workflows/pages.yml`.
