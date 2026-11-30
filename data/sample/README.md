# Sample data

`gazetteer.csv` is the exception in this folder: **real** place data for Berlin (streets, stations,
landmarks, localities, districts), not synthetic. Streets, stations and landmarks: © OpenStreetMap contributors, ODbL 1.0.
Sources and how to rebuild it: `docs/data-and-privacy.md`, section "Geodata".

`posts.jsonl` holds the **synthetic** demo posts (84), loaded with
`uv run python -m eagleradar.ingest.import_posts`. They are the posts of the labelled test set
(`tests/fixtures/labelled_test_set.jsonl`) without the labels, so the pipeline can be evaluated on
what was imported; a test keeps both files in step. Format: see `docs/architecture.md`, "Data Model".

Real social media data goes to `data/raw/`, which is git-ignored.
