# #30DayMapChallenge 2026 – Hans van der Kwast

Code for my 30 maps of the #30DayMapChallenge 2026, made with QGIS 4.4. The story behind every map, and how it was made, is in the blog post on [qwast-gis.com](https://qwast-gis.com).

This year I worked with Claude (Anthropic) on ideas, scripts and the finishing touches of the posters. The maps were made in QGIS; the posters were composed from the QGIS exports with Python (Pillow).

## Structure

```
dayNN/            scripts that prepare, analyse or style data in QGIS
dayNN/poster/     scripts that compose the square 2400 × 2400 poster from the QGIS export (+ .pgw)
common/           helpers shared by the poster scripts (fonts, supersampled text, RD conversion)
tools/            other tools, e.g. collecting Mastodon statistics of the posts
```

Days 6, 7 and 10 have no code here. Day 6 was animated with the QGIS Temporal Controller, Day 7 was a 10 minute map, and Day 10 was made entirely by prompting the TerraLab AI Agent plugin.

## Running the scripts

- **QGIS scripts** (`dayNN/*.py`) run in the QGIS 4.4 Python console (Plugins › Python Console › Show Editor › Open › Run), unless the docstring says otherwise. Set the paths at the top of each script (data was kept under `E:/30DayMapChallenge2026/DayNN`).
- **Processing scripts** (Day 30, `stripkaart_algorithm.py`): Processing Toolbox › Scripts › Add Script to Toolbox.
- **Graphical model** (Day 29): run `make_burn_model.py` once; it saves `day29_burn_channels.model3` to your Processing models folder.
- **Poster scripts** (`dayNN/poster/*.py`) are plain Python 3 with Pillow and NumPy. They read the QGIS export and its world file, and load `common/helpers_src.py` with `exec(open(...).read())`. The paths in them point to my working folders: change them to yours. The fonts are Lora and Poppins (Google Fonts, OFL).

## Data

The data are not included. Each day's script names its source, and the blog post lists all data sources with links. Please respect the licence and attribution of each source (e.g. © OpenStreetMap contributors, AHN, PDOK, CBS, Copernicus, NASA FIRMS, HydroSHEDS).

## Licence

[TODO: choose a licence, e.g. MIT for the code]
