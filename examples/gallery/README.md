# Gallery sources

One example per chart type in `kb/charts/`, 83 in all. The wiki's [Gallery](https://github.com/m4bwav/chartwright/wiki/Gallery) is built from this folder.

| Path | Holds |
|---|---|
| `gallery.json` | The manifest: the page groups, and for each chart either `build` (the arguments of `cw.py build`, Vega-Lite target) or `src` (a hand-written source), plus `shows` (what the picture shows) and `formula` (how the data becomes marks). |
| `data/*.csv` | Sample data for the 29 charts `cw.py build` draws. |
| `src/*.vl.json` | Hand-written Vega-Lite specs with their data inline (8 charts), following the recipes in the chart files. |
| `src/*.py` | Hand-written matplotlib scripts (46 charts). Each stands alone and writes `<slug>.png` into the folder it runs in. |

All the data is invented, and every picture says so in its source line. The one exception is `tile-grid-map.py`, which colours the US states by Census Bureau region.

```
python dev/build_gallery.py check                              # every kb chart has one entry, every file exists
python dev/build_gallery.py images --out ../chartwright.wiki/images
python dev/build_gallery.py pages --wiki ../chartwright.wiki   # Gallery.md and one Gallery-*.md per group
```

`images` runs, from the repository root, the same commands the wiki pages print: `cw.py build` then `cw.py render` for a `build` entry, `cw.py render` alone for a `src` entry. It needs `vl-convert-python` and `matplotlib`. `pages` takes the question, the "excels at" line, the limits and the target support from each chart's kb file, so the pages follow the knowledge base.

To add a chart type to the gallery after adding it to the knowledge base: add its entry to `gallery.json` and its slug to a page's `charts` list, run the three commands, and run the tests (`tests/test_gallery.py` fails while a kb chart has no entry).
