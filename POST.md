# I put every black hole and planet candidate from Gaia's new data release on one map

*Draft, 2026-12-08. Every number below is recomputed in `notebooks/numbers.ipynb` from the tables in `data/`.*

On 2 December 2026 the European Space Agency released Gaia Data Release 4, the biggest dump of star measurements ever published. The headlines were about black holes and planets: 23 new black holes, one of them the closest to Earth that we know of, and thousands of planet candidates.

I'm a software engineer, not an astronomer. But the whole release is public and anyone can query it. So I pulled the two tables behind those headlines, put every object on an interactive 3D map, and checked what the rows actually say. This post covers what I found, where my analysis stops, and how to reproduce it in about ten minutes on a laptop.

**The map:** [https://main.d3t1ryi5xrgylw.amplifyapp.com](https://main.d3t1ryi5xrgylw.amplifyapp.com). Drag to turn it, scroll to zoom, hover any point for its details.

## What Gaia is

Gaia is an ESA space telescope. It launched in December 2013 and spent ten and a half years scanning the sky from a point 1.5 million kilometres from Earth. Its job was simple to describe and very hard to do: measure the position, brightness and colour of about two billion stars, many times each, more precisely than anyone had before.

Gaia stopped observing on 15 January 2025, and ESA switched it off on 27 March 2025. The data keeps coming, because processing it takes years. DR4 covers the first 66 months of observations, about five and a half years.

What's new in DR4 is the time series. Earlier releases mostly gave one averaged position and motion per star. DR4 also publishes the individual measurements, and ESA's teams used them to fit orbits. That is how you find things Gaia can't see.

## How to find something invisible

Gaia never sees these black holes or planets directly. It sees the star they orbit, and it sees that star wobble.

When two objects orbit each other, both circle their shared centre of mass. If one is a star and the other is dark (a black hole, a faint planet), the star traces a tiny ellipse on the sky. Gaia measures that ellipse. Its size and period give the orbit, and the orbit plus the star's mass gives the mass of the hidden companion.

The wobbles are absurdly small. Jupiter makes our own Sun wobble too. Seen from about 33 light-years away (10 parsecs), that wobble is half a milliarcsecond across, roughly the width of a human hair seen from 29 kilometres. A heavier companion on a wider orbit makes a bigger wobble, and a closer star makes it look bigger. Remember that, because it explains most of what follows.

## The black holes

Most black holes we know about in our galaxy were found because they are feeding. Gas pulled off a companion star heats up and glows in X-rays. A *dormant* black hole isn't feeding. It sits quietly in orbit with a normal star, and the only sign of it is the star's wobble.

Before DR4, Gaia had found three of these: Gaia BH1, BH2 and BH3. The DR4 black hole table (`gaiadr4.bh_two_body_orbit`) has 126 systems:

- **26 black holes**: the 3 known ones plus 23 new.
- **29 candidates** that look promising but aren't settled.
- **71 marked as refuted or unreliable**, each with a stated reason.

![Gaia's 26 black holes, nearest first](figures/bh_distance-light.png)

A few stand out:

- **Gaia BH21 is the nearest black hole known**, about 650 light-years away. It has about 10 times the Sun's mass, and its visible companion isn't a normal star but a white dwarf, the burnt-out core of one. ESA says it's the first black hole–white dwarf pair ever unambiguously confirmed.
- **Gaia BH15 is the heaviest**: about 37 times the Sun's mass, around 8,800 light-years away, with its companion taking 7.2 years per orbit. ESA calls it the heaviest stellar black hole known in the Milky Way.
- **Gaia BH3 lost weight.** It was announced in 2024 at 33 solar masses. With the full data its mass is 31.
- **Gaia BH4 is fast.** Its companion goes around in 1.88 days, about 45 hours. Most of the others take months to years. Gaia caught it with its spectrometer rather than from the wobble.

![Two heavyweights and a 2-day orbit](figures/bh_mass_period-light.png)

On the map you can see how local all of this is. The Sun is about 26,000 light-years from the centre of the Milky Way. Gaia's black holes are all within about 9,000 light-years of us, and 10 of the 26 lie within 3,260 light-years (1,000 parsecs). That's not because black holes cluster around the Sun. A wobble shrinks with distance, so nearby ones are the ones Gaia can measure.

### The part the press release didn't mention

ESA's own summary says DR4 has "111 black hole candidates". It took me a while to match that to the data. ESA's numbers table explains it: 100 candidates from binary stars, which are the 29 + 71 rows in this table, plus 11 from microlensing, a different method with its own paper and table.

So 71 of ESA's 100 binary candidates carry a reason, in the table, why they probably aren't black holes:

| Reason in `refute_reason` | Systems |
|---|---|
| bad bootstrap | 41 |
| inconsistent with RV | 16 |
| eclipsing | 5 |
| too large scan angle signal | 3 |
| no astrometric signal | 3 |
| luminous companion | 1 |
| implausibly large eccentricity | 1 |
| refuted in literature | 1 |

The two biggest reasons, roughly: refitting the orbit on resampled data didn't give a stable answer ("bad bootstrap"), and the star's measured line-of-sight speed (radial velocity, RV) disagrees with the orbit. "Eclipsing" is a giveaway in its own way: if the companion blocks the star's light, it's something with a surface, not a black hole.

I like this. The catalogue shows its work. And it's a good reminder to read the columns, not just the headline count. On the map these 71 are off by default; one checkbox shows them.

## The planets

The exoplanet table (`gaiadr4.gaia_exoplanet_candidates`) has 9,595 entries for 9,581 stars; 14 stars have two. For comparison, ESA says DR3 published 297 candidates.

- **8,225 entries (86%) come from astrometry**, the wobble method. The rest come from transits (a planet dimming its star as it passes in front) and a few dozen from radial velocities.
- **14 are confirmed by Gaia** and have names in the table: Gaia-1 to Gaia-14.
- **118 entries are flagged as false positives** in the table's comments: 87 rejected transit candidates, 26 double-lined spectroscopic binaries (the "companion" is a second star whose light shows up in the spectrum), and a handful of others.
- **914 entries are around stars already known to host planets.**

They are close. The median candidate is about 695 light-years away, and 124 are within 100 light-years.

My favourite is **Gaia-14**, about 290 light-years away. Its host, HD 224810, is itself a tight binary: two stars that orbit each other every 34.5 days. Around both of them, something circles every 1,353 days, about 3.7 years. ESA calls it "Gaia's very own Tatooine", after the planet with two suns in Star Wars.

The nearest of the 14 named ones is **Gaia-9**, about 74 light-years away: a companion of about 1.3 Jupiter masses on a 932-day orbit.

## What I found: Gaia fills an empty corner

This is the chart I wanted to make from the start: companion mass against orbital period, Gaia's candidates in blue over every known exoplanet from NASA's Exoplanet Archive in gray.

![Gaia's candidates: giants on long orbits](figures/planets-light.png)

The gray cloud is the planets we already know: 6,090 with both a mass and a period. Their median orbit is 10.7 days. Most were found by transits and radial velocities, which work best for planets close to their stars. Only 448 of them sit in the corner where Jupiter lives: between 1 and 13 Jupiter masses, with orbits longer than a year.

The blue cloud is the 7,308 Gaia candidates I could place on the chart: not flagged, with both a period and a mass, one per star. Their median orbit is 1,438 days, almost four years. **2,971 of them fall in that same corner**, about 6.6 times as many as the known planets there.

That's exactly what the wobble predicts. A heavier companion on a wider orbit pulls its star around more, so Gaia is most sensitive to big planets far out. And five and a half years of data is enough to cover orbits of a few years. Transits and radial velocities are best at the opposite corner. The two sets barely overlap: they complement each other.

Two caveats before anyone gets excited:

1. **Many of these aren't planets.** 4,154 of the 7,308 have masses of 13 Jupiters or more, where brown dwarfs start: objects too heavy to be planets and too light to burn hydrogen like stars. The sharp ceiling near 30 Jupiters isn't nature either. It's the catalogue's own selection cut.
2. **Most masses are minimums.** For 5,809 of the 7,308, the table gives a lower limit on the companion's mass, not a measurement. The real mass can only be higher, which pushes those points up, not down.

So the honest version is: Gaia DR4 lists thousands of *candidate* giant planets and brown dwarfs on orbits of years. That's a region where we knew of only a few hundred planets. If even a fraction hold up under follow-up, it will change how well we know how common Jupiter-like planets are.

## Limitations

- **Candidates are candidates.** I didn't find anything new and don't claim to. Everything here is ESA's catalogue, re-plotted. Only the 26 black holes and the 14 named planets are confirmed by Gaia's teams; the rest are candidates.
- **My matching choices.** A star can have several orbit solutions in DR4. I matched each catalogue entry to the solution of the type it names, taking the most significant when there's more than one. Transit candidates have no mass in these tables, so they're on the map but not on the chart. Candidates whose solution has two orbits, like Gaia-14, are also off the chart.
- **Distances** are 1/parallax, after subtracting the release's tentative parallax-bias correction. That's fine for these stars, which all have precise parallaxes (every black hole's is at least 8 times its error), but it's the simplest possible estimate.
- **The Milky Way on the map is an illustration**, a generated spiral for scale. Only the dots for black holes and planet candidates are data.
- **The comparison set moves.** The NASA archive is updated constantly. I queried it on 8 December 2026.
- **I'm not an astronomer.** I checked the numbers against ESA's own pages and the DR4 papers. If something is wrong, it's my mistake, and I'd like to know.

## How to reproduce it

Everything runs on a laptop. The queries pull about 6 MB from the Gaia archive and the NASA Exoplanet Archive, and the whole pipeline takes a few minutes. No cloud.

```sh
git clone https://github.com/maximbilan/gaia-dr4 && cd gaia-dr4
uv sync
uv run src/fetch.py      # query the Gaia and NASA archives (cached in data/cache/)
uv run src/build.py      # derived tables: data/black_holes.csv, data/exoplanet_candidates.csv, data/summary.json
uv run src/charts.py     # figures/*.png
uv run src/make_map.py   # web/index.html, one self-contained file
```

`notebooks/numbers.ipynb` recomputes every number in this post from the derived tables.

## Credits

Data: ESA/Gaia/DPAC.

This work has made use of data from the European Space Agency (ESA) mission Gaia (https://www.cosmos.esa.int/gaia), processed by the Gaia Data Processing and Analysis Consortium (DPAC, https://www.cosmos.esa.int/web/gaia/dpac/consortium). Funding for the DPAC has been provided by national institutions, in particular the institutions participating in the Gaia Multilateral Agreement.

This research has made use of the NASA Exoplanet Archive, which is operated by the California Institute of Technology, under contract with the National Aeronautics and Space Administration under the Exoplanet Exploration Program.

Papers: Gaia Collaboration, Prusti et al. 2016 (the mission); Gaia Collaboration 2026, *Gaia Data Release 4: Content and properties* (arXiv:2612.06191); Gaia Collaboration, Mazeh et al. 2026, *Dormant black holes discovered in binaries* (arXiv:2612.04279); Gaia Collaboration, Sozzetti et al. 2026, *The Exoplanet Candidate Catalogue*; Gaia Collaboration, Panuzzo et al. 2024, *Discovery of a dormant 33 solar-mass black hole in pre-release Gaia astrometry* (A&A 686, L2).
