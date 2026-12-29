"""
Step 3 of the pipeline: recompute every figure quoted in the report and the guided tour.

Run from the repository root:  python scripts/03_report_numbers.py
Writes report_numbers.txt.

This script does not import or reuse 01_process.py. It reads the raw UN workbook again with
its own code, so the figures are checked by a second, independent path. It takes only the
list of countries and their regions from site/data/migration.json, and it also checks that
every corridor in that file matches the raw workbook exactly.
"""
import json
import sys
import openpyxl

RAW = "raw/undesa_pd_2024_ims_stock_by_sex_destination_and_origin.xlsx"
POPRAW = "raw/undesa_pd_2024_ims_stock_by_sex_and_destination.xlsx"
SITE = "site/data/migration.json"
OUT = "report_numbers.txt"
Y = [1990, 1995, 2000, 2005, 2010, 2015, 2020, 2024]
WORLD = 900

site = json.load(open(SITE))
regions = [r["name"] for r in site["regions"]]
reg = {c["id"]: c["reg"] for c in site["countries"]}
name = {c["id"]: c["name"] for c in site["countries"]}
ids = set(reg)
code = {n: i for i, n in name.items()}


def val(x):
    return 0 if x in (None, "") or isinstance(x, str) else int(round(float(x)))


# ------------------------------------------------------------------ raw workbook, read afresh
total = {}        # (origin, destination) -> 8 values, both sexes
female = {}       # (origin, destination) -> 8 values, women
world_row = None
for r in openpyxl.load_workbook(RAW, read_only=True)["Table 1"].iter_rows(min_row=12, values_only=True):
    d, o = r[4], r[6]
    if d == WORLD and o == WORLD:
        world_row = [val(v) for v in r[7:15]]
    if isinstance(d, int) and isinstance(o, int):
        total[(o, d)] = [val(v) for v in r[7:15]]
        female[(o, d)] = [val(v) for v in r[23:31]]

pop = {}
wb = openpyxl.load_workbook(POPRAW, read_only=True)
row_code = {r[0]: r[4] for r in wb["Table 1"].iter_rows(min_row=12, values_only=True) if isinstance(r[0], int)}
for r in wb["Table 2"].iter_rows(min_row=12, values_only=True):
    c = row_code.get(r[0]) if isinstance(r[0], int) else None
    if c in ids:
        pop[c] = [round(float(v) * 1000) if v not in (None, "") else 0 for v in r[4:12]]

corr = {k: v for k, v in total.items() if k[0] in ids and k[1] in ids and any(v)}
imm = {c: total.get((WORLD, c), [0] * 8) for c in ids}
emi = {c: total.get((c, WORLD), [0] * 8) for c in ids}
immF = {c: female.get((WORLD, c), [0] * 8) for c in ids}
net = {c: [a - b for a, b in zip(imm[c], emi[c])] for c in ids}

lines = []
def out(label, value, where):
    lines.append(f"{label:<62} {value:>22}   [{where}]")
def M(v):
    return f"{v / 1e6:.2f}M"
def pct(a, b):
    return f"{100 * a / b:.1f}%"
def flip_interval(c):
    s = [1 if v > 0 else -1 if v < 0 else 0 for v in net[c]]
    for i in range(1, 8):
        if s[i] and s[i] != s[i - 1]:
            return f"{Y[i - 1]}-{Y[i]}"
    return "none"
def reg_sum(ro, rd, i, src=corr):
    return sum(v[i] for (o, d), v in src.items() if (o, d) in corr and reg[o] == ro and reg[d] == rd)

R = {n: i for i, n in enumerate(regions)}
CSA, NAWA, ESEA, NAM = R["Central & Southern Asia"], R["N. Africa & W. Asia"], R["Eastern & SE Asia"], R["Northern America"]
GULF = {code[n] for n in ["Saudi Arabia", "United Arab Emirates", "Kuwait", "Qatar", "Oman", "Bahrain"]}
IRL, SYR, TUR, MEX, USA = code["Ireland"], code["Syrian Arab Republic"], code["Türkiye"], code["Mexico"], code["United States of America"]
SAU, BGD, HKG, PHL, IDN = code["Saudi Arabia"], code["Bangladesh"], code["China, Hong Kong SAR"], code["Philippines"], code["Indonesia"]
VEN, COL, RUS, UKR = code["Venezuela (Bolivarian Republic of)"], code["Colombia"], code["Russian Federation"], code["Ukraine"]

