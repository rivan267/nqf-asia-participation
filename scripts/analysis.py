"""Main analysis for the article.

  1. change within systems, yearly change and treatment coefficient for the four outcomes;
  2. what the six systems with post-adoption vocational data represent;
  3. youth labour market conditions alongside youth inactivity;
  4. a system-by-system count of slope changes at adoption for every outcome.

Run from the repository root: python3 -I scripts/analysis.py
"""
import collections
import csv
import glob
import json
import os
import statistics as st

import numpy as np

COLUMNS = {
    "SE.SEC.ENRL.VO.ZS": "voc", "SE.TER.ENRR": "tert", "SL.UEM.NEET.ZS": "neet",
    "SE.SEC.ENRL.VO.FE.ZS": "fem", "SL.UEM.1524.ZS": "unemp",
    "SL.EMP.1524.SP.ZS": "emp", "NY.GDP.MKTP.KD.ZG": "growth",
    "SP.POP.TOTL": "pop", "SE.SEC.ENRL": "sec", "SL.TLF.ACTI.1524.ZS": "lfp",
}
BINS = [(-99, -6), (-5, -3), (-2, -1), (0, 2), (3, 5), (6, 99)]


def load_cells():
    cells = collections.defaultdict(dict)
    paths = glob.glob("data/raw/worldbank_2026-11/*.json") + glob.glob("data/raw/worldbank_2026-12/*.json")
    for path in sorted(paths):
        column = COLUMNS.get(os.path.basename(path)[:-5])
        if column is None:
            continue
        payload = json.load(open(path, encoding="utf-8"))
        for row in payload[1] or []:
            if row["value"] is not None:
                cells[(row["countryiso3code"], int(row["date"]))][column] = row["value"]
    return cells


def load_adoption():
    adoption = {}
    for row in csv.DictReader(open("data/adoption/nqf_adoption.csv", encoding="utf-8")):
        if row["status"] == "unknown_year":
            continue
        year = row["adoption_year"].strip()
        adoption[row["iso3"]] = (row["country"], int(year) if year.isdigit() else None)
    return adoption


def slope(points):
    if len(points) < 4:
        return None
    x, y = np.array(points, dtype=float).T
    return float(np.polyfit(x, y, 1)[0])


def rows_for(cells, adoption, column, need=()):
    rows = []
    for (iso, year), values in sorted(cells.items()):
        if iso not in adoption or column not in values:
            continue
        if any(n not in values for n in need):
            continue
        adopted = adoption[iso][1]
        rows.append(dict(iso=iso, year=year, y=values[column], adopted=adopted,
                         event=None if adopted is None else year - adopted,
                         **{n: values[n] for n in need}))
    return rows


def twfe(rows, controls=()):
    isos = sorted({r["iso"] for r in rows})
    years = sorted({r["year"] for r in rows})
    design = []
    for r in rows:
        post = 1.0 if r["event"] is not None and r["event"] >= 0 else 0.0
        design.append([1.0, post] + [r[c] for c in controls]
                      + [float(r["iso"] == i) for i in isos[1:]]
                      + [float(r["year"] == y) for y in years[1:]])
    beta, *_ = np.linalg.lstsq(np.array(design), np.array([r["y"] for r in rows]), rcond=None)
    return beta[1:2 + len(controls)]


def profile(rows, key="y"):
    treated = [r for r in rows if r["event"] is not None]
    means = {i: st.mean(r[key] for r in treated if r["iso"] == i) for i in {r["iso"] for r in treated}}
    out = []
    for low, high in BINS:
        values = [r[key] - means[r["iso"]] for r in treated if low <= r["event"] <= high]
        out.append((st.mean(values) if values else float("nan"), len(values)))
    return out


def side_slopes(rows, key="y"):
    result = {}
    for iso in sorted({r["iso"] for r in rows if r["event"] is not None}):
        own = [r for r in rows if r["iso"] == iso]
        result[iso] = (slope([(r["year"], r[key]) for r in own if r["event"] < 0]),
                       slope([(r["year"], r[key]) for r in own if r["event"] >= 0]))
    return result


def show_profile(name, rows, key="y"):
    cells = " ".join("%+.1f(%d)" % c for c in profile(rows, key))
    slopes = side_slopes(rows, key)
    before = [b for b, _ in slopes.values() if b is not None]
    after = [a for _, a in slopes.values() if a is not None]
    print("  %-22s %s | median slope before %+.2f (%d up of %d), after %+.2f (%d up of %d)" % (
        name, cells, st.median(before), sum(b > 0 for b in before), len(before),
        st.median(after), sum(a > 0 for a in after), len(after)))


def rounded(mapping):
    return {i: tuple(None if v is None else round(v, 2) for v in s) for i, s in mapping.items()}


