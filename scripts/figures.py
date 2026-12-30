"""Greyscale figures for the article.

Figure 1  adoption timeline
Figure 2  change in each outcome since the earliest period, pooled and within systems
Figure 3  vocational share by system, one panel per system

Run from the repository root: python3 -I scripts/figures.py
"""
import importlib.util
import io
import os
import statistics as st

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

spec = importlib.util.spec_from_file_location("rev", "scripts/analysis.py")
rev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rev)

plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans"],
                     "font.size": 8, "axes.linewidth": 0.6, "axes.edgecolor": "#000000"})
OUT = "output/figures"
INK, MID, PALE = "#000000", "#666666", "#bbbbbb"
PERIODS = ["6 or more\nbefore", "5 to 3\nbefore", "2 to 1\nbefore", "0 to 2\nafter", "3 to 5\nafter", "6 or more\nafter"]


def save(fig, name, number):
    """A 600 dpi PNG and a 1200 dpi greyscale TIFF."""
    fig.savefig(os.path.join(OUT, name), dpi=600, facecolor="white")
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=1200, facecolor="white")
    buffer.seek(0)
    image = Image.open(buffer).convert("L")
    image.save(os.path.join(OUT, "Figure%d.tif" % number), dpi=(1200, 1200), compression="tiff_lzw")


def clean(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=2.5, width=0.6, labelsize=7)


def figure1(adoption):
    adopted = sorted([(n, y) for n, y in adoption.values() if y], key=lambda x: (x[1], x[0]))
    fig, ax = plt.subplots(figsize=(5.6, 3.6))
    rows = list(range(len(adopted)))[::-1]
    for row, (_, year) in zip(rows, adopted):
        ax.plot([2005, year], [row, row], color=PALE, lw=0.7, zorder=1)
        ax.plot([year], [row], "o", color=INK, ms=4.2, zorder=3)
        ax.text(year + 0.35, row, str(year), va="center", fontsize=7)
    ax.set_yticks(rows)
    ax.set_yticklabels([n for n, _ in adopted])
    ax.set_xlim(2005, 2024)
    ax.set_xticks([2005, 2010, 2015, 2020])
    ax.set_xlabel("Year the framework was adopted")
    ax.grid(axis="x", color="#e6e6e6", lw=0.4, zorder=0)
    clean(ax)
    ax.tick_params(axis="y", labelsize=7.5)
    fig.tight_layout()
    save(fig, "figure1_adoption_timeline.png", 1)
    plt.close(fig)


def pooled(rows):
    values = []
    for low, high in rev.BINS:
        values.append(st.mean(r["y"] for r in rows if r["event"] is not None and low <= r["event"] <= high))
    return values


def figure2(cells, adoption):
    panels = [("tert", "Tertiary enrolment ratio"), ("voc", "Vocational share of secondary enrolment"),
              ("neet", "Youth inactivity"), ("fem", "Share of women in vocational enrolment")]
    fig, axes = plt.subplots(2, 2, figsize=(6.4, 5.0))
    for ax, (column, title) in zip(axes.flat, panels):
        rows = rev.rows_for(cells, adoption, column)
        raw = pooled(rows)
        within = [m for m, _ in rev.profile(rows)]
        ax.axhline(0, color=PALE, lw=0.6, zorder=0)
        ax.axvline(2.5, color=MID, lw=0.7, ls=(0, (3, 2)))
        ax.plot(range(6), [v - raw[0] for v in raw], "--s", color="#8a8a8a", lw=1.0, ms=3.2,
                mfc="white", label="Pooled average")
        ax.plot(range(6), [v - within[0] for v in within], "-o", color=INK, lw=1.2, ms=3.6,
                label="Change within systems")
        ax.set_xticks(range(6))
        ax.set_xticklabels(PERIODS)
        ax.set_title(title, fontsize=8, loc="left", pad=5)
        clean(ax)
        ax.tick_params(axis="x", labelsize=5.8)
        ax.margins(y=0.12)
    for ax in axes[:, 0]:
        ax.set_ylabel("Change since earliest period\n(percentage points)", fontsize=7)
    for ax in axes[1]:
        ax.set_xlabel("Years relative to adoption", fontsize=7)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles[::-1], labels[::-1], loc="upper center", ncol=2, frameon=False, fontsize=7.5)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    save(fig, "figure2_change_by_period.png", 2)
    plt.close(fig)


def figure3(cells, adoption):
    order = ["IDN", "IND", "MYS", "PAK", "THA", "CHN", "JPN", "KOR"]
    rows = rev.rows_for(cells, adoption, "voc")
    fig, axes = plt.subplots(2, 4, figsize=(6.6, 3.7), sharex=True, sharey=True)
    for ax, iso in zip(axes.flat, order):
        name, year = adoption[iso]
        own = sorted((r["year"], r["y"]) for r in rows if r["iso"] == iso)
        ax.plot([x for x, _ in own], [y for _, y in own], "-o", color=INK, lw=1.0, ms=1.8)
        if year and year <= 2018:
            ax.axvline(year, color=MID, lw=0.8, ls=(0, (3, 2)))
            note = "adopted %d" % year
        elif year:
            note = "adopted %d,\nafter the series ends" % year
        else:
            note = "no national framework\nin the period"
        ax.set_title(name, fontsize=8, loc="left", pad=4)
        ax.text(0.52 if iso == "MYS" else 0.03, 0.97, note, transform=ax.transAxes, fontsize=6, color="#444444", va="top")
        ax.set_xlim(1997, 2020)
        ax.set_ylim(0, 29)
        ax.set_xticks([2000, 2010, 2020])
        ax.grid(axis="y", color="#ececec", lw=0.4)
        clean(ax)
    for ax in axes[:, 0]:
        ax.set_ylabel("Vocational share (%)", fontsize=7)
    fig.tight_layout()
    save(fig, "figure3_vocational_by_system.png", 3)
    plt.close(fig)


def main():
    os.makedirs(OUT, exist_ok=True)
    cells, adoption = rev.load_cells(), rev.load_adoption()
    figure1(adoption)
    figure2(cells, adoption)
    figure3(cells, adoption)
    for name in sorted(os.listdir(OUT)):
        print(name, os.path.getsize(os.path.join(OUT, name)))


if __name__ == "__main__":
    main()
