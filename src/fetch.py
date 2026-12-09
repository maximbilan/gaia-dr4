"""Fetch every table this project uses into data/cache/ (one CSV per query).

Gaia DR4 tables come from the Gaia ESA Archive TAP service; known exoplanets for context
come from the NASA Exoplanet Archive. Each query runs once and is cached; pass --refresh
to run them again.

    uv run src/fetch.py [--refresh]
"""
import sys
import urllib.parse
import urllib.request
from pathlib import Path

CACHE = Path(__file__).resolve().parent.parent / "data" / "cache"
GAIA_TAP = "https://gea.esac.esa.int/tap-server/tap/sync"
NASA_TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"

GAIA = {
    # All 126 dormant-black-hole systems from "Gaia DR4: Dormant black holes discovered in
    # binaries" (Gaia Collaboration, Mazeh et al. 2026): solid, uncertain and refuted.
    "bh_two_body_orbit": "SELECT * FROM gaiadr4.bh_two_body_orbit",
    # The Gaia DR4 exoplanet candidate catalogue (Gaia Collaboration, Sozzetti et al. 2026).
    "gaia_exoplanet_candidates": "SELECT * FROM gaiadr4.gaia_exoplanet_candidates",
    "exo_positions": """
        SELECT e.source_id, g.ra, g.dec, g.parallax, g.parallax_error,
               g.tentative_parallax_bias, g.phot_g_mean_mag, g.bp_rp
        FROM gaiadr4.gaia_exoplanet_candidates AS e
        LEFT JOIN gaiadr4.gaia_source AS g ON g.source_id = e.source_id""",
    "exo_masses": """
        SELECT m.* FROM gaiadr4.gaia_exoplanet_candidates AS e
        JOIN gaiadr4.nss_masses AS m ON m.source_id = e.source_id""",
    "exo_orbits": """
        SELECT o.source_id, o.solution_id, o.solution_type, o.period, o.period_error,
               o.eccentricity, o.significance, o.ra, o.dec, o.parallax, o.parallax_error,
               o.semi_major_axis
        FROM gaiadr4.gaia_exoplanet_candidates AS e
        JOIN gaiadr4.nss_two_body_orbit AS o ON o.source_id = e.source_id""",
    # Candidates whose solution has two orbits (e.g. a planet around a binary star).
    "exo_multi_orbits": """
        SELECT o.source_id, o.solution_id, o.solution_type, o.period, o.period2, o.eccentricity,
               o.eccentricity2, o.significance, o.parallax, o.parallax_error
        FROM gaiadr4.gaia_exoplanet_candidates AS e
        JOIN gaiadr4.nss_multiple_orbits AS o ON o.source_id = e.source_id""",
    "transits": "SELECT * FROM gaiadr4.vari_planetary_transit",
}

NASA = {
    "nasa_pscomppars": "SELECT pl_name, hostname, pl_bmassj, pl_orbper, sy_dist, "
                       "discoverymethod, disc_year FROM pscomppars",
}


def run(url: str, query: str, extra: dict) -> bytes:
    data = urllib.parse.urlencode({"QUERY": " ".join(query.split()), **extra}).encode()
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "gaia-dr4-explorer"})
    with urllib.request.urlopen(req, timeout=600) as r:
        body = r.read()
    if body.lstrip().startswith(b"<"):  # TAP errors come back as a VOTable
        raise RuntimeError(f"query failed: {body[:600]!r}")
    return body


def main() -> None:
    refresh = "--refresh" in sys.argv
    CACHE.mkdir(parents=True, exist_ok=True)
    jobs = [(GAIA_TAP, q, n, {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv"}) for n, q in GAIA.items()]
    jobs += [(NASA_TAP, q, n, {"format": "csv"}) for n, q in NASA.items()]
    for url, query, name, extra in jobs:
        out = CACHE / f"{name}.csv"
        if out.exists() and not refresh:
            print(f"cached  {name}")
            continue
        body = run(url, query, extra)
        out.write_bytes(body)
        print(f"fetched {name}: {body.count(b'\n') - 1} rows")


if __name__ == "__main__":
    main()