# ------------------------------------------------------------------ cross-check against the site data
mismatch = 0
for r in site["corridors"]:
    o, d, v, f = r[0], r[1], r[2:10], r[10:18]
    expect_f = [round(100 * a / b) if b else -1 for a, b in zip(female[(o, d)], v)]
    if total[(o, d)] != v or expect_f != f:
        mismatch += 1
lines.append("CROSS-CHECK")
out("Corridors in site data that differ from the raw workbook", mismatch, "must be 0")
out("World total, sum of countries vs UN 'World' row (2024)", f"{sum(imm[c][7] for c in ids):,} / {world_row[7]:,}", "data check")
lines.append("")

lines.append("DATASET (report section 1)")
out("Countries and areas", len(ids), "s1")
out("Non-zero country-to-country corridors", f"{len(corr):,}", "s1")
out("Possible values, countries x countries x years", f"{len(ids) ** 2 * 8:,}", "s1")
kept = [k for k, v in corr.items() if max(v) >= 1000]
out("Corridors kept (reached 1,000 people in some year)", f"{len(kept):,}", "s1 pre-processing")
out("Share of corridor stock kept (2024)", pct(sum(corr[k][7] for k in kept), sum(v[7] for v in corr.values())), "s1 pre-processing")
out("World migrant stock 1990", M(world_row[0]), "s1, tour 1")
out("World migrant stock 2024", M(world_row[7]), "s1, tour 1")
known = sum(v[7] for v in corr.values())
out("Unknown or non-country origin, share of 2024 stock", pct(world_row[7] - known, world_row[7]), "s1, page footer")
out("Largest corridor 2024, Mexico -> USA", M(corr[(MEX, USA)][7]), "s1 complexity")
small = sum(1 for v in corr.values() if 0 < v[7] < 1000)
out("Non-zero corridors under 1,000 people (2024)", pct(small, sum(1 for v in corr.values() if v[7] > 0)), "s1 'most hold under 1,000'")
lines.append("")

lines.append("IRELAND (report s1, tour 4)")
out("Born in Ireland, living abroad, 1990", f"{emi[IRL][0]:,}", "s1, tour 4")
out("Immigrants living in Ireland, 1990", f"{imm[IRL][0]:,}", "s1, tour 4")
out("Immigrants living in Ireland, 2024", f"{imm[IRL][7]:,}", "s1, tour 4")
out("Born in Ireland, living abroad, 2024", f"{emi[IRL][7]:,}", "s1")
out("Net balance changed sign between", flip_interval(IRL), "s1, s6, tour 4")
lines.append("")

lines.append("CORRIDORS AND REGIONS (report s5-s6, tour 2-3)")
r90, r24 = reg_sum(CSA, NAWA, 0), reg_sum(CSA, NAWA, 7)
out("Central & Southern Asia -> N. Africa & W. Asia, 1990", M(r90), "s5, tour 2")
out("Central & Southern Asia -> N. Africa & W. Asia, 2024", M(r24), "s5, tour 2")
g = sum(v[7] for (o, d), v in corr.items() if reg[o] == CSA and reg[d] == NAWA and d in GULF)
out("  of which living in the six Gulf states (2024)", pct(g, r24), "tour 2 'about 94%'")
out("Born in Syria, living abroad, 1990", f"{emi[SYR][0]:,}", "tour 3")
out("Born in Syria, living abroad, 2024", f"{emi[SYR][7]:,}", "tour 3")
out("Syria -> Türkiye, 1990", f"{corr[(SYR, TUR)][0]:,}", "s6, tour 3")
out("Syria -> Türkiye, 2024", f"{corr[(SYR, TUR)][7]:,}", "s6, tour 3")
out("Syria net balance changed sign between", flip_interval(SYR), "tour 3")
out("Venezuela -> Colombia, 1990 / 2024", f"{corr[(VEN, COL)][0]:,} / {corr[(VEN, COL)][7]:,}", "background")
out("Russia -> Ukraine / Ukraine -> Russia (2024)", f"{M(corr[(RUS, UKR)][7])} / {M(corr[(UKR, RUS)][7])}", "s6 weakness 2")
for i in (0, 7):
    within = sum(v[i] for (o, d), v in corr.items() if reg[o] == reg[d])
    out(f"Share of mapped migrants living in their own region, {Y[i]}", pct(within, sum(v[i] for v in corr.values())), "s6")
