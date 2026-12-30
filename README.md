# Any town of the world, found by its name in any alphabet

Small files that a web page can ask for while somebody types the name of a town. No server is needed. How they are made and what is in them: the top of `tools/names.py`. The files are in the branch `site`, always one commit.

Names and points: [GeoNames](https://www.geonames.org/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changed: places that no longer exist were left out, and the names were put in files by their first letters.

`release.json` says which edition of the map of [Overture Maps](https://overturemaps.org/) can be read today (`tools/release.py`, twice a week: each edition is deleted after 60 days).
