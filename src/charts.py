"""Charts for the Gaia DR4 post, from data/black_holes.csv and data/exoplanet_candidates.csv.

    uv run src/charts.py

Writes figures/<name>-{light,dark}.png at 2160x2700 (4:5):
  bh_distance      the 26 solid black holes, nearest first (light-years)
  bh_mass_period   black hole mass vs orbital period of the companion star
  planets          companion mass vs orbital period: Gaia DR4 candidates vs known exoplanets
Colors follow the dataviz reference palette: one series hue, gray for context, text inks for text.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import PathPatch  # noqa: E402
from matplotlib.path import Path as MPath  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "figures"
THEMES = {
    "light": dict(surface="#ffffff", ink="#191919", ink2="#666666", grid="#e7e7e7",
                  base="#c2c2c2", series="#257de0", context="#c9c9c9"),
    "dark": dict(surface="#191919", ink="#efefef", ink2="#9c9c9c", grid="#303030",
                 base="#474747", series="#338ced", context="#555555"),
}
W, H, DPI = 5.4, 6.75, 400
PX = DPI / 200
FOOT = "Data: ESA/Gaia/DPAC, Gaia DR4 (released 2 Dec 2026) · @maximbilan"
KNOWN_BEFORE_DR4 = {"Gaia-BH1", "Gaia-BH2", "Gaia-BH3"}
YEAR = 365.25


def fonts():
    for f in ["SF-Pro-Text-Regular.otf", "SF-Pro-Text-Medium.otf", "SF-Pro-Text-Semibold.otf",
              "SF-Pro-Display-Bold.otf", "SF-Pro-Display-Semibold.otf"]:
        p = Path("/Library/Fonts") / f
        if p.exists():
            font_manager.fontManager.addfont(str(p))
    fams = {f.name for f in font_manager.fontManager.ttflist}
    fam = "SF Pro Text" if "SF Pro Text" in fams else "DejaVu Sans"
    plt.rcParams.update({"font.family": fam, "font.size": 8.5})
    return "SF Pro Display" if "SF Pro Display" in fams else fam


def figure(t, display, title, subtitle, foot=FOOT):
    fig = plt.figure(figsize=(W, H), dpi=DPI, facecolor=t["surface"])
    fig.text(0.06, 0.955, title, fontsize=15, fontweight="bold", color=t["ink"], family=display, va="top")
    sub_y = 0.905 if "\n" not in title else 0.858
    fig.text(0.06, sub_y, subtitle, fontsize=8.5, color=t["ink2"], va="top", linespacing=1.45)
    fig.text(0.06, 0.03, foot, fontsize=6.2, color=t["ink2"], va="bottom", linespacing=1.6)
    return fig


def hbar(ax, y, value, height, color, r_px=4):
    inv = ax.transData.inverted()
    x0, y0 = inv.transform((0, 0))
    x1, y1 = inv.transform((r_px * PX, r_px * PX))
    rx, ry = min(abs(x1 - x0), value / 2), min(abs(y1 - y0), height / 2)
    k = 0.5523
    top, bot, end = y + height / 2, y - height / 2, value
    verts = [(0, bot), (end - rx, bot), (end - rx + k * rx, bot), (end, bot + ry - k * ry), (end, bot + ry),
             (end, top - ry), (end, top - ry + k * ry), (end - rx + k * rx, top), (end - rx, top), (0, top), (0, bot)]
    codes = [MPath.MOVETO, MPath.LINETO, MPath.CURVE4, MPath.CURVE4, MPath.CURVE4, MPath.LINETO,
             MPath.CURVE4, MPath.CURVE4, MPath.CURVE4, MPath.LINETO, MPath.CLOSEPOLY]
    ax.add_patch(PathPatch(MPath(verts, codes), facecolor=color, edgecolor="none", zorder=3))


def style_axes(ax, t):
    ax.set_facecolor(t["surface"])
    for side, s in ax.spines.items():
        s.set_visible(side in ("left", "bottom"))
        s.set_color(t["base"])
    ax.tick_params(colors=t["ink2"], labelsize=7.5, length=0)
    ax.grid(True, color=t["grid"], lw=0.6, zorder=0)
    ax.set_axisbelow(True)


def short(name):
    return name.replace("Gaia-", "Gaia ")


def chart_bh_distance(t, display, bh):
    solid = bh[bh.status == "solid"].sort_values("dist_ly")
    fig = figure(t, display, "Gaia's 26 black holes,\nnearest first",
                 "Distance from Earth in light-years. 23 are new in Gaia DR4;\n"
                 "the three marked * were found in earlier Gaia data.")
    ax = fig.add_axes((0.22, 0.09, 0.66, 0.68), facecolor=t["surface"])
    n = len(solid)
    xmax = solid.dist_ly.max() * 1.16
    ax.set_xlim(0, xmax)
    ax.set_ylim(n - 0.5, -0.5)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks(range(n))
    ax.set_yticklabels([short(nm) + (" *" if nm in KNOWN_BEFORE_DR4 else "") for nm in solid.name],
                       color=t["ink"], fontsize=7)
    ax.tick_params(axis="y", length=0, pad=6)
    ax.axvline(0, color=t["base"], lw=1, zorder=4)
    fig.canvas.draw()
    for i, v in enumerate(solid.dist_ly):
        hbar(ax, i, v, 0.66, t["series"], r_px=3)
        ax.text(v + xmax * 0.012, i, f"{v:,.0f}", va="center", ha="left", color=t["ink"], fontsize=6.6)
    return fig


def chart_bh_mass_period(t, display, bh):
    solid = bh[bh.status == "solid"]
    fig = figure(t, display, "Two heavyweights\nand a 2-day orbit",
                 "Mass of each of Gaia's 26 dormant black holes against the\n"
                 "orbital period of its companion star. Bars: 16th–84th percentile.")
    ax = fig.add_axes((0.13, 0.13, 0.80, 0.62))
    style_axes(ax, t)
    ax.set_xscale("log")
    ax.set_xlim(1, 8000)
    ax.set_ylim(0, 42)
    yerr = np.vstack([solid.m_bh - solid.m_bh_lower, solid.m_bh_upper - solid.m_bh])
    ax.errorbar(solid.period_d, solid.m_bh, yerr=yerr, fmt="none", ecolor=t["series"], elinewidth=0.9,
                alpha=0.55, zorder=3)
    ax.scatter(solid.period_d, solid.m_bh, s=26, color=t["series"], edgecolor=t["surface"], linewidth=0.8, zorder=4)
    ax.set_xlabel("Orbital period (days, log scale)", color=t["ink2"], fontsize=7.5)
    ax.set_ylabel("Black hole mass (Suns)", color=t["ink2"], fontsize=7.5)
    ax.set_xticks([1, 10, 100, 1000])
    ax.set_xticklabels(["1", "10", "100", "1,000"])
    notes = {"Gaia-BH15": ("Gaia BH15: 37 Suns, heaviest", (0, 10), "center"),
             "Gaia-BH3": ("Gaia BH3: revised to 31", (-9, -2), "right"),
             "Gaia-BH4": ("Gaia BH4: 1.88-day orbit", (8, 6), "left"),
             "Gaia-BH21": ("Gaia BH21: nearest, 650 ly", (-34, -30), "right")}
    for nm, (txt, off, ha) in notes.items():
        r = solid[solid.name == nm].iloc[0]
        far = abs(off[0]) > 20 or abs(off[1]) > 20
        ax.annotate(txt, (r.period_d, r.m_bh), xytext=off, textcoords="offset points", ha=ha,
                    va="bottom" if off[1] >= 0 else "top", fontsize=7, color=t["ink"],
                    arrowprops=dict(arrowstyle="-", color=t["ink2"], lw=0.6, shrinkA=2, shrinkB=4) if far else None)
    return fig


def chart_planets(t, display, pl, nasa):
    g = pl[(pl.status != "flagged") & pl.period_d.notna() & pl.mass_mj.notna() & ~pl.two_orbits.astype(bool)]
    g = g.drop_duplicates("source_id")
    k = nasa.dropna(subset=["pl_bmassj", "pl_orbper"])
    fig = figure(t, display, "Gaia's candidates: giants\non long orbits",
                 f"Companion mass against orbital period: {len(g):,} Gaia DR4 candidates\n"
                 f"(companions under ~30 Jupiters) over {len(k):,} known exoplanets.\n"
                 "Some masses are minimum masses.")
    ax = fig.add_axes((0.14, 0.14, 0.79, 0.61))
    style_axes(ax, t)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(0.2, 2e4)
    ax.set_ylim(3e-3, 200)
    ax.scatter(k.pl_orbper, k.pl_bmassj, s=1.6, color=t["context"], linewidth=0, alpha=0.9, zorder=2,
               label="Known exoplanets (NASA Exoplanet Archive)")
    ax.scatter(g.period_d, g.mass_mj, s=1.6, color=t["series"], linewidth=0, alpha=0.75, zorder=3,
               label="Gaia DR4 candidates")
    ax.set_xticks([1, 10, 100, 1000, 10000])
    ax.set_xticklabels(["1", "10", "100", "1,000", "10,000"])
    ax.set_yticks([0.01, 0.1, 1, 10, 100])
    ax.set_yticklabels(["0.01", "0.1", "1", "10", "100"])
    ax.set_xlabel("Orbital period (days, log scale)", color=t["ink2"], fontsize=7.5)
    ax.set_ylabel("Mass (Jupiters, log scale)", color=t["ink2"], fontsize=7.5)
    ax.axhline(13, color=t["base"], lw=0.8, ls=(0, (3, 3)), zorder=1)
    ax.text(0.25, 14.5, "13 Jupiters: brown dwarfs above", fontsize=6.5, color=t["ink2"], va="bottom")
    ax.axvline(YEAR, color=t["base"], lw=0.8, ls=(0, (3, 3)), zorder=1)
    ax.text(YEAR * 1.12, 150, "1 year", fontsize=6.5, color=t["ink2"], va="top")
    leg = ax.legend(loc="lower right", frameon=False, fontsize=7, markerscale=5, handletextpad=0.4,
                    labelcolor=t["ink"])
    for h in leg.legend_handles:
        h.set_alpha(1)
    return fig, len(g), len(k)


def main():
    display = fonts()
    bh = pd.read_csv(ROOT / "data" / "black_holes.csv")
    pl = pd.read_csv(ROOT / "data" / "exoplanet_candidates.csv")
    nasa = pd.read_csv(ROOT / "data" / "cache" / "nasa_pscomppars.csv")
    OUT.mkdir(parents=True, exist_ok=True)
    for theme, t in THEMES.items():
        for name, fn in [("bh_distance", chart_bh_distance), ("bh_mass_period", chart_bh_mass_period)]:
            fig = fn(t, display, bh)
            fig.savefig(OUT / f"{name}-{theme}.png", dpi=DPI, facecolor=t["surface"])
            plt.close(fig)
        fig, ng, nk = chart_planets(t, display, pl, nasa)
        fig.savefig(OUT / f"planets-{theme}.png", dpi=DPI, facecolor=t["surface"])
        plt.close(fig)
    print("planets chart:", ng, "Gaia candidates,", nk, "known planets")
    print("wrote", sorted(p.name for p in OUT.glob("*.png")))


if __name__ == "__main__":
    main()
