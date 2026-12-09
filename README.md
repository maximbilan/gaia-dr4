# Gaia DR4 explorer

**Live map: [https://main.d3t1ryi5xrgylw.amplifyapp.com](https://main.d3t1ryi5xrgylw.amplifyapp.com)** (drag to turn, scroll to zoom, hover any point)

ESA's Gaia Data Release 4 (2 December 2026) has a table of dormant black holes and a catalogue of
exoplanet candidates. This repo pulls both, places every object in 3D around the Sun, and draws
the charts and counts behind a short write-up ([POST.md](POST.md)).

- **3D map:** `web/index.html`, one self-contained file, no libraries and no network.
  Four views (Milky Way, black holes, planets, within 100 light-years), drag to turn, scroll to
  zoom, hover for period, mass and distance, and toggles for each class of object.
- **Charts:** `figures/`, light and dark, 2160×2700:
  - `bh_distance`: the 26 black holes, nearest first;
  - `bh_mass_period`: black hole mass against orbital period;
  - `planets`: companion mass against period, Gaia candidates over known exoplanets.
- **Numbers:** `notebooks/numbers.ipynb` recomputes every number in POST.md and checks that each
  appears there as printed.

Everything here is a re-plot of ESA's catalogues. Only the 26 black holes and the 14 planets named
Gaia-1 to Gaia-14 are confirmed; everything else is a *candidate*.

## Reproduce

Needs [uv](https://docs.astral.sh/uv/). It takes a few minutes on a laptop; no cloud.

```sh
uv sync                  # Python 3.13 + pinned packages from uv.lock
uv run src/fetch.py      # archive queries → data/cache/*.csv (about 6 MB; cached, --refresh to re-run)
uv run src/build.py      # → data/black_holes.csv, data/exoplanet_candidates.csv, data/summary.json
uv run src/charts.py     # → figures/*.png
uv run src/make_map.py   # → web/index.html
uv run --group notebook jupyter nbconvert --to notebook --execute --inplace notebooks/numbers.ipynb
```

## Data

All queries are in `src/fetch.py`. They go to two public TAP services, synchronously:

| Source | Table | Rows | Used for |
|---|---|---|---|
| Gaia ESA Archive | `gaiadr4.bh_two_body_orbit` | 126 | black holes: solid (26), candidate (29), refuted or unreliable (71) |
| Gaia ESA Archive | `gaiadr4.gaia_exoplanet_candidates` | 9,595 | the candidate list, confirmed names, false-positive flags |
| Gaia ESA Archive | `gaiadr4.gaia_source` | joined | positions, parallaxes, parallax bias |
| Gaia ESA Archive | `gaiadr4.nss_two_body_orbit`, `nss_multiple_orbits` | joined | periods, including two-orbit solutions |
| Gaia ESA Archive | `gaiadr4.nss_masses` | joined | companion masses (a measurement or a lower limit) |
| Gaia ESA Archive | `gaiadr4.vari_planetary_transit` | 1,007 | transit periods |
| NASA Exoplanet Archive | `pscomppars` | 6,476 | known planets, for context on the chart |

`data/` holds only the small derived tables. The raw query results in `data/cache/` aren't
committed; `src/fetch.py` recreates them.

### Choices that affect the numbers

- **Distance** = 1 / (parallax − `tentative_parallax_bias`). Every black hole's parallax is at
  least 8 times its error, so the simple inverse is fine here.
- **Status.** Black holes: `confidence_level` 1 → solid, 2 → candidate, 3 → refuted or
  unreliable (each has a `refute_reason`). Planets: `gaia_confirmed_id` set → confirmed;
  `comments` of REJECTED, SB2, SB2?, SPURIOUS, DIB or SIB → flagged as a false positive;
  everything else → candidate.
- **Method** comes from the candidate id: Gaia-ASOI (astrometry), Gaia-TROI (transit),
  Gaia-RVOI (radial velocity).
- **Orbit.** Each entry is matched to the orbit solution of the type it names in
  `solution_type`, taking the most significant if there are several. For transit candidates the
  period is the transit period.
- **Mass.** One `nss_masses` row per star, picked by `combination_method` to match the solution
  type. `m2` when given, otherwise `m2_lower` (a minimum mass). Transit candidates and two-orbit
  solutions get no mass.
- **Positions** are Galactic Cartesian coordinates (astropy), in parsecs, with the Sun at the
  origin. The Galactic centre is at 8,122 pc. The spiral drawn in the Milky Way view is an
  illustration for scale, not data.

## Layout

```
src/fetch.py           archive queries (stdlib only), cached to data/cache/
src/build.py           derived tables + data/summary.json
src/charts.py          figures (matplotlib)
src/make_map.py        embeds the data into src/map_template.html → web/index.html
notebooks/numbers.ipynb  every number in POST.md, checked
web/index.html         the built map (what the live link serves)
```

## Credits and licence

Data: ESA/Gaia/DPAC.

This work has made use of data from the European Space Agency (ESA) mission Gaia
(https://www.cosmos.esa.int/gaia), processed by the Gaia Data Processing and Analysis Consortium
(DPAC, https://www.cosmos.esa.int/web/gaia/dpac/consortium). Funding for the DPAC has been provided
by national institutions, in particular the institutions participating in the Gaia Multilateral
Agreement.

This research has made use of the NASA Exoplanet Archive, which is operated by the California
Institute of Technology, under contract with the National Aeronautics and Space Administration
under the Exoplanet Exploration Program.

Please cite the Gaia mission and DR4 papers if you use this:

- Gaia Collaboration, Prusti, T., et al. 2016, *The Gaia mission*, A&A 595, A1
- Gaia Collaboration 2026, *Gaia Data Release 4: Content and properties*, arXiv:2612.06191
- Gaia Collaboration, Mazeh, T., et al. 2026, *Gaia Data Release 4: Dormant black holes discovered in binaries*, arXiv:2612.04279
- Gaia Collaboration, Sozzetti, A., et al. 2026, *Gaia Data Release 4: The Exoplanet Candidate Catalogue*
- Gaia Collaboration, Panuzzo, P., et al. 2024, *Discovery of a dormant 33 solar-mass black hole in pre-release Gaia astrometry*, A&A 686, L2

Code: MIT, see [LICENSE](LICENSE). The data belongs to its sources above.

## Deploy

The live map is `web/index.html` on AWS Amplify Hosting (app `gaia-dr4`, us-east-1), deployed by hand with
`aws amplify create-deployment` + upload + `start-deployment`. Rebuild with `uv run src/make_map.py`, then redeploy.
