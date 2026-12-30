"""Build the country-year panel from the saved World Bank API responses.

Input : data/raw/worldbank_2026-11/*.json  (as downloaded, unmodified)
Output: data/derived/country_year.csv
Run from the repository root: python3 -I scripts/build_panel.py
"""
import csv, glob, json, os, collections

RAW = os.path.join("data", "raw", "worldbank_2026-11")
OUT = os.path.join("data", "derived")

INDICATORS = {
    "SE.SEC.ENRL.VO.ZS": "voc_share_sec",
    "SE.SEC.ENRL.VO": "voc_pupils",
    "SE.SEC.ENRL.VO.FE.ZS": "voc_female_share",
    "SE.TER.ENRR": "tertiary_gross",
    "SL.UEM.NEET.ZS": "youth_neet",
}


def main():
    cells = collections.defaultdict(dict)
    names = {}
    meta = {}
    for path in sorted(glob.glob(os.path.join(RAW, "*.json"))):
        code = os.path.basename(path)[:-5]
        column = INDICATORS.get(code)
        if column is None:
            continue
        payload = json.load(open(path, encoding="utf-8"))
        rows = payload[1] if len(payload) > 1 and payload[1] else []
        for row in rows:
            if row.get("value") is None:
                continue
            iso = row["countryiso3code"] or row["country"]["id"]
            year = int(row["date"])
            cells[(iso, year)][column] = row["value"]
            names[iso] = row["country"]["value"]
            meta[column] = row["indicator"]["value"]

    os.makedirs(OUT, exist_ok=True)
    fields = ["iso3", "country", "year"] + list(INDICATORS.values())
    target = os.path.join(OUT, "country_year.csv")
    with open(target, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for (iso, year) in sorted(cells):
            record = {"iso3": iso, "country": names.get(iso, iso), "year": year}
            record.update(cells[(iso, year)])
            writer.writerow(record)

    years = sorted({y for _, y in cells})
    print("country-year rows : %d" % len(cells))
    print("countries         : %d" % len(names))
    print("years             : %d-%d" % (years[0], years[-1]))
    print("written           : %s" % target)
    print()
    print("coverage per indicator:")
    for column, label in [(v, meta.get(v, v)) for v in INDICATORS.values()]:
        n = sum(1 for c in cells.values() if column in c)
        cs = len({iso for (iso, _), c in cells.items() if column in c})
        print("  %-18s n=%4d  countries=%2d  %s" % (column, n, cs, label[:46]))


if __name__ == "__main__":
    main()
