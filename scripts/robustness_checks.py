"""Robustness checks quoted in Section 5.6 of the article.

Run from the repository root: python3 -I scripts/robustness_checks.py
"""
import collections
import csv
import importlib.util
import statistics as st

spec = importlib.util.spec_from_file_location("rev", "scripts/analysis.py")
rev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rev)

OUTCOMES = ("voc", "tert", "neet", "fem")


def line(label, rows):
    slopes = rev.side_slopes(rows)
    before = [b for b, _ in slopes.values() if b is not None]
    after = [a for _, a in slopes.values() if a is not None]
    prof = " ".join("%+.1f(%d)" % c for c in rev.profile(rows))
    print("   %-34s n=%d coef %+.2f | %s | slopes %+.2f / %+.2f" % (
        label, len(rows), rev.twfe(rows)[0], prof, st.median(before), st.median(after)))


def main():
    cells, adoption = rev.load_cells(), rev.load_adoption()
    print("panel rows:", sum(1 for _ in csv.DictReader(open("data/derived/country_year.csv"))),
          "systems:", len({r["iso3"] for r in csv.DictReader(open("data/derived/country_year.csv"))}))
    force = dict(adoption)
    for iso, year in {"MYS": 2011, "THA": 2014, "PHL": 2017}.items():
        force[iso] = (adoption[iso][0], year)
    for column in OUTCOMES:
        print("==", column)
        rows = rev.rows_for(cells, adoption, column)
        line("main", rows)
        line("entry into force", rev.rows_for(cells, force, column))
        counts = collections.Counter(r["iso"] for r in rows)
        sparse = sorted(i for i, n in counts.items() if n < 10)
        line("drop <10 obs %s" % sparse, [r for r in rows if r["iso"] not in sparse])
        line("drop Mongolia", [r for r in rows if r["iso"] != "MNG"])
        line("drop never-treated", [r for r in rows if r["event"] is not None])
        line("drop China", [r for r in rows if r["iso"] != "CHN"])
        for iso in ("IDN", "THA"):
            line("drop %s" % iso, [r for r in rows if r["iso"] != iso])
        post = collections.Counter(r["iso"] for r in rows if r["event"] is not None and r["event"] >= 0)
        print("   post obs:", dict(post), "total", sum(post.values()))
        keep = [r for r in rows if r["event"] is None or post[r["iso"]] >= 5]
        line(">=5 post obs", keep)
    print("== range of the treatment coefficient over every check")
    for column in OUTCOMES:
        rows = rev.rows_for(cells, adoption, column)
        counts = collections.Counter(r["iso"] for r in rows)
        post = collections.Counter(r["iso"] for r in rows if r["event"] is not None and r["event"] >= 0)
        tests = {"main": rows, "entry into force": rev.rows_for(cells, force, column),
                 "no sparse systems": [r for r in rows if counts[r["iso"]] >= 10],
                 "adopters only": [r for r in rows if r["event"] is not None],
                 "five or more years after": [r for r in rows if r["event"] is None or post[r["iso"]] >= 5]}
        tests.update({"without " + i: [r for r in rows if r["iso"] != i] for i in counts})
        values = sorted((rev.twfe(v)[0], k) for k, v in tests.items())
        print("   %-5s low %+.2f (%s)  high %+.2f (%s)  main %+.2f  tests %d" % (
            column, *values[0], *values[-1], rev.twfe(rows)[0], len(tests)))
    # A separate UNESCO-UNEVOC list (see data/adoption/provenance.tsv) dates two frameworks differently.
    print("== dates in the UNESCO-UNEVOC list: Sri Lanka 2012, Pakistan 2016")
    listed = dict(adoption)
    listed["LKA"] = ("Sri Lanka", 2012)
    listed["PAK"] = (adoption["PAK"][0], 2016)
    for column in OUTCOMES:
        base = rev.twfe(rev.rows_for(cells, adoption, column))[0]
        new = rev.twfe(rev.rows_for(cells, listed, column))[0]
        print("   %-5s main %+.2f  list dates %+.2f  change %+.2f" % (column, base, new, new - base))
    voc = {(r["iso"], r["year"]): r["y"] for r in rev.rows_for(cells, adoption, "voc")}
    for iso in ("IDN", "THA", "MYS", "IND", "PAK", "KOR", "CHN", "JPN"):
        print(iso, " ".join("%d:%.1f" % (y, v) for (i, y), v in sorted(voc.items()) if i == iso))


if __name__ == "__main__":
    main()
