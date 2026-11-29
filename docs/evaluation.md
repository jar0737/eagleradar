
# Evaluation Report

## 1. Test Data

- Dataset: Synthetic labelled test set
- Number of posts: 12
- Format: JSONL
- Labels: place_mentions, event_type, cluster_id
- Data source: Artificially created examples
- Real social media data: Not included

The test set covers the following tasks:
- Part 3: Location detection
- Part 4: Event type classification
- Part 7: Clustering and duplicate detection

## 2. Evaluation Method

The evaluation script is located at `scripts/evaluate.py`.

It calculates:
- Location precision
- Location recall
- Event type accuracy

Predictions are provided as a separate JSONL file.

## 3. Test Results

A self-test was performed by using the expected labels as predictions.

| Metric | Self-test result |
|---|---:|
| Location precision | 100% |
| Location recall | 100% |
| Event type accuracy | 100% |

**Important:** These results only verify that the evaluation script works correctly with matching labels. They do not represent the actual performance of the EagleRadar pipeline.

## 4. Limitations

- Only 12 synthetic posts are available.
- The full processing pipeline is not yet implemented.
- No real model predictions have been evaluated.
- Clustering metrics are not yet implemented.
- The test set should be expanded to 30–50 synthetic posts.

## 5. Next Steps

- Implement the missing pipeline components.
- Add clustering evaluation metrics.
- Generate predictions using the actual pipeline.
- Evaluate the predictions against the labelled test set.
- Expand the dataset and review the labels with the team.
