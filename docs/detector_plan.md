# Ship detector plan

**Status: approved and built. The author checked the picture of the 15 empty
berths and found no ships. The author labelled 200 images, and the
settings are frozen.**

The detector looks at one berth on one date and answers `occupied`, `empty` or
`unknown`. It compares the berth with how that same berth looks when it is empty.

## Images used

- The empty look is learned from 2023 and 2024 images only.
- The detector does not run on any 2025 image until the test plan is committed.
  Before that, only the labelling tool opens 2025 images.
- The image of 2024-02-08 is excluded because it was over-corrected.
- Other images with flat, black water are kept, because ships are still easy to
  see in them.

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
4. Join the changed pixels into patches and keep the largest patch.
5. Measure the length and width of the patch along the berth. This says whether
   it has the size of a ship.
6. Decide whether the berth can be seen. It can if at least 95% of the zone is
   visible. It also can if the patch has the size of a ship and less than the cloud limit (first 10%, 20% after tuning) of
   the water around the berth is cloudy.
7. Answer `unknown` if the berth cannot be seen, `occupied` if it can and there is
   a ship-sized patch, and `empty` if it can and there is none.

"The water around the berth" is a band from 40 m to 140 m outside the zone,
without the jetty, land and reefs. The 40 m gap is two pixels of the cloud mask.
It stops a bright ship labelled as cloud from counting against itself.

## Settings

Only two settings are tuned, on the 2023 and 2024 labels. 100 labels are too few
to tune more. Both are frozen before 2025.

| Tuned setting | Start | Values to compare |
|---|---|---|
| Cloud limit around the berth | 10% | 10, 20, 30 and 50% |
| Change limit | 5 times the noise | 3, 4, 5, 6 and 7 times the noise |

The tuning rule in `docs/test_plan.md` chose a cloud limit of 20% and a change limit
of 6. All results are in `data/tuning.csv`.

| Fixed setting | Value | Reason |
|---|---|---|
| Visible share of the zone | 95% | Project rule |
| Shortest ship | 120 m | Few patches in the trial were 60 to 120 m long |
| Shortest ship, `south_inner` berths | 75 m | Aramco lists ships from 76 m there |
| Widest ship | 125 m | Allows for blurred edges |
| Weaker change for dim ships | 60% of the change limit | Follows the change limit, so it is not a third tuned setting |
| Solid shape for dim ships | Fills 60% of its length times width | Rejects scattered glare |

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
the size of a ship, if less than 10% of the surrounding water is cloudy. This is
an exception to the 95% rule. Without it, ships would become unknown more often
than empty berths, and activity would look too low.

The author checked 16 such cases by eye. At a 50% limit all 16 would be called
occupied, but 4 had no ship. At 10%, the 6 called occupied all had a ship, and 5
real ships became unknown.

## Trial results

A scratch script tried the idea on 2023 and 2024 images. It used the
50% cloud limit and did not include the 75 m limit or the weaker change for dim
ships.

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

## Checks before the detector runs

1. The author checks one picture of the learned empty look of all 15 berths, to
   make sure that no ship is hiding in one.
2. The author labels 200 random images: 100 from 2023-2024 and 100 from 2025. The
   76 images already looked at are left out. They are in `data/already_seen.csv`.

## How unknowns are reported

- How often ships become unknown, compared with empty berths.
- Recall twice: with unknowns left out, and with unknown ships counted as missed.
- Monthly activity as a range: first with every unknown counted as empty, then
  with every unknown counted as occupied.

## Known weak points

- Dim green ships in rough water can be missed or marked unknown.
- A dark ship on calm, dark water may look like empty water.
- Shadows beside the south jetty can look like a small ship.
- A cloud with the size and position of a ship would be counted as a ship.
- Most zones are 80 to 120 m wide, so the 125 m width limit rarely rejects
  anything. Wide glare or cloud must be caught by the noise or the cloud mask.

## Unit tests

Small made-up images of: an empty berth, a bright ship, a dark ship, a jetty only,
cloud, glare, a small boat, and a ship outside the zone. Three more cover a bright
ship labelled as cloud, a ship surrounded by cloud, and a berth that is usually
busy.
