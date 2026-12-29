"""
Step 1 of the pipeline: UN workbooks -> site/data/migration.json.

Run from the repository root:  python scripts/01_process.py
(optional arguments: raw-folder output-file)

Input  : UN DESA International Migrant Stock 2024 (two official workbooks in raw/)
Output : site/data/migration.json  (compact JSON consumed by the D3.js page)

Steps
 1. Read Table 1 of the destination-and-origin workbook (both sexes, 1990-2024).
 2. Keep rows whose destination is a country/area (UN M49 code < 900) and split
    origins into (a) countries/areas and (b) unknown/aggregate origins ("Other").
 3. Assign every country to one of 8 world regions using the UN geoscheme
    sub-region it is listed under in the workbook.
 4. Derive per-country attributes: immigrants, emigrants, net balance,
    population, immigrants/emigrants per 100 residents.
 5. Aggregate an 8x8 region-to-region matrix per year (for the chord diagram).
 6. Read the female columns of the same table: share of women per corridor,
    per country (immigrants and emigrants) and per region pair (female counts).
 7. Keep country-to-country corridors (pruned to corridors that reached
    at least MIN_CORRIDOR people in some year, to keep the file small;
    all totals above are computed before pruning, so nothing is lost there).
"""
import json, sys
import openpyxl

RAW = sys.argv[1] if len(sys.argv) > 1 else "raw"
OUT = sys.argv[2] if len(sys.argv) > 2 else "site/data/migration.json"
YEARS = [1990, 1995, 2000, 2005, 2010, 2015, 2020, 2024]
MIN_CORRIDOR = 1000

# UN geoscheme sub-region code -> display region (8 regions)
SUB2REG = {
    910: "SSA", 911: "SSA", 913: "SSA", 914: "SSA",          # Sub-Saharan Africa
    912: "NAWA", 922: "NAWA",                                  # N. Africa & W. Asia
    5500: "CSA", 5501: "CSA",                                  # Central & Southern Asia
    906: "ESEA", 920: "ESEA",                                  # Eastern & SE Asia
    923: "EUR", 924: "EUR", 925: "EUR", 926: "EUR",            # Europe
    905: "NAM",                                                # Northern America
    915: "LAC", 916: "LAC", 931: "LAC",                        # Latin America & Caribbean
    927: "OCE", 928: "OCE", 954: "OCE", 957: "OCE",            # Oceania
}
REGIONS = [  # order = order around the chord circle (roughly west->east)
    ("NAM", "Northern America"), ("LAC", "Latin America & Caribbean"),
    ("EUR", "Europe"), ("SSA", "Sub-Saharan Africa"),
    ("NAWA", "N. Africa & W. Asia"), ("CSA", "Central & Southern Asia"),
    ("ESEA", "Eastern & SE Asia"), ("OCE", "Oceania"),
]
REG_IDX = {k: i for i, (k, _) in enumerate(REGIONS)}


def num(v):
    if v is None or v == "" or isinstance(v, str):
        return 0
    return int(round(float(v)))


def clean_name(s):
    return s.replace("*", "").strip()


# ---------------------------------------------------------------- Table 1
wb = openpyxl.load_workbook(f"{RAW}/undesa_pd_2024_ims_stock_by_sex_destination_and_origin.xlsx", read_only=True)
ws = wb["Table 1"]
rows = list(ws.iter_rows(min_row=12, values_only=True))
# columns: 0 idx,1 dest name,2 coverage,3 data type,4 dest code,5 origin name,6 origin code,
#          7..14 both sexes, 15..22 male, 23..30 female (1990..2024)
countries = {}          # code -> dict
order_sub = None
last_dest = None
for r in rows:
    dcode = r[4]
    if dcode != last_dest:
        last_dest = dcode
        if dcode in SUB2REG:
            order_sub = dcode
        elif dcode < 900 and dcode not in countries:
            countries[dcode] = {"id": dcode, "name": clean_name(r[1]),
                                "sub": order_sub, "reg": SUB2REG.get(order_sub),
                                "dtype": (r[3] or "").strip()}

# Australia/New Zealand header uses code 927 which is also a sub-region
assert all(c["reg"] for c in countries.values()), [c for c in countries.values() if not c["reg"]]
codes = set(countries)

