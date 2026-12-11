# Maya's bouquet

    python build.py            # save today's version if the bouquet changed
    python main.py             # preview at http://127.0.0.1:8000
    python build.py --deploy   # save and publish

Double-click `bouquet.html` to view it without Python or a server. `build.py` recreates that file.

`site/` is the whole website. The version history is in `site/versions/`, so keep that folder.

## One-time setup for automatic updates

1. Create a ShipStatic account at https://my.shipstatic.com and get an API key or deploy token.
2. Choose Maya's permanent address and reserve it (`ship domains set <name>`; see
   https://docs.shipstatic.com/cli).
3. Put this folder, including the hidden `.github` folder, in a GitHub repository on branch `main`.
4. In the repository, open Settings, then Secrets and variables, then Actions:
   add the secret `SHIP_TOKEN` and the variable `SHIP_DOMAIN`.

After that, each change you push to `main` saves a version and publishes the site.
You can also run it by hand from the Actions tab. Run `git pull` before your next edit,
because the workflow commits the saved version back to the repository.

To publish from your own computer, set `SHIP_TOKEN` and `SHIP_DOMAIN`, then run
`python build.py --deploy` (needs Node.js).

## Versions

There is one version per day (Cairo time). Rebuilding on the same day replaces that day's version.
The first bouquet has no recorded date. To give it one, edit its `date` in `site/versions.json`
using the form `"YYYY-MM-DD"`.

## Netlify

`netlify.toml` still works if you host there instead: it publishes `site/`.

## Blue bouquet

`main.py` now draws the blue bouquet. The earlier bouquets are kept as versions, and `classic_bouquet.py` is the old drawing code for reference.
On the page: drag to spin, Space to pause, left and right arrows change bouquet, and there are speed, save-picture and fullscreen buttons.
