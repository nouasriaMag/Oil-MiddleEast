# Ship detector plan

**Status: proposed, waiting for approval. No detector code has been written.**

The detector looks at one berth on one date and answers `occupied`, `empty` or
`unknown`. It compares the berth with how that same berth looks when it is empty.

## Images used

- The empty look is learned from 2023 and 2024 images only.
- No 2025 image is opened until the test plan is committed.
- The image of 2024-02-08 is excluded because it was over-corrected.
- Proposed rule: at each site, also exclude any image where more than 80% of the
  open sea has the lowest possible value in every band. The same rule would apply
  to 2025.

## Learning the empty look

1. Use images where less than 5% of the water around the berth is cloudy.
2. In each image, subtract the brightness of the water around the berth. This
   removes most haze and glare.
3. For each pixel, take the 20th percentile as a first guess of "empty".
4. Keep the images that look like this guess, and take their median.
5. Record how much each pixel normally varies in those images.

## Deciding for one image

1. Subtract the brightness of the water around the berth.
2. Subtract the empty look, in red, green, blue and near infrared. The jetty is
   in both pictures, so it cancels out.
3. Divide the change by the noise. The noise is the larger of two values: how
   much this pixel normally varies, and how rough the nearby water is today.
4. Join the strongly changed pixels into patches and keep the largest patch.
5. Measure the length and width of the patch along the berth.
6. Answer in this order:
   - `occupied` if the patch has the size of a ship and less than half of the
     water around the berth is cloudy.
   - `unknown` if less than 95% of the zone is visible.
   - `empty` in all other cases.

## Starting values

These will be tuned on the 2023 and 2024 labels, then frozen before 2025.

| Setting | Start | Reason |
|---|---|---|
| Strong change | 5 times the noise | Worked in the trial |
| Shortest ship | 120 m | Few patches in the trial were 60 to 120 m long |
| Shortest ship, `south_inner` berths | 75 m | Aramco lists ships from 76 m there |
| Widest ship | 125 m | Allows for blurred edges; wider patches are usually cloud |
| Weaker change for dim ships | 3 times the noise | Not tried yet |

The 95% visibility limit is fixed and will not be tuned.

## Difficult cases

**Busy berths.** `north_inner_2` had a ship on about 54% of clear dates. A plain
median learned the ship as "empty". Starting from the 20th percentile fixes this,
because ships are usually brighter than water.

**Dark ships.** A pixel counts as changed if it is darker or brighter than usual,
in any band. A weaker change is also accepted if it forms a long, solid shape
along the berth.

**Glare.** Rough, shiny water raises the noise, so a change must be stronger to
count. Most glare streaks also have the wrong size.

**Bright ships labelled as cloud.** The cloud mask is ignored for a patch that has
the size of a ship, if less than half of the surrounding water is cloudy. This is
an exception to the 95% rule. Without it, bright ships would be missed more often
than empty berths, and activity would look too low.

## Trial results

A scratch script tried the idea on 2023 and 2024 images. It did not include the
75 m limit or the weaker change for dim ships.

- **Cloud mask:** 208 of 565 readings that the mask made unknown contained a
  ship-sized change.
- **Learning from one year only:** learning from 2023 or from 2024 gave the same
  answer in 1,610 of 1,615 readings (99.7%).
- **Check by eye:** Claude labelled 60 random berth images before seeing the
  answers.

| Seen by eye | Occupied | Empty | Unknown |
|---|---|---|---|
| Occupied (15) | 12 | 1 | 2 |
| Empty (44) | 0 | 40 | 4 |
| Unclear (1) | 0 | 0 | 1 |

This check is small, and the labels are not the author's. It is not the final
test.

## Known weak points

- Dim green ships in rough water can be missed or marked unknown.
- A dark ship on calm, dark water may look like empty water.
- Shadows beside the south jetty can look like a small ship.
- A cloud with the size and position of a ship would be counted as a ship.

## Unit tests to write

Small made-up images of: an empty berth, a bright ship, a dark ship, a jetty only,
cloud, glare, a small boat, and a ship outside the zone.