corr = {}                         # (o,d) -> [8]
corrF = {}                        # (o,d) -> [8] female
immF = {c: [0] * 8 for c in codes}
emiF = {c: [0] * 8 for c in codes}
imm = {c: [0] * 8 for c in codes}  # destination totals (origin = World)
emi = {c: [0] * 8 for c in codes}  # origin totals (destination = World)
unknown_in = {c: [0] * 8 for c in codes}
known_in = {c: [0] * 8 for c in codes}
for r in rows:
    d, o = r[4], r[6]
    vals = [num(v) for v in r[7:15]]
    fem = [num(v) for v in r[23:31]]
    if d == 900 and o in codes:
        emi[o] = vals; emiF[o] = fem
    if d not in codes:
        continue
    if o == 900:
        imm[d] = vals; immF[d] = fem
    elif o in codes:
        if any(vals):
            corr[(o, d)] = vals
            corrF[(o, d)] = fem
            for i, v in enumerate(vals):
                known_in[d][i] += v

for c in codes:
    for i in range(8):
        unknown_in[c][i] = max(0, imm[c][i] - known_in[c][i])

# ---------------------------------------------------------------- population
wb2 = openpyxl.load_workbook(f"{RAW}/undesa_pd_2024_ims_stock_by_sex_and_destination.xlsx", read_only=True)
# Table 2 (population, thousands) has an empty location-code column, so rows are
# matched to codes through the shared row index of Table 1 in the same workbook.
idx2code = {}
for r in wb2["Table 1"].iter_rows(min_row=12, values_only=True):
    if isinstance(r[0], int) and isinstance(r[4], (int, float)):
        idx2code[r[0]] = (int(r[4]), clean_name(r[1]))
pop = {}
for r in wb2["Table 2"].iter_rows(min_row=12, values_only=True):
    if not isinstance(r[0], int) or r[0] not in idx2code:
        continue
    code, nm = idx2code[r[0]]
    assert clean_name(r[1]) == nm, (r[1], nm)          # sanity check on alignment
    if code in codes:
        pop[code] = [int(round(float(v) * 1000)) if v not in (None, "") else 0 for v in r[4:12]]
missing_pop = [countries[c]["name"] for c in codes if c not in pop]

# ---------------------------------------------------------------- region matrix
mats = []
for i in range(8):
    m = [[0] * 8 for _ in REGIONS]
    for (o, d), v in corr.items():
        m[REG_IDX[countries[o]["reg"]]][REG_IDX[countries[d]["reg"]]] += v[i]
    mats.append(m)
matsF = []
for i in range(8):
    m = [[0] * 8 for _ in REGIONS]
    for (o, d), v in corrF.items():
        m[REG_IDX[countries[o]["reg"]]][REG_IDX[countries[d]["reg"]]] += v[i]
    matsF.append(m)

def share(f, t):  # integer % of women, -1 where there is no stock
    return [round(100 * a / b) if b else -1 for a, b in zip(f, t)]
unknown_total = [sum(unknown_in[c][i] for c in codes) for i in range(8)]
world_total = [sum(imm[c][i] for c in codes) for i in range(8)]

# ---------------------------------------------------------------- output
kept = {k: v for k, v in corr.items() if max(v) >= MIN_CORRIDOR}
out = {
    "source": "UN DESA Population Division (2024). International Migrant Stock 2024 (POP/DB/MIG/Stock/Rev.2024). CC BY 3.0 IGO.",
    "years": YEARS,
    "regions": [{"key": k, "name": n} for k, n in REGIONS],
    "countries": [
        {"id": c, "name": countries[c]["name"], "reg": REG_IDX[countries[c]["reg"]],
         "imm": imm[c], "emi": emi[c], "pop": pop.get(c, [0] * 8), "unk": unknown_in[c],
         "immF": share(immF[c], imm[c]), "emiF": share(emiF[c], emi[c])}
        for c in sorted(codes)
    ],
    "corridors": [[o, d] + v + share(corrF[(o, d)], v) for (o, d), v in sorted(kept.items(), key=lambda kv: -kv[1][-1])],
    "regionMatrix": mats,
    "regionMatrixF": matsF,
    "worldTotal": world_total,
    "unknownOrigin": unknown_total,
}
with open(OUT, "w") as f:
    json.dump(out, f, separators=(",", ":"))

# ---------------------------------------------------------------- report numbers
print("countries/areas:", len(codes), "| missing population:", missing_pop)
print("corridors non-zero:", len(corr), "| kept (>= %d):" % MIN_CORRIDOR, len(kept))
print("cells = countries x countries x years:", len(codes) ** 2 * 8)
print("world total by year:", world_total)
print("unknown-origin share by year (%):", [round(100 * u / w, 2) for u, w in zip(unknown_total, world_total)])
kept_share = [sum(v[i] for v in kept.values()) / sum(v[i] for v in corr.values()) for i in range(8)]
print("share of corridor stock kept after pruning (%):", [round(100 * s, 3) for s in kept_share])
by_reg = {}
for c in codes:
    by_reg.setdefault(countries[c]["reg"], 0)
    by_reg[countries[c]["reg"]] += 1
