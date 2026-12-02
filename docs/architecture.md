# Architecture

## Overview

EagleRadar is a prototype for analysing public social media posts about local events and disruptions in Berlin.

The planned pipeline is:

Import posts → NLP / Computer Vision → Geocoding → Clustering → Map

The current implementation is still in progress. Not all pipeline components are implemented yet.

## Modules

| Module | Responsibility | Input | Output |
|---|---|---|---|
| `ingest/` | Import social media posts | JSONL data | Post records |
| `nlp/` | Detect locations and event types in text | Post text | Place mentions and event types |
| `vision/` | Analyse images for relevant information | Image files | Detected information |
| `geo/` | Convert place names into coordinates | Place names | Coordinates |
| `clustering/` | Group similar posts and detect duplicates | Post records | Cluster IDs |
| `db.py` | Database access | Post records | Stored records |
| `pipeline.py` | Find places in all posts, save them, geocode: `python -m eagleradar.pipeline` | `posts` | `place_mentions` with coordinates |
| `ui/` | Map, popup, filters, list of posts without a place | Posts with coordinates | Streamlit components |
| `app.py` | Streamlit user interface | Processed data | Dashboard |
| `scripts/evaluate.py` | Evaluate predictions | Labelled data and predictions | Evaluation metrics |

### `geo/`: Geocoding

1. `scripts/build_gazetteer.py` builds `data/sample/gazetteer.csv` (about 15,000 places) from the
   downloads listed in [data-and-privacy.md](data-and-privacy.md#geodata). Needed only for updates.
2. `python -m eagleradar.geo.gazetteer` loads the list into the table `places`.
3. `python -m eagleradar.geo.geocoder` geocodes all mentions that have no coordinates yet.
   In code: `geocode_mentions(conn)`, or `Geocoder(places).geocode(name, hints)` for one name.

| Result (`geocode_status`) | Meaning | Coordinates |
|---|---|---|
| `found` | one place fits | yes, `geocoded_by = 'gazetteer'` |
| `ambiguous` | several places fit ("Hauptstraße"), `Result.candidates` lists them | no |
| `unknown` | not in the list | no |

- Names are compared with `normalize()` ("Tiergartenstr." = "Tiergartenstraße"). Inflected forms
  ("Argentinischen Allee") and house numbers are handled. **`nlp/` should use the same function.**
- A street that runs through several localities is one place (`places.part`);
  its coordinates are in the longest section.
- A locality or district mentioned in the same post decides between several places.
- The view `posts_without_place` lists all posts that cannot be shown on the map, with the reason.

### `ui/filters.py`: filters (FA-07)

The map page loads all posts once (`ui/data.py`, cached 60 s) and filters them in memory, so a
change shows at once (NFA-02: under 1 s, tested with 20,000 posts).

```python
filter_bar(posts)  # type chips, source popover, reset
shown = apply_filters(posts, current_filters(posts))
placed, unplaced = split_by_place(shown)
show_map(placed, dark=is_dark())  # FA-02
time_range(posts)  # time slider under the map, 15-minute steps
unplaced_list(unplaced)  # FA-12
```

- All filters combine (AND). A type or source that is switched off hides its posts; switched
  off completely, nothing is shown and `no_match()` offers the reset.
- Posts without an event type have their own chip, "Ohne Typ". The pipeline stores
  "sonstiges" from FA-05 as NULL, so those posts land there too.
- The number on each chip counts the posts it would show under the other filters.
- FA-12: posts without a point (`posts_without_place`, with the reason) are listed below the
  map (`ui/unplaced.py`). Map and list come from the same filtered posts, so together they
  always show every post.

### `ui/map.py`: map (FA-02)

- One marker per post with a point, from `load_posts()`: the best `place_mentions` row per post,
  a crossing first (same rule as the view `post_locations`, #34).
- Start view: Steglitz-Zehlendorf (`HOME`, as in mockup v9). Markers as in the mockup: circle in
  the colour of the event type, white ring, SVG icon; grey for posts without a known type.
- Markers close together form a cluster with the number of posts; clicking it or zooming in
  splits it up, posts at the same point fan out at maximum zoom.
- Popup content from `ui/popup.py` (FA-03). Panning and zooming do not rerun the page.
- Tiles from OpenStreetMap, muted so the markers stand out; dark mode inverts only the tiles.
  The map needs internet for the tiles; markers and lists work without.

## Data Model

Input posts use JSONL format with one JSON object per line.

Fields:
- `id`: Unique post identifier
- `text`: Post content
- `timestamp`: ISO 8601 timestamp with timezone
- `source`: Platform or data source
- `author`: Optional pseudonymised author
- `url`: Optional original post URL
- `image_paths`: Optional list of image file paths
- `media_type`: Optional, `text` or `bild` (marker shape, FA-08); `bild` when there are images

Import: `uv run python -m eagleradar.ingest.import_posts [file]` (default `data/sample/posts.jsonl`).
A broken line is skipped and reported with its line number; a post already in the database
(same `source` and `id`) is not imported twice. `author` is stored only as a pseudonym
(HMAC-SHA256 with `PSEUDONYM_SALT` from `.env`).

The labelled test set (`tests/fixtures/labelled_test_set.jsonl`) additionally has `media_type`
and the correct answers under `expected`; see [evaluation.md](evaluation.md#test-data).

## Design Decisions

| Decision | Alternatives considered | Reason |
|---|---|---|
| Streamlit for the web app | Flask/FastAPI + React | Simple Python-based prototype |
| JSONL for input data | CSV, database import | Suitable for structured post records |
| Synthetic test data | Real social media posts | Protect privacy |
| Modular architecture | Single large application | Easier testing and maintenance |
| Local gazetteer for geocoding | Nominatim only | works offline (FA-06), no request limit |
| Ambiguous names get no coordinates | prefer Steglitz-Zehlendorf | a wrong marker could send help to the wrong place |

## Known Limitations

- The event classifier (FA-05) gets 17.9 % right on the test set (target 80 %), so most
  posts show as "Ohne Typ"; see [evaluation.md](evaluation.md#results). The pipeline already
  stores its result, the keyword lists in `nlp/event_classifier.py` need fixing.
- `tests/test_map.py::test_fast_enough_for_the_sample` fails on slower machines (Windows
  laptop: about 2 s to render 500 markers, limit 1 s), CI passes. Nearly all of the time is
  folium rendering the HTML, not `build_map()`. Next sprint: speed up the rendering or
  measure against the NFA-02 limit of 3 s.
- Computer vision (FA-09) and clustering (FA-10, FA-11) are not implemented yet.
- Predictions for `scripts/evaluate.py` come from `python -m eagleradar.pipeline --predictions`.
- The labelled test set is synthetic (84 posts); results on real posts may be lower.