flips = [c for c in ids if pop.get(c, [0] * 8)[7] >= 500_000 and net[c][0] and net[c][7] and (net[c][0] > 0) != (net[c][7] > 0)]
out("Countries (population 500k+) whose net balance flipped since 1990", len(flips), "s6, tour 7")
for n in ["Spain", "United Kingdom", "Syrian Arab Republic", "Venezuela (Bolivarian Republic of)", "Ukraine"]:
    c = code[n]
    out(f"  {n}", ("sender -> receiver" if net[c][7] > 0 else "receiver -> sender") if c in flips else "did not flip", "s6 examples")
rates = [100 * imm[c][7] / pop[c][7] for c in ids if pop.get(c, [0] * 8)[7] >= 500_000]
out("Highest immigrants per 100 residents (population 500k+, 2024)", f"{max(rates):.1f}", "s4 table 'over 70'")
IND = code["India"]
out("India: emigrants minus immigrants (2024)", M(emi[IND][7] - imm[IND][7]), "s6 weakness 9")
out("India: net balance as % of population (2024)", f"{100 * (imm[IND][7] - emi[IND][7]) / pop[IND][7]:.2f}%", "s6 weakness 9, grey class")
lines.append("")

lines.append("SHARE OF WOMEN (report s4-s6, tour 5-6)")
def wpct(k, i=7):
    return pct(female[k][i], total[k][i])
out("World: women among international migrants (2024)", pct(sum(immF[c][7] for c in ids), sum(imm[c][7] for c in ids)), "page profile")
out("Bangladesh -> Saudi Arabia, people (2024)", M(corr[(BGD, SAU)][7]), "fig 1, tour 5")
out("Bangladesh -> Saudi Arabia, women", wpct((BGD, SAU)), "fig 1, tour 5")
out("Women among all immigrants in Saudi Arabia", pct(immF[SAU][7], imm[SAU][7]), "tour 5")
out("Philippines -> Hong Kong, women", wpct((PHL, HKG)), "fig 1, tour 6")
out("Indonesia -> Hong Kong, women", wpct((IDN, HKG)), "fig 1, tour 6")
big = sorted(((100 * female[k][7] / v[7], k) for k, v in corr.items() if v[7] >= 100_000), reverse=True)[:3]
out("Most female corridors of 100k+ people (2024)", ", ".join(f"{name[k[0]]}->{name[k[1]]}" for _, k in big[:2]), "fig 1, tour 6")
f_csa = reg_sum(CSA, NAWA, 7, female)
out("Central & Southern Asia -> N. Africa & W. Asia, women", pct(f_csa, r24), "s6")
f_esea = reg_sum(ESEA, NAM, 7, female)
out("Eastern & SE Asia -> Northern America, women", pct(f_esea, reg_sum(ESEA, NAM, 7)), "s6")
over = sum(1 for k, v in corr.items() if female[k] and any(a > b for a, b in zip(female[k], v)))
out("Corridors with more women than people (data check)", over, "must be 0")

text = "Figures quoted in the report and the guided tour, recomputed from the raw UN workbooks.\n" \
       "Generated by scripts/03_report_numbers.py. [s = report section]\n\n" + "\n".join(lines) + "\n"
open(OUT, "w").write(text)
print(text)
if mismatch or over:
    sys.exit("FAILED: site data does not match the raw workbook")