def main():
    cells, adoption = load_cells(), load_adoption()
    adopters = {i for i, (_, y) in adoption.items() if y}

    print("== 1. The four outcomes ==")
    for column in ("voc", "tert", "neet", "fem"):
        rows = rows_for(cells, adoption, column)
        print("  %-5s n=%d TWFE %+.2f" % (column, len(rows), twfe(rows)[0]))
        show_profile(column, rows)

    print("\n== 2. The six systems with post-adoption vocational data ==")
    voc = rows_for(cells, adoption, "voc")
    six = sorted({r["iso"] for r in voc if r["event"] is not None and r["event"] >= 0})
    print("  six:", six)
    for year in (2015, 2019):
        population = {i: cells[(i, year)]["pop"] for i in adopters}
        print("  %d share of adopters' population: %.1f%% (total %.0f m)" % (
            year, 100 * sum(population[i] for i in six) / sum(population.values()),
            sum(population.values()) / 1e6))
    secondary = {}
    for i in adopters:
        years = [y for (iso, y), v in cells.items() if iso == i and "sec" in v and 2010 <= y <= 2019]
        if years:
            secondary[i] = cells[(i, max(years))]["sec"]
    print("  share of adopters' secondary enrolment (latest 2010-2019): %.1f%% of %d systems; missing %s" % (
        100 * sum(secondary[i] for i in six if i in secondary) / sum(secondary.values()),
        len(secondary), sorted(adopters - set(secondary))))
    slopes = side_slopes(voc)
    print("  slopes, six:", {i: s for i, s in rounded(slopes).items() if i in six})
    print("  slopes, other:", {i: s for i, s in rounded(slopes).items() if i not in six})
    for i in six:
        own = [r for r in voc if r["iso"] == i]
        before = [r["y"] for r in own if r["event"] < 0]
        after = [r["y"] for r in own if r["event"] >= 0]
        near = [r["y"] for r in own if -3 <= r["event"] < 0]
        soon = [r["y"] for r in own if 0 <= r["event"] <= 2]
        print("   %s before n=%d %s after n=%d %.1f | 3 yrs before %s, first 3 yrs %s" % (
            i, len(before), "%.1f" % st.mean(before) if before else "-", len(after), st.mean(after),
            "%.1f" % st.mean(near) if near else "-", "%.1f" % st.mean(soon) if soon else "-"))
    for drop in six:
        print("   without %s TWFE %+.2f" % (drop, twfe([r for r in voc if r["iso"] != drop])[0]))

    print("\n== 3. Youth inactivity and the youth labour market ==")
    need = ("unemp", "emp", "growth", "lfp")
    neet = rows_for(cells, adoption, "neet", need)
    for key in ("y",) + need:
        show_profile(key, neet, key)
    print("  all country-years:")
    for column in need:
        show_profile(column, rows_for(cells, adoption, column))
    print("  TWFE none            %+.2f" % twfe(neet)[0])
    print("  TWFE unemp           ", np.round(twfe(neet, ("unemp",)), 2))
    print("  TWFE unemp+growth    ", np.round(twfe(neet, ("unemp", "growth")), 2))
    print("  TWFE emp+growth      ", np.round(twfe(neet, ("emp", "growth")), 2))
    calm = [r for r in neet if r["year"] not in (2020, 2021)]
    print("  TWFE without 2020-21  %+.2f (n=%d); with controls" % (twfe(calm)[0], len(calm)),
          np.round(twfe(calm, ("unemp", "growth")), 2))
    residuals = [dict(r) for r in neet]
    isos = sorted({r["iso"] for r in residuals})
    design = np.array([[r["unemp"], r["growth"]] + [float(r["iso"] == i) for i in isos] for r in residuals])
    outcome = np.array([r["y"] for r in residuals])
    beta, *_ = np.linalg.lstsq(design, outcome, rcond=None)
    for r, value in zip(residuals, outcome - design @ beta):
        r["adj"] = float(value)
    print("  within-system coefficients on unemployment, growth:", np.round(beta[:2], 2))
    show_profile("neet adjusted", residuals, "adj")
    print("  NEET slopes by system:", rounded(side_slopes(neet)))
    print("  unemployment slopes, same years:", rounded(side_slopes(neet, "unemp")))

    print("\n== 4. Slope change at adoption, system by system ==")
    for column in ("voc", "tert", "neet", "fem"):
        pairs = {i: s for i, s in side_slopes(rows_for(cells, adoption, column)).items() if None not in s}
        up = [i for i, (b, a) in pairs.items() if a > b]
        print("  %-5s systems with both sides %d: slope higher after %d %s; lower %d; median change %+.2f" % (
            column, len(pairs), len(up), up, len(pairs) - len(up),
            st.median(a - b for b, a in pairs.values()) if pairs else float("nan")))
        print("        ", rounded(pairs))


if __name__ == "__main__":
    main()
