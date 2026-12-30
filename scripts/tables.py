"""Tables 2 to 5 of the article, written as CSV files.

Table 1 sets out the four claims in words and has no calculation behind it.
Run from the repository root: python3 -I scripts/tables.py
"""
import collections
import csv
import importlib.util
import os
import statistics as st

spec = importlib.util.spec_from_file_location("analysis", "scripts/analysis.py")
an = importlib.util.module_from_spec(spec)
spec.loader.exec_module(an)

OUT = "output/tables"
PERIODS = ["6 or more before", "5 to 3 before", "2 to 1 before", "0 to 2 after", "3 to 5 after", "6 or more after"]
OUTCOMES = [("voc", "Vocational share of secondary enrolment"), ("tert", "Tertiary enrolment ratio"),
            ("neet", "Youth inactivity"), ("fem", "Share of women in vocational enrolment")]
LABOUR = [("unemp", "Youth unemployment"), ("emp", "Share of young people in work"), ("growth", "GDP growth")]
ENTRY_INTO_FORCE = {"MYS": 2011, "THA": 2014, "PHL": 2017}


def write(name, header, rows):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)
    print("%s: %d rows" % (name, len(rows)))


def table2():
    source = list(csv.DictReader(open("data/adoption/nqf_adoption.csv", encoding="utf-8")))
    source.sort(key=lambda r: (r["adoption_year"] or "9999", r["country"]))
    write("table2_adoption.csv", ["system", "framework", "adopted", "instrument_or_body", "later_change"],
          [[r["country"], r["framework"], r["adoption_year"], r["legal_instrument"], r["later_revision"]] for r in source])


def table3(cells, adoption):
    rows = []
    for column, label in OUTCOMES:
        data = [r for r in an.rows_for(cells, adoption, column) if r["event"] is not None]
        rows.append(["Pooled average (per cent)", label] + [
            "%.1f" % st.mean(r["y"] for r in data if low <= r["event"] <= high) for low, high in an.BINS])
    for column, label in OUTCOMES:
        data = an.rows_for(cells, adoption, column)
        rows.append(["Change within systems (points)", label] + ["%+.1f" % m for m, _ in an.profile(data)])
    youth = an.rows_for(cells, adoption, "neet", ("unemp", "emp", "growth", "lfp"))
    for column, label in LABOUR:
        rows.append(["Labour market, within systems", label] + ["%+.1f" % m for m, _ in an.profile(youth, column)])
    write("table3_periods.csv", ["block", "series"] + PERIODS, rows)


def table4(cells, adoption):
    data = an.rows_for(cells, adoption, "voc")
    rows = []
    for iso in sorted({r["iso"] for r in data}):
        own = [r for r in data if r["iso"] == iso]
        before = [r["y"] for r in own if r["event"] is None or r["event"] < 0]
        after = [r["y"] for r in own if r["event"] is not None and r["event"] >= 0]
        rows.append([adoption[iso][0], adoption[iso][1] or "", len(own),
                     "%.1f" % st.mean(before) if before else "", "%.1f" % st.mean(after) if after else ""])
    write("table4_vocational_share.csv", ["system", "adopted", "observations", "average_before", "average_after"], rows)


def coefficient_range(cells, adoption, column):
    """Lowest and highest coefficient over the checks described in Section 5.6."""
    force = dict(adoption)
    force.update({iso: (adoption[iso][0], year) for iso, year in ENTRY_INTO_FORCE.items()})
    data = an.rows_for(cells, adoption, column)
    counts = collections.Counter(r["iso"] for r in data)
    post = collections.Counter(r["iso"] for r in data if r["event"] is not None and r["event"] >= 0)
    samples = [data, an.rows_for(cells, force, column),
               [r for r in data if counts[r["iso"]] >= 10],
               [r for r in data if r["event"] is not None],
               [r for r in data if r["event"] is None or post[r["iso"]] >= 5]]
    samples += [[r for r in data if r["iso"] != iso] for iso in counts]
    values = [an.twfe(sample)[0] for sample in samples]
    return min(values), max(values)


def table5(cells, adoption):
    rows = []
    for column, label in OUTCOMES:
        data = an.rows_for(cells, adoption, column)
        slopes = an.side_slopes(data)
        both = [(b, a) for b, a in slopes.values() if None not in (b, a)]
        low, high = coefficient_range(cells, adoption, column)
        rows.append([label, len(data),
                     len({r["iso"] for r in data if r["event"] is not None and r["event"] >= 0}),
                     "%+.2f" % st.median(b for b, _ in slopes.values() if b is not None),
                     "%+.2f" % st.median(a for _, a in slopes.values() if a is not None),
                     sum(a > b for b, a in both), sum(a <= b for b, a in both),
                     "%+.2f" % an.twfe(data)[0], "%+.1f" % low, "%+.1f" % high])
    write("table5_before_after.csv",
          ["outcome", "country_years", "adopters_seen_after", "yearly_change_before", "yearly_change_after",
           "systems_higher_after", "systems_lower_after", "treatment_coefficient", "range_low", "range_high"], rows)


def main():
    os.makedirs(OUT, exist_ok=True)
    cells, adoption = an.load_cells(), an.load_adoption()
    table2()
    table3(cells, adoption)
    table4(cells, adoption)
    table5(cells, adoption)


if __name__ == "__main__":
    main()
