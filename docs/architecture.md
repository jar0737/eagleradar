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
| `app.py` | Streamlit user interface | Processed data | Dashboard |
| `scripts/evaluate.py` | Evaluate predictions | Labelled data and predictions | Evaluation metrics |

### `geo/`: Geocoding

1. `scripts/build_gazetteer.py` builds `data/sample/gazetteer.csv` from the downloads listed in `data-and-privacy.md`. This is needed only for updates.
2. `python -m eagleradar.geo.gazetteer` loads the list into the table `places`.
3. `python -m eagleradar.geo.geocoder` geocodes mentions without coordinates.

The function `geocode_mentions(conn)` can be used for geocoding all mentions.

| Result | Meaning |
|---|---|
| `found` | One place fits; coordinates are available |
| `ambiguous` | Several places fit; no coordinates are assigned |
| `unknown` | The place is not in the gazetteer |

Names are normalised before comparison. Ambiguous locations are not assigned coordinates to avoid incorrect map markers.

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

The labelled test set additionally contains:
- `place_mentions`: Expected locations
- `event_type`: Expected event category
- `cluster_id`: Expected cluster identifier

## Design Decisions

| Decision | Alternatives considered | Reason |
|---|---|---|
| Streamlit for the web app | Flask/FastAPI + React | Simple Python-based prototype |
| JSONL for input data | CSV, database import | Suitable for structured post records |
| Synthetic test data | Real social media posts | Protect privacy |
| Modular architecture | Single large application | Easier testing and maintenance |
| Local gazetteer for geocoding | Nominatim only | Supports offline geocoding |

## Known Limitations

- The full processing pipeline is not yet implemented.
- NLP and computer vision components are still in progress.
- Geocoding and clustering require further implementation and testing.
- Evaluation currently requires a separate predictions JSONL file.
- The labelled test set contains only 12 synthetic posts.
- Evaluation results from copied labels are self-test results, not real pipeline performance.