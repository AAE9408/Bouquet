"""Save the current bouquet as a dated version, and optionally publish the site.

    python build.py                      add today's version (only if the bouquet changed)
    python build.py --label "Birthday"   name the version
    python build.py --deploy             build, then publish with ShipStatic

Deploying needs Node.js and two environment variables:
    SHIP_TOKEN    your ShipStatic API key or deploy token
    SHIP_DOMAIN   the permanent address Maya visits
Earlier days are never rewritten. Building twice in one day replaces that day's version.
"""
import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import main

SITE = Path(__file__).resolve().parent / "site"
MANIFEST = SITE / "versions.json"


def today():
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo("Africa/Cairo")).date().isoformat()
    except Exception:  # Windows without the tzdata package
        return datetime.date.today().isoformat()


_SCENE = None


def _init_worker():
    global _SCENE
    _SCENE = main.build_scene()


def _frame(i):
    chars, colors = main.render(_SCENE, i / main.FRAME_COUNT)
    text = "".join("".join(row) for row in chars)
    codes = [0 if ch == " " and c != main.OUTLINE else c
             for rc, rcol in zip(chars, colors) for ch, c in zip(rc, rcol)]
    return text, codes


def render_all():
    from multiprocessing import Pool
    with Pool(initializer=_init_worker) as pool:
        results = pool.map(_frame, range(main.FRAME_COUNT), chunksize=4)
    palette, frames = [], []
    for text, codes in results:
        out = []
        for color in codes:
            if color not in palette:
                palette.append(color)
            out.append(chr(0x30 + palette.index(color)))
        frames.append([text, "".join(out)])
    return {"format": "cells", "glow": True, "fps": main.FPS, "cols": main.COLS, "rows": main.ROWS,
            "palette": palette, "frames": frames}


def build(label):
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    data = json.dumps(render_all(), ensure_ascii=False, separators=(",", ":"))
    latest = manifest[-1]
    if (SITE / latest["file"]).read_text(encoding="utf-8") == data:
        if label:
            latest["label"] = label
            print(f"Renamed the latest version to {label!r}.")
        else:
            print("The bouquet has not changed, so no new version was added.")
    else:
        date = today()
        entry = {"id": date, "date": date, "label": label or "Bouquet",
                 "file": f"versions/{date}.json"}
        old = next((v for v in manifest if v["id"] == date), None)
        if old and not label:
            entry["label"] = old["label"]
        (SITE / entry["file"]).write_text(data, encoding="utf-8")
        manifest = [v for v in manifest if v["id"] != date] + [entry]
        print(f"Saved version {date}.")
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")


def standalone():
    """Write bouquet.html: one file that works when double-clicked, with no server."""
    files = {"versions.json": json.loads(MANIFEST.read_text(encoding="utf-8"))}
    for version in files["versions.json"]:
        files[version["file"]] = json.loads((SITE / version["file"]).read_text(encoding="utf-8"))
    # Escaping "<" stops text inside the data from closing the script tag.
    data = json.dumps(files, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    page = (SITE / "index.html").read_text(encoding="utf-8")
    page = page.replace("  <script>\n", f"  <script>window.BOUQUETS = {data};</script>\n  <script>\n", 1)
    (SITE.parent / "bouquet.html").write_text(page, encoding="utf-8")


def deploy():
    missing = [n for n in ("SHIP_TOKEN", "SHIP_DOMAIN") if not os.environ.get(n)]
    if missing:
        sys.exit("Not deployed. Set " + " and ".join(missing) + " first (see README.md).")
    npx = shutil.which("npx")
    if not npx:
        sys.exit("Not deployed. Install Node.js first, because npx was not found.")
    subprocess.run([npx, "-y", "@shipstatic/ship", str(SITE),
                    "--domain", os.environ["SHIP_DOMAIN"]], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--label")
    parser.add_argument("--deploy", action="store_true")
    args = parser.parse_args()
    build(args.label)
    standalone()
    if args.deploy:
        deploy()
