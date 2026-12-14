# Independent shopping guides and spreadsheets

[Visit the active site](https://jsss58959-eng.github.io/) · [Sitemap](https://jsss58959-eng.github.io/sitemap.xml) · [Builds and downloads](https://github.com/jsss58959-eng/jsss58959-eng.github.io/actions/workflows/standalone.yml)

This repository contains the source for 33 field guides and 33 spreadsheet sites. Each runs independently. A guide offers a checklist and three articles. A spreadsheet site offers an interactive calculator, CSV export and three worked examples. Each has its own static pages, navigation, images and sitemap.

## Publishing

The `Publish independent Pages site` workflow builds and validates all 66 templates. The `standalone-sites-66` artifact contains all standalone folders with proposed hostnames. A folder name does not establish ownership or imply the website is live. Only the site selected in `.github/workflows/standalone.yml` is published on this repository’s GitHub Pages domain. The active configuration uses the root domain and four canonical URLs. The earlier directory workflow is inactive.

The build derives the public hostname from the repository owner and replaces the template hostname in the selected site's canonical URLs, metadata, structured data, robots.txt and sitemap. Only the configured owner receives its own public webmaster verification tags.

## Rebuild locally

Use Python 3.11 or later in a fresh checkout. No external Python packages are needed.

```sh
python3 build.py
python3 test.py
python3 standalone.py
python3 qa66.py release/sites
GITHUB_REPOSITORY=jsss58959-eng/jsss58959-eng.github.io python3 publish_one.py kakobuy-guide
python3 -m http.server 8000 --directory public
```

Open http://localhost:8000/ to preview the selected site. The `dist` folder is an intermediate build. The public deployment uses only `public/`. The `release/sites/` folders can be tested separately.

## Content and scope

Edit platform facts, articles and sample calculations in `content.json`. The files `style.css` and `app.js` supply the shared layout and interactions. `assets.json` contains encoded image and font files. Bundled font licenses are available at `assets/fonts.txt` on every site.

The guides are independent of the featured platforms. Numeric examples are illustrative. Edits remain in the visitor’s browser. The tools require no account or purchase. Shopping and category links open an external catalogue.
