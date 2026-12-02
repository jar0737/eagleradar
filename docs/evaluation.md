# Evaluation

How well does the pipeline find places, event types, reposts and groups? Measured against a
labelled test set, with the targets from the GitHub issues.

## Test data

`tests/fixtures/labelled_test_set.jsonl`: **84 synthetic posts**, no real social media data.

| Posts | Origin |
|---|---|
| `test01`–`test12` | written for the evaluation |
| `mock01`–`mock72` | the posts of the clickable mockup (`mockup/EagleRadar_v9.html`, same numbers) |

All are about the power outage in south-west Berlin on 3 January 2026. They were labelled by hand.
The set contains the hard cases the issues name: abbreviations ("Bhf Südkreuz", "S Sundgauer Str."),
inflected names ("Argentinischen Allee"), streets that exist several times in Berlin
("Hauptstraße", "Drakestraße"), posts without a place, reposts and a place only on a photo.

One JSON object per line:

```json
{"id": "mock04", "text": "Ampeln am Teltower Damm aus, Kreuzung Berliner Straße total chaotisch.",
 "timestamp": "2026-01-03T07:52:00+01:00", "source": "bluesky", "author": "Nutzer_caed",
 "media_type": "text",
 "expected": {"place_mentions": ["Teltower Damm", "Berliner Straße"],
              "location": {"mention": "Teltower Damm", "place": "Teltower Damm",
                           "locality": "Zehlendorf", "found_in": "text"},
              "event_type": "verkehr", "cluster_id": "mock-g1", "duplicate_of": null}}
```

| Field in `expected` | Meaning |
|---|---|
| `place_mentions` | every place name in the text, as written |
| `location` | where the marker belongs: the mention, the place as named in `data/sample/gazetteer.csv`, its Ortsteil, and whether it is in the `text` or only on the `image`. `null` = no place |
| `image_text` | text on the photo (FA-09); the images themselves are still missing |
| `event_type` | one of `EVENT_TYPES` in `src/eagleradar/ui/style.py` |
| `cluster_id` | posts about the same incident share it (FA-11) |
| `duplicate_of` | id of the original, for reposts (FA-10) |
| `note` | why the post is a hard case (optional) |

`tests/test_labelled_test_set.py` checks the labels: every mention is written in the text, every
place exists in the gazetteer, every event type is in the list, a repost has the same `cluster_id`
as its original.

Do not tune rules on this set: then the numbers are too optimistic. Add new posts as a separate
block and label them **before** looking at the pipeline output.

## Running it

```bash
uv run python scripts/evaluate.py --predictions predictions.jsonl
uv run python scripts/evaluate.py --predictions predictions.jsonl --check   # exit 1 below target
```

`predictions.jsonl`: one line per post, in any order; a missing post or key counts as "nothing found".

```json
{"id": "mock04", "place_mentions": ["Teltower Damm"], "event_type": "verkehr", "cluster_id": "c1", "duplicate_of": null}
```

A place name counts as found when it matches a mention or the gazetteer name of the location;
both are compared with `normalize()` from `geo/gazetteer.py` ("Str." = "Straße").

## Metrics

| Metric | Issue | Target | Meaning |
|---|---|---|---|
| Place recognition | FA-04 | 80 % | of the posts with a place in the text, how many have that place among the found names |
| Posts without place left empty | FA-04 | | of the posts without a place name, how many get none |
| Mention precision / recall | FA-04 | | over all place names |
| Event type accuracy | FA-05 | 80 % | predicted type equals the label |
| Exactly one known type | FA-05 | | every post gets one type from `EVENT_TYPES` |
| Repost precision / recall | FA-10 | | `duplicate_of` points to the right original |
| Group precision / recall | FA-11 | | over pairs of posts: same group in labels and prediction |

## Results

| Date | Configuration | Place recognition | Without place left empty | Mention P / R | Event accuracy |
|---|---|---|---|---|---|
| 2026-11-30 | `nlp/` regex detector + its gazetteer, without GLiNER | 54.8 % | 90.9 % | 83.6 % / 53.5 % | – |
| 2026-12-02 | `pipeline.py` without GLiNER, `nlp/event_classifier.py` | 87.7 % | 100 % | 90.5 % / 88.4 % | 17.9 % |

## Error analysis

<!-- Which posts fail, and why? -->

FA-05 (2026-12-02): 69 of 84 posts are wrong, 68 of them come out as "sonstiges". The
keyword lists miss common wording, for example "Feuerwehr", "brennen", "qualmt",
"Ampel ... ausgefallen", "Aufzug steckt fest", "warme Getränke".
