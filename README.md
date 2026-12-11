# Maya's bouquet

An animated, interactive bouquet website with a dated version history.

## Repository layout

```text
.
├── .github/
│   └── workflows/
│       └── pages.yml       # Deploys the site to GitHub Pages
├── site/
│   ├── index.html          # Website entry point
│   ├── versions.json       # Version picker manifest
│   └── versions/           # Bouquet animation data
├── main.py                # Bouquet renderer and local preview server
├── build.py               # Saves a new dated bouquet version
├── classic_bouquet.py      # Earlier drawing implementation
├── bouquet.html            # Standalone, no-server preview
├── netlify.toml            # Optional Netlify publish configuration
└── README.md
```

## Run locally

```bash
python main.py
``

Then open http://127.0.0.1:8000.

To save the current bouquet as a dated version and regenerate the standalone preview:

```bash
python build.py
```

To create a named version:

```bash
python build.py --label "Birthday"
``

The standalone `bouquet.html` can also be opened directly in a browser without a server.

## Website deployment

The GitHub Actions workflow in `.github/workflows/pages.yml` publishes the contents of `site/` to GitHub Pages whenever a commit is pushed to `main`. It can also be run manually from the Actions tab.

The site uses `site/versions.json` to load its version history. Every file referenced by that manifest must remain inside `site/versions/`.

Expected GitHub Pages address:

https://aae9408.github.io/Bouquet/

The repository can also be deployed with Netlify; `netlify.toml` is configured to publish `site/`.

## Version history

There is one version per day (Cairo time). Rebuilding on the same day replaces that day's version. The first bouquet has no recorded date. To give it one, edit its `date` in `site/versions.json` using the form `"YYYY-MM-DD"`.

## Controls

- Drag sideways to spin the bouquet.
- Space pauses or resumes animation.
- Left and right arrows change the selected bouquet.
- Use the date picker to jump to a specific version.
- Adjust spin speed, save a picture, or enter fullscreen.
