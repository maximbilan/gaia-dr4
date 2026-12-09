"""Build web/index.html: the 3D map as one self-contained file (data embedded, no libraries).

    uv run src/make_map.py
"""
import json
import math
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "web" / "index.html"
HOW = {"astrometry": "found by astrometry", "transit": "found by transit", "radial velocity": "found by radial velocity"}


def num(v, nd=3):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    return round(float(v), nd)


def main():
    bh = pd.read_csv(ROOT / "data" / "black_holes.csv")
    pl = pd.read_csv(ROOT / "data" / "exoplanet_candidates.csv")
    objs = []
    for r in bh.itertuples():
        note = r.notes if isinstance(r.notes, str) and r.notes.startswith("Visible star is") else None
        if note:
            note = {"Visible star is a White Dwarf.": "white dwarf", "Visible star is a sdB.": "hot subdwarf"}.get(note, None)
        objs.append({"t": "bh", "s": r.status, "id": r.candidate_id,
                     "label": r.name.replace("Gaia-", "Gaia ") if isinstance(r.name, str) else None,
                     "x": num(r.x, 1), "y": num(r.y, 1), "z": num(r.z, 1), "ly": num(r.dist_ly, 0),
                     "m": num(r.m_bh, 2), "ms": num(r.m_star, 2), "p": num(r.period_d, 2), "note": note,
                     "why": r.refute_reason if isinstance(r.refute_reason, str) else None})
    # One point per star; stars with two catalogue entries list both ids.
    pl = pl[pl.x.notna()]
    for sid, g in pl.groupby("source_id", sort=False):
        r = g.sort_values("status").iloc[0]  # "candidate" < "confirmed" < "flagged" alphabetically: prefer confirmed below
        if (g.status == "confirmed").any():
            r = g[g.status == "confirmed"].iloc[0]
        ids = " / ".join(g.gaia_candidate_id)
        objs.append({"t": "pl", "s": r.status, "id": ids,
                     "label": r.gaia_confirmed_id if isinstance(r.gaia_confirmed_id, str) else None,
                     "known": r.known_system if isinstance(r.known_system, str) else None,
                     "how": HOW.get(r.method, ""), "x": num(r.x, 2), "y": num(r.y, 2), "z": num(r.z, 2),
                     "ly": num(r.dist_ly, 1), "p": num(r.period_d, 2), "mj": num(r.mass_mj, 3),
                     "mk": r.mass_kind if isinstance(r.mass_kind, str) else None,
                     "p1": num(r.multi_period1_d, 1) if bool(r.two_orbits) else None,
                     "p2": num(r.multi_period2_d, 0) if bool(r.two_orbits) else None})
    objs = [{k: v for k, v in o.items() if v is not None} for o in objs]
    named = {o.get("label"): o["id"] for o in objs if o.get("label")}
    pick = lambda names: [named[n] for n in names if n in named]
    labels = {"galaxy": pick(["Gaia BH15"]),
              "bh": pick(["Gaia BH21", "Gaia BH15", "Gaia BH3", "Gaia BH1", "Gaia BH4"]),
              "planets": pick(["Gaia-14", "Gaia-4", "Gaia-7"]),
              "near": pick(["Gaia-9"])}
    data = {"objects": objs, "labels": labels}
    html = (ROOT / "src" / "map_template.html").read_text().replace("__DATA__", json.dumps(data, separators=(",", ":")))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html)
    print(f"wrote {OUT.relative_to(ROOT)}: {OUT.stat().st_size / 1e6:.2f} MB, {len(objs)} objects")


if __name__ == "__main__":
    main()
