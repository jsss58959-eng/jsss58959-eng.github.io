# Parcel Index

[Browse the directory](https://jsss58959-eng.github.io/)

Independent field guides and interactive worksheets for 33 shopping platforms. Each platform has two separate directories. One contains an order checklist and three guides. The other contains an editable calculator, sample CSV and three worked examples. Each directory has its own static home, article URLs and XML sitemap.

Try the [KakoBuy guide](https://jsss58959-eng.github.io/kakobuy/) or the [KakoBuy spreadsheet](https://jsss58959-eng.github.io/kakobuy-spreadsheet/).

## Build

Use Python 3.10 or later. No third-party Python packages are required.

```sh
python3 build.py
python3 test.py
python3 -m http.server 8000 --directory dist
```

Open http://localhost:8000/. The GitHub Pages workflow tests the site and publishes only the contents of dist. It runs after changes to the main branch. The site uses root-relative paths. For a new host, update SITE_URL, replace the webmaster verification tags, and publish at the origin root.

## Project files

- content.json holds the platform notes, sources, checklists, example values and articles.
- build.py generates HTML, search metadata, XML and sample CSV files.
- app.js adds local checklists, live calculations, saving and CSV export. The public text and navigation work without a client-side router.
- style.css provides the desktop and mobile layouts.
- assets.json contains the image and font resources encoded for transport. Their original bytes are restored at build time. The bundled font licenses are in /assets/fonts.txt.
- test.py audits links, navigation, metadata, articles, and sitemaps before deployment.

## Scope

The worksheets use illustrative values. Platform terms and service availability may change. The guides are independent and do not represent the platforms. No purchase, checkout or account is required. Edits are local to the visitor’s browser. External category links are separate from the tools.
