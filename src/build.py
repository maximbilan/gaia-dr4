"""Build the derived tables in data/ from the cached queries in data/cache/.

Outputs:
  data/black_holes.csv           126 rows: every system in gaiadr4.bh_two_body_orbit
  data/exoplanet_candidates.csv  9,595 rows: the DR4 exoplanet candidate catalogue, one row per star
  data/summary.json              every number quoted in the post, computed here

Distances are 1/parallax with the parallax bias removed (parallax - tentative_parallax_bias),
as the black-hole paper does. Every source used has parallax/error > 5, where this is fine.
Positions are heliocentric Galactic Cartesian coordinates in parsecs: x towards the Galactic
centre, y in the direction of rotation, z towards the north Galactic pole.

    uv run src/build.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from astropy import units as u
from astropy.coordinates import SkyCoord

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "cache"
OUT = ROOT / "data"
LY_PER_PC = 3.261563777
MJUP_PER_MSUN = 1047.5654
FLAG_TOKENS = {"REJECTED", "SB2", "SB2?", "SPURIOUS", "DIB", "SIB"}  # false-positive types in `comments`


def galactic_xyz(ra, dec, dist_pc):
    c = SkyCoord(ra=np.asarray(ra) * u.deg, dec=np.asarray(dec) * u.deg, distance=np.asarray(dist_pc) * u.pc)
    g = c.galactic
    xyz = g.cartesian
    return g.l.deg, g.b.deg, xyz.x.to_value(u.pc), xyz.y.to_value(u.pc), xyz.z.to_value(u.pc)


def build_black_holes() -> pd.DataFrame:
    bh = pd.read_csv(CACHE / "bh_two_body_orbit.csv")
    bias = bh["tentative_parallax_bias"].fillna(0.0)
    bh["parallax_corrected"] = bh["parallax"] - bias
    bh["dist_pc"] = 1000.0 / bh["parallax_corrected"]
    bh["dist_ly"] = bh["dist_pc"] * LY_PER_PC
    bh["l"], bh["b"], bh["x"], bh["y"], bh["z"] = galactic_xyz(bh["ra"], bh["dec"], bh["dist_pc"])
    bh["status"] = bh["confidence_level"].map({1: "solid", 2: "uncertain", 3: "refuted"})
    cols = ["gaia_black_hole_name", "gaia_black_hole_candidate_id", "source_id", "status", "refute_reason",
            "m1", "m1_lower", "m1_upper", "m2", "m2_lower", "m2_upper", "period", "eccentricity",
            "solution_type", "special_solution_flag", "phot_g_mean_mag", "bp_rp",
            "parallax", "parallax_error", "tentative_parallax_bias", "parallax_corrected",
            "dist_pc", "dist_ly", "ra", "dec", "l", "b", "x", "y", "z", "notes"]
    return bh[cols].rename(columns={"gaia_black_hole_name": "name", "gaia_black_hole_candidate_id": "candidate_id",
                                    "m1": "m_star", "m1_lower": "m_star_lower", "m1_upper": "m_star_upper",
                                    "m2": "m_bh", "m2_lower": "m_bh_lower", "m2_upper": "m_bh_upper",
                                    "period": "period_d"})


def build_planets() -> pd.DataFrame:
    ex = pd.read_csv(CACHE / "gaia_exoplanet_candidates.csv")
    # 14 stars carry two catalogue entries (e.g. an astrometric and an RV candidate), so the
    # per-star joins are de-duplicated; the output keeps one row per catalogue entry.
    pos = pd.read_csv(CACHE / "exo_positions.csv").drop_duplicates("source_id")
    orb = pd.read_csv(CACHE / "exo_orbits.csv")
    mas = pd.read_csv(CACHE / "exo_masses.csv")
    tra = pd.read_csv(CACHE / "transits.csv")

    multi = pd.read_csv(CACHE / "exo_multi_orbits.csv")

    # Each catalogue entry names the NSS solution type(s) it was selected from. Match the
    # entry to an orbit of that type (highest significance), so a planet candidate never
    # inherits the orbit of a stellar companion. "DR3 ..." types refer to DR3 and have no
    # DR4 row; acceleration and jerk solutions have no period.
    ent = ex[["gaia_candidate_id", "source_id", "solution_type"]].copy()
    ent["want"] = ent["solution_type"].fillna("").str.split(";")
    ent = ent.explode("want")
    ent = ent[ent["want"].ne("") & ~ent["want"].str.startswith("DR3")]
    two = (ent.merge(orb, left_on=["source_id", "want"], right_on=["source_id", "solution_type"],
                     suffixes=("", "_orb"))
              .sort_values("significance", ascending=False)
              .drop_duplicates("gaia_candidate_id")
              .rename(columns={"solution_id": "orbit_solution_id", "solution_type_orb": "orbit_solution_type",
                               "period": "orbit_period_d", "parallax": "orbit_parallax",
                               "parallax_error": "orbit_parallax_error", "ra": "orbit_ra", "dec": "orbit_dec"}))
    two = two[["gaia_candidate_id", "orbit_solution_id", "orbit_solution_type", "orbit_period_d", "eccentricity",
               "significance", "orbit_parallax", "orbit_parallax_error", "orbit_ra", "orbit_dec"]]
    mul = (ent.merge(multi, left_on=["source_id", "want"], right_on=["source_id", "solution_type"],
                     suffixes=("", "_m"))
              .sort_values("significance", ascending=False)
              .drop_duplicates("gaia_candidate_id")
              .rename(columns={"period": "multi_period1_d", "period2": "multi_period2_d",
                               "parallax": "multi_parallax", "parallax_error": "multi_parallax_error"}))
    mul = mul[["gaia_candidate_id", "multi_period1_d", "multi_period2_d", "multi_parallax", "multi_parallax_error"]]

    # Masses: nss_masses has one row per star (two for ~100 stars, by combination method);
    # its solution_id is a pipeline-run id, not a link to one orbit. Pick the row whose
    # combination_method matches the entry's solution type. Two-orbit solutions get no single
    # mass, because the row can't say which orbit it describes (Gaia-14's row is its inner binary).
    COMBO = {"Orbital": "ORBITAL", "OrbitalAlternative": "ORBITAL", "OrbitalPoorlyConstrained": "ORBITAL",
             "OrbitalAlternativeAcceleration": "ORBITAL", "OrbitalAlternativeJerk": "ORBITAL",
             "SB1": "SB1", "SB2": "SB2", "AstroSpectroSB1": "ASTROSPECTROSB1", "AstroSpectroSB2": "ASTROSPECTROSB2"}
    mas_by_star = {k: g for k, g in mas.groupby("source_id")}

    df = (ex.merge(pos, on="source_id", how="left")
            .merge(two, on="gaia_candidate_id", how="left")
            .merge(mul, on="gaia_candidate_id", how="left")
            .merge(tra[["source_id", "transit_period", "transit_depth"]].drop_duplicates("source_id"),
                   on="source_id", how="left"))
    mcols = ["m1", "m2", "m2_lower", "m2_upper", "exoplanet_candidate_hrd_proba", "lowmass_candidate_hrd_proba"]
    rows = []
    for r in df.itertuples():
        types = [t for t in str(r.solution_type).split(";") if t and not t.startswith("DR3")]
        g = mas_by_star.get(r.source_id)
        m = None
        if g is not None and "OrbitalAlternativeMultiple" not in types:
            want = {COMBO.get(t) for t in types} - {None}
            hit = g[g["combination_method"].str.split("_").str[0].isin(want)]
            if len(hit):  # no match (e.g. a transit candidate): no mass, rather than a stellar companion's
                m = hit.iloc[0]
        rows.append({c: (m[c] if m is not None else np.nan) for c in mcols})
    df = pd.concat([df.reset_index(drop=True), pd.DataFrame(rows)], axis=1)

    df["method"] = df["gaia_candidate_id"].str.slice(5, 9).map({"ASOI": "astrometry", "TROI": "transit", "RVOI": "radial velocity"})
    tokens = df["comments"].fillna("").str.split(";")
    df["flagged"] = tokens.apply(lambda t: bool(FLAG_TOKENS & set(t)))
    df["status"] = np.where(df["gaia_confirmed_id"].notna(), "confirmed",
                   np.where(df["flagged"], "flagged", "candidate"))
    df["period_d"] = df["transit_period"].where(df["method"] == "transit", df["orbit_period_d"])
    df["period_d"] = df["period_d"].fillna(df["orbit_period_d"]).fillna(df["transit_period"])
    two_orbits = df["solution_type"].fillna("").str.contains("OrbitalAlternativeMultiple")
    df["period_d"] = df["period_d"].fillna(df["multi_period1_d"].where(~two_orbits))
    df["two_orbits"] = two_orbits & df["multi_period2_d"].notna()

    # Companion mass in Jupiter masses: the mass where NSS gives one, else the lower bound
    # (a minimum mass, as for most radial-velocity planets).
    df["mass_mj"] = (df["m2"].fillna(df["m2_lower"])) * MJUP_PER_MSUN
    df["mass_kind"] = np.where(df["m2"].notna(), "mass", np.where(df["m2_lower"].notna(), "minimum", ""))

    plx = df["orbit_parallax"].fillna(df["multi_parallax"]).fillna(df["parallax"])
    plx_err = df["orbit_parallax_error"].fillna(df["multi_parallax_error"]).fillna(df["parallax_error"])
    df["parallax_corrected"] = plx - df["tentative_parallax_bias"].fillna(0.0)
    df["parallax_over_error"] = plx / plx_err
    df["dist_pc"] = np.where(df["parallax_corrected"] > 0, 1000.0 / df["parallax_corrected"], np.nan)
    df["dist_ly"] = df["dist_pc"] * LY_PER_PC
    ra = df["ra"].fillna(df["orbit_ra"])
    dec = df["dec"].fillna(df["orbit_dec"])
    ok = df["dist_pc"].notna() & ra.notna()
    for c in ["l", "b", "x", "y", "z"]:
        df[c] = np.nan
    l, b, x, y, z = galactic_xyz(ra[ok], dec[ok], df.loc[ok, "dist_pc"])
    df.loc[ok, "l"], df.loc[ok, "b"], df.loc[ok, "x"], df.loc[ok, "y"], df.loc[ok, "z"] = l, b, x, y, z
    df["ra"], df["dec"] = ra, dec

    cols = ["source_id", "gaia_candidate_id", "gaia_confirmed_id", "known_system", "status", "method", "origin",
            "solution_type", "comments", "period_d", "two_orbits", "multi_period1_d", "multi_period2_d", "eccentricity", "mass_mj", "mass_kind", "m1",
            "exoplanet_candidate_hrd_proba", "transit_depth", "phot_g_mean_mag", "bp_rp",
            "parallax_corrected", "parallax_over_error", "dist_pc", "dist_ly", "ra", "dec", "l", "b", "x", "y", "z"]
    return df[cols]


def summarize(bh: pd.DataFrame, pl: pd.DataFrame) -> dict:
    solid = bh[bh.status == "solid"].copy()
    nearest = solid.sort_values("dist_pc").iloc[0]
    heaviest = solid.sort_values("m_bh", ascending=False).iloc[0]
    shortest = solid.sort_values("period_d").iloc[0]
    new = solid[~solid["name"].isin(["Gaia-BH1", "Gaia-BH2", "Gaia-BH3"])]
    live = pl[pl.status != "flagged"]
    stars = live.drop_duplicates("source_id")  # distances are per star, not per entry
    d = stars["dist_pc"]
    nearest_pl = stars.sort_values("dist_pc").head(5)
    return {
        "black_holes": {
            "table_rows": int(len(bh)),
            "by_status": {k: int(v) for k, v in bh.status.value_counts().items()},
            "new_in_dr4": int(len(new)),
            "refute_reasons": {k: int(v) for k, v in bh.refute_reason.dropna().value_counts().items()},
            "nearest": {"name": nearest["name"], "dist_pc": round(nearest.dist_pc, 1), "dist_ly": round(nearest.dist_ly),
                        "m_bh": round(nearest.m_bh, 1), "period_d": round(nearest.period_d, 1)},
            "heaviest": {"name": heaviest["name"], "m_bh": round(heaviest.m_bh, 1), "dist_ly": round(heaviest.dist_ly),
                         "period_yr": round(heaviest.period_d / 365.25, 1)},
            "gaia_bh3_mass": round(float(solid.loc[solid.name == "Gaia-BH3", "m_bh"].iloc[0]), 1),
            "shortest_period": {"name": shortest["name"], "period_d": round(shortest.period_d, 2)},
            "solid_dist_ly_range": [round(solid.dist_ly.min()), round(solid.dist_ly.max())],
            "solid_within_1000_pc": int((solid.dist_pc < 1000).sum()),
            "solid_mass_range": [round(solid.m_bh.min(), 1), round(solid.m_bh.max(), 1)],
        },
        "planets": {
            "catalogue_rows": int(len(pl)),
            "unique_stars": int(pl.source_id.nunique()),
            "by_status": {k: int(v) for k, v in pl.status.value_counts().items()},
            "by_method": {k: int(v) for k, v in pl.method.value_counts().items()},
            "known_systems": int(pl.known_system.notna().sum()),
            "confirmed_ids": sorted(pl.gaia_confirmed_id.dropna().unique().tolist(), key=lambda s: int(s.split("-")[1])),
            "stars_with_distance_not_flagged": int(d.notna().sum()),
            "median_dist_pc": round(float(d.median()), 1),
            "median_dist_ly": round(float(d.median() * LY_PER_PC)),
            "within_50_pc": int((d < 50).sum()),
            "within_100_ly": int((d * LY_PER_PC < 100).sum()),
            "within_200_pc": int((d < 200).sum()),
            "with_period": int(live.period_d.notna().sum()),
            "with_mass_estimate": int(live.mass_mj.notna().sum()),
            "nearest_five": [{"id": r.gaia_candidate_id, "known": None if pd.isna(r.known_system) else r.known_system,
                              "dist_ly": round(r.dist_ly, 1), "status": r.status} for r in nearest_pl.itertuples()],
        },
    }


def main() -> None:
    bh = build_black_holes()
    pl = build_planets()
    bh.to_csv(OUT / "black_holes.csv", index=False)
    pl.to_csv(OUT / "exoplanet_candidates.csv", index=False)
    s = summarize(bh, pl)
    (OUT / "summary.json").write_text(json.dumps(s, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(s, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
