# Migration Corridor Explorer

[![Verify and deploy](https://github.com/Haardik11/migration-corridor-explorer/actions/workflows/verify-and-deploy.yml/badge.svg)](https://github.com/Haardik11/migration-corridor-explorer/actions/workflows/verify-and-deploy.yml)

An interactive visualisation of where the world's international migrants were born, where they live now, and how that changed between 1990 and 2024. Built with D3.js on the UN DESA *International Migrant Stock 2024* dataset.

**Live page:** https://haardik11.github.io/migration-corridor-explorer/

CS7DS4 / CSU44065 Data Visualization 2026-27, Assignment 3 (Addressing Complexity). Haardik Mago, Trinity College Dublin.

![Default view of the visualisation, 2024](docs/screenshot.png)

## Question

How have the main migration corridors shifted since 1990, and which countries have flipped from sending migrants to receiving them, or the other way round?

## Findings

All figures below are recomputed from the raw UN workbooks by `scripts/03_report_numbers.py` and listed in [report_numbers.txt](report_numbers.txt).

- The number of international migrants doubled, from 153.9 million in 1990 to 304.0 million in 2024.
- Migration has become less regional. The share of migrants living in their own world region fell from 53.6% to 48.1%.
- Conflict and labour demand created the fastest-growing corridors. Syria to Türkiye grew from 5,234 people to 3.56 million, and Venezuela to Colombia from 43,199 to 2.90 million. The flow from Central and Southern Asia to Northern Africa and Western Asia rose from 4.06 million to 19.53 million, with 93.7% of those migrants living in the six Gulf states.
- 46 countries with more than 500,000 people changed sides between 1990 and 2024. Ireland became a net receiver between 2010 and 2015: in 1990, 927,001 people born in Ireland lived abroad and 227,783 immigrants lived in Ireland, while by 2024 Ireland had 1,216,237 immigrants. Spain and the United Kingdom also became receivers. Syria, Venezuela and Ukraine became senders.
- The gender balance varies sharply by corridor. Only 7.9% of the 2.36 million Bangladeshi migrants in Saudi Arabia are women. In Hong Kong, 97.5% of migrants from the Philippines and 95.7% of migrants from Indonesia are women, the most female corridors of more than 100,000 people in the dataset. Across the world, women make up 48.0% of international migrants.

## Using the visualisation

![Guided tour, step 5, with the share-of-women colouring](docs/tour-and-women-layer.png)

The page has four linked views. Selecting a country, region or region pair in any of them updates the other three.

| View | Shows | Interaction |
|---|---|---|
| Map | The largest country-to-country corridors as curves that taper from the country of birth to the country of residence, with width proportional to the number of people. Countries are shaded by net balance (immigrants minus emigrants, as a percentage of population). Equal Earth projection. | Hover for values, click a country to focus on it, scroll or pinch to zoom, and choose to show the top 25, 50 or 100 corridors. |
| Between regions | A directed chord diagram of migrants moving between 8 world regions. | Click an arc to focus on a region, or a ribbon to map the corridors behind it. |
| Senders and receivers | Each country placed by emigrants (x) and immigrants (y) per 100 residents, on log scales. The diagonal marks equal numbers in and out, so a country that crosses it has flipped. | Hover or click a country to see its trail since 1990. "Show flipped countries" highlights the 46 that crossed. |
| Profile | Immigrants, emigrants and net balance over time for the current selection, with its main partner countries. | Click a year to jump to it, or a partner to focus on it. |

Other controls:

- **Colour by** switches between net balance and the share of women in each corridor and ribbon (purple for mostly men, grey for balanced, orange for mostly women). Countries are shown in grey while the second option is active, so only one colour scale is on screen at a time.
- **Take the tour** steps through seven annotated findings, setting the year, selection, colouring and zoom for each one, and then returns control to the viewer.
- **Play** animates every view from 1990 to 2024.
- **Keyboard:** the left and right arrow keys change the year, the space bar starts and stops the animation, and Esc ends the tour or clears the selection.

## Reproducibility

The site is deployed by the [Verify and deploy](.github/workflows/verify-and-deploy.yml) workflow. On each push to `main` it:

1. rebuilds `site/data/` from the two UN workbooks in `raw/` (scripts 01 and 02),
2. recomputes every figure quoted in the report and the guided tour with a separate script (03), which reads the raw workbook with its own code and checks each corridor on the page against it,
3. simulates protanopia, deuteranopia and tritanopia on the colours defined in `site/index.html` (script 04),
4. stops if any regenerated file differs from the committed version, and otherwise publishes `site/` to GitHub Pages.

The summary of each run in the **Actions** tab lists the recomputed figures and the colour check.

## Repository layout

```
raw/                         original UN DESA workbooks (unchanged)
scripts/
  01_process.py              raw workbooks -> site/data/migration.json
  02_map_and_centroids.mjs   country outlines and corridor end points -> site/data/
  03_report_numbers.py       independent recomputation of the quoted figures -> report_numbers.txt
  04_check_colours.py        colour vision deficiency check of the page palettes -> colour_check.txt
site/                        the published visualisation
  index.html                 page, styles and D3.js code
  data/                      migration.json, world-50m.json, centroids.json
  lib/                       local copies of D3.js, TopoJSON and the fonts
docs/                        screenshots used in this README
DATA.md                      data dictionary and processing decisions
report_numbers.txt           recomputed figures
colour_check.txt             colour check results
requirements.txt, package.json, package-lock.json   pinned dependencies
```

## Running locally

The page loads its data with `fetch`, which browsers block for files opened directly from disk, so it needs a local web server:

```bash
cd site
python3 -m http.server 8000
```

Then open http://localhost:8000. No internet connection is needed, because the libraries and fonts are stored in `site/lib/`.

To rebuild all data and checks from the raw workbooks:

```bash
pip install -r requirements.txt
npm ci
python scripts/01_process.py
node scripts/02_map_and_centroids.mjs
python scripts/03_report_numbers.py
python scripts/04_check_colours.py
```

## Deployment

GitHub Pages is set to build from **GitHub Actions** (Settings > Pages > Build and deployment > Source). Every push to `main` runs the workflow above and, if all checks pass, updates the live page.

## Data notes

- The UN figures are migrant **stocks**. A corridor counts the people born in one country who live in another at mid-year, not the number who moved in a given year.
- Migrants whose country of birth is unknown (7.3% of the 2024 total) are included in country totals but cannot be placed on a corridor or ribbon.
- Most countries count people born abroad, while some, including the Gulf states, count foreign citizens. Where censuses do not record sex, the UN estimates the split.
- Corridors that never reached 1,000 people are left out of the page data. This keeps 4,036 of the 9,345 corridors and 99.6% of all corridor stock. Totals are calculated before this step.

Field definitions and processing details are in [DATA.md](DATA.md).

## Sources and licences

- **Data:** United Nations Department of Economic and Social Affairs, Population Division (2024). *International Migrant Stock 2024* (POP/DB/MIG/Stock/Rev.2024). [CC BY 3.0 IGO](https://creativecommons.org/licenses/by/3.0/igo/). https://www.un.org/development/desa/pd/content/international-migrant-stock
- **Country outlines:** [Natural Earth](https://www.naturalearthdata.com/) (public domain), via [world-atlas](https://github.com/topojson/world-atlas).
- **Libraries:** [D3.js](https://d3js.org) v7 and [TopoJSON client](https://github.com/topojson/topojson-client), both under the ISC licence.
- **Fonts:** Inter and Archivo, under the SIL Open Font License 1.1.
- **Colour vision simulation:** G. M. Machado, M. M. Oliveira and L. A. F. Fernandes, "A physiologically-based model for simulation of color vision deficiency", *IEEE Transactions on Visualization and Computer Graphics* 15(6), 2009.
- **Code:** MIT licence, see [LICENSE](LICENSE).
