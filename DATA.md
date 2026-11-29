# Data dictionary and processing decisions

## Source

Two workbooks from the UN DESA Population Division's *International Migrant Stock 2024* (CC BY 3.0 IGO), kept unchanged in `raw/`:

| File | Used for |
|---|---|
| `undesa_pd_2024_ims_stock_by_sex_destination_and_origin.xlsx`, Table 1 | Migrant stock for every origin-destination pair, both sexes and women, mid-year 1990, 1995, 2000, 2005, 2010, 2015, 2020 and 2024 |
| `undesa_pd_2024_ims_stock_by_sex_and_destination.xlsx`, Table 2 | Total population of each country (thousands), for rates per 100 residents |

A *migrant* is a person living outside their country of birth (or, in some countries, of citizenship) at mid-year.

## Processing (`scripts/01_process.py`)

1. Read Table 1 (both-sexes columns 7-14 and female columns 23-30).
2. Keep rows whose destination is a country or area (UN M49 code below 900). Origins split into countries and areas, or aggregates ("World", "Other", unknown).
3. Assign each country to one of 8 regions, based on the UN geoscheme sub-region it is listed under:

   | Region on the page | UN sub-regions (M49 codes) |
   |---|---|
   | Northern America | 905 |
   | Latin America & Caribbean | 915, 916, 931 |
   | Europe | 923, 924, 925, 926 |
   | Sub-Saharan Africa | 910, 911, 913, 914 |
   | N. Africa & W. Asia | 912, 922 |
   | Central & Southern Asia | 5500, 5501 |
   | Eastern & SE Asia | 906, 920 |
   | Oceania | 927, 928, 954, 957 |

4. Join population from the second workbook. Its location-code column is empty, so rows are matched to Table 1 of the same workbook by row index, with an automatic name check.
5. Derive immigrants, emigrants, net balance, rates per 100 residents, share of women, the region-to-region matrices and the unknown-origin totals. All totals are computed **before** pruning.
6. Remove corridors that never reached 1,000 people in any year are removed from the output. This keeps 4,036 of 9,345 non-zero corridors and 99.6% of corridor stock (2024).

`scripts/02_map_and_centroids.mjs` adds the country outlines and one end point per country: the centroid of its largest polygon, so overseas territories do not pull France, Norway or the USA into the ocean. Eight small territories without outlines get hand-set points.

## `site/data/migration.json`

| Field | Type | Meaning |
|---|---|---|
| `source` | text | Citation of the UN dataset |
| `years` | 8 integers | 1990, 1995, 2000, 2005, 2010, 2015, 2020, 2024. Every array below has one value per year in this order |
| `regions` | list of {`key`, `name`} | The 8 regions, in the order they sit around the chord diagram |
| `countries[].id` | integer | UN M49 code (matches the map's country ids) |
| `countries[].name` | text | UN country or area name |
| `countries[].reg` | integer | Index into `regions` |
| `countries[].imm` | 8 integers | Immigrants: people living here who were born abroad (all origins, including unknown) |
| `countries[].emi` | 8 integers | Emigrants: people born here living in any other country |
| `countries[].pop` | 8 integers | Total population |
| `countries[].unk` | 8 integers | Immigrants whose origin is unknown or not a single country |
| `countries[].immF` | 8 integers | Share of women among immigrants, % (-1 = no immigrants) |
| `countries[].emiF` | 8 integers | Share of women among emigrants, % (-1 = no emigrants) |
| `corridors[]` | 18 values each | `[origin id, destination id, stock ×8, share of women % ×8]`, sorted by 2024 stock, largest first |
| `regionMatrix` | 8 × 8 × 8 integers | `[year][region of birth][region of residence]` stock, summed from all corridors before pruning |
| `regionMatrixF` | 8 × 8 × 8 integers | The same for women |
| `worldTotal` | 8 integers | Sum of immigrants over all countries (matches the UN "World" row) |
| `unknownOrigin` | 8 integers | Sum of `unk` over all countries |

## Derived on the page

- **Net balance:** `imm - emi`. As a % of population it gives the map colour (9 classes: -20, -10, -5, -1, +1, +5, +10, +20).
- **Rates per 100 residents:** `imm / pop × 100` and `emi / pop × 100`. They are the axes of the senders-and-receivers plot, which shows countries with over 500,000 people.
- **Flipped:** the sign of the net balance in the chosen year differs from 1990. The interval is the first pair of years between which the sign changed.
- **Share-of-women classes:** under 30, 30-45, 45-55, 55-70 and over 70%.

## Known limits

- The lines show where people live, not how many moved in a given year.
- 7.3% of the 2024 stock has an unknown origin and cannot appear on any corridor.
- The definition of "migrant" (born abroad vs foreign citizen) differs between countries, and some sex splits are UN estimates rather than counts.