print("countries per region:", by_reg)
top = sorted(corr.items(), key=lambda kv: -kv[1][-1])[:12]
for (o, d), v in top:
    print(f"  {countries[o]['name']} -> {countries[d]['name']}: 1990 {v[0]:,}  2024 {v[-1]:,}")
ire = 372
print("Ireland imm", imm[ire], "\nIreland emi", emi[ire], "\nIreland pop", pop[ire])
flips = []
for c in codes:
    n0 = imm[c][0] - emi[c][0]; n1 = imm[c][-1] - emi[c][-1]
    if pop.get(c, [0])[-1] >= 1_000_000 and (n0 < 0) != (n1 < 0):
        flips.append((countries[c]["name"], n0, n1))
print("flipped sign 1990->2024 (pop>=1M):", len(flips))
for f in sorted(flips, key=lambda x: -abs(x[2] - x[1]))[:30]:
    print("  ", f)

# ---------------------------------------------------------------- sex breakdown checks
bad = [k for k in corr if any(f > t for f, t in zip(corrF[k], corr[k]))]
print("corridors with female > total:", len(bad))
wf = [sum(immF[c][i] for c in codes) for i in range(8)]
print("world share of women among migrants (%):", [round(100 * a / b, 1) for a, b in zip(wf, world_total)])
tot24 = sum(v[-1] for v in corr.values())
for lo, hi in [(0, 30), (30, 45), (45, 55), (55, 70), (70, 101)]:
    n = sum(1 for k, v in corr.items() if v[-1] and lo <= 100 * corrF[k][-1] / v[-1] < hi)
    st = sum(v[-1] for k, v in corr.items() if v[-1] and lo <= 100 * corrF[k][-1] / v[-1] < hi)
    print(f"  women {lo}-{hi}%: {n} corridors, {100*st/tot24:.1f}% of corridor stock")
big = [(k, v[-1], 100 * corrF[k][-1] / v[-1]) for k, v in corr.items() if v[-1] >= 300000]
print("most male-dominated big corridors:")
for k, v, f in sorted(big, key=lambda x: x[2])[:8]:
    print(f"  {countries[k[0]]['name']} -> {countries[k[1]]['name']}: {v:,} {f:.1f}% women")
print("most female-dominated big corridors (>=100k):")
big2 = [(k, v[-1], 100 * corrF[k][-1] / v[-1]) for k, v in corr.items() if v[-1] >= 100000]
for k, v, f in sorted(big2, key=lambda x: -x[2])[:8]:
    print(f"  {countries[k[0]]['name']} -> {countries[k[1]]['name']}: {v:,} {f:.1f}% women")
for c in (682, 784, 634, 414, 344, 372, 826, 840, 608):
    print(f"  {countries[c]['name']}: immigrants women {share(immF[c], imm[c])[-1]}% (1990 {share(immF[c], imm[c])[0]}%) | emigrants women {share(emiF[c], emi[c])[-1]}%")
names = {k: n for k, n in REGIONS}
m, mf = mats[-1], matsF[-1]
print("region pairs 2024 share women:")
for i in range(8):
    for j in range(8):
        if m[i][j] > 3e6:
            print(f"  {REGIONS[i][0]}->{REGIONS[j][0]}: {m[i][j]/1e6:.1f}M {100*mf[i][j]/m[i][j]:.1f}% women")

# ---------------------------------------------------------------- figures quoted in the guided tour
GULF = {682, 784, 414, 634, 512, 48}   # Saudi Arabia, UAE, Kuwait, Qatar, Oman, Bahrain
csa, nawa = REG_IDX["CSA"], REG_IDX["NAWA"]
rib = [(k, v) for k, v in corr.items() if REG_IDX[countries[k[0]]["reg"]] == csa and REG_IDX[countries[k[1]]["reg"]] == nawa]
rib90, rib24 = sum(v[0] for k, v in rib), sum(v[-1] for k, v in rib)
gulf24 = sum(v[-1] for k, v in rib if k[1] in GULF)
print(f"tour 2: C&S Asia -> N.Africa & W.Asia {rib90:,} (1990) -> {rib24:,} (2024); Gulf share {100*gulf24/rib24:.1f}%")
print(f"tour 3: Syria emigrants {emi[760][0]:,} (1990) -> {emi[760][-1]:,} (2024); in Turkiye {corr[(760, 792)][-1]:,}")
print(f"tour 4: Ireland emigrants {emi[372][0]:,} (1990), immigrants {imm[372][0]:,} (1990) -> {imm[372][-1]:,} (2024)")
