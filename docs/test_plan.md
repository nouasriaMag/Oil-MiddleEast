# Test plan

Written after the labels were finished, and before any score was calculated or the
detector was run on a 2025 image. Nothing here changes after the 2025 results are
seen. If a test fails, it is reported as failed.

## Definitions

- **Reading:** one berth on one date. The detector answers occupied, empty or
  unknown.
- **Activity:** occupied readings divided by occupied plus empty readings, for all
  readings in a month. Unknown readings are left out.
- **Activity range:** the same share with every unknown counted as empty, and then
  with every unknown counted as occupied.
- **Average error:** the mean of the absolute differences between prediction and
  truth.

## Tuning, on the 100 labels from 2023-2024 only

| Setting | Values to compare |
|---|---|
| Cloud limit | 10, 20, 30 and 50% |
| Change limit | 3, 4, 5, 6 and 7 times the noise |

The pair with the highest F1 score wins. F1 combines precision and recall, and here
an unknown ship counts as missed. If pairs tie, the lower cloud limit wins, then the
change limit closest to 5. The settings are then frozen.

## A. Does the detector work?

- **Data:** the 100 labels from 2025, used once. Images labelled unclear are left
  out of the scores, and their number is reported.
- **Precision:** of the berths called occupied, the share that had a ship.
- **Recall, strict:** of the berths with a ship, the share called occupied. Unknown
  counts as missed.
- **Recall, unknowns left out:** the same, using only berths that got an answer.
- **Also shown:** a confusion table, 95% Wilson intervals, and how often ships and
  empty berths become unknown.
- **Pass:** precision and strict recall are both at least 80%. The strict recall is
  used so that the detector cannot pass by answering unknown.

## B. Does activity follow tanker calls?

- **Data:** activity of the 12 berths in the "yanbu" area, and monthly PortWatch
  tanker calls at Yanbu (King Fahd Port).
- **Method:** fit a straight line on the 24 months of 2023-2024, then predict the 12
  months of 2025.
- **Baseline:** same as last month.
- **Pass:** a lower average error than the baseline in 2025.

## C. Does activity follow crude exports?

- **Data:** activity of the 7 crude berths (`north_outer_1` to `4` and `muajjiz_1`
  to `3`), and monthly JODI crude exports of all Saudi Arabia.
- **Method, baseline and pass mark:** the same as in B.

For B and C, the report also shows the correlation over 36 months and over 2025, a
95% interval for each, a 95% bootstrap interval for the difference in average error,
the results for both ends of the activity range, and a chart.

## D. Does activity help to forecast Brent?

- **Forecast date:** the 5th of each month, or the next day with a price.
- **Target:** the Brent price on the next forecast date, about one month later.
- **Input:** the change in crude berth activity between the last two finished
  months. Images are assumed to be available within five days.
- **Published prices only:** FRED can be about a week late, so the newest price used
  is at least 8 days older than the forecast date.
- **Method:** a straight line from the input to the percentage change in price. For
  each forecast it is fitted again on the earlier forecasts whose target was already
  published. The input is standardised with those earlier values only.
- **Baseline:** no change from the newest published price.
- **Test months:** forecasts made in January to November 2025. The December target
  would be after the study period.
- **Pass:** a lower average error than the baseline.

## What the results cannot show

There are only 12 test months (11 for D), one port area, and an image about every
five days. A pass or a fail on so few months is weak evidence.
