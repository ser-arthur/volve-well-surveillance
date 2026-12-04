# Rule register

Each rule, what it checks, what it finds in the Volve file, and the test that holds it. Counts are well-days. Every count was first found by a separate route from the raw sheet before it went into a test.

| Code | Rule | Channels | Trust | What it finds | Tests |
|---|---|---|---|---|---|
| R1 | Failed gauge: zero from the day after the last positive pressure reading to the end of the record, for 30 days or more | Downhole pressure and temperature | failed | 2,142 days: F-12 2,095 from 12 October 2010, F-14 47 from 2 August 2016 | `test_gauge.py`: `test_r1_gauges_fail_for_good_on_f12_and_f14` |
| R2 | Dropout: a zero that can't be a reading. Downhole readings are never zero; wellhead temperature is never exactly 0 °C; wellhead pressure only counts while the well is on stream | Downhole pair, wellhead pressure and temperature | failed | Downhole 170 days, 22 in service (F-14 19, F-11 2, F-1 C 1) and 148 during commissioning. Wellhead temperature 302. Wellhead pressure 4, all on days the well was on stream (F-11 2, F-12 1, F-14 1). The other 275 zero wellhead pressures fall on days the well was shut in or not yet started, and are kept: a well with no pressure in it can read zero. | `test_r2_*` |
| R3 | Held value: the same value, to 0.001, on two or more days running after the first. The choke is a setting and is left out, and so are readings within 0.01 of zero, where noise rounds to a repeat | Downhole pair, wellhead pair, annulus, choke pressure drop | suspect | Downhole temperature 203, downhole pressure 94 (64 of them F-15 D at 345.91 bar after its kill in July 2016), wellhead temperature 49, wellhead pressure 41, annulus 40, choke pressure drop 34 | `test_r3_*` |
| R4 | Part-day outage: pressure and temperature both at the same fraction of the day before or after. Also a gauge's first days back after reading zero, while both readings sit below 90% of the next day's: it came on part-way through a day, and the temperature is still warming | Downhole pair | suspect | 36 days. Same fraction, 29: F-14 22, F-12 3, F-11 2, F-1 C 2. First days back, 7, all F-14: 20 May, 29 and 30 June 2008, 7 and 16 April 2009, 23 February 2010 and 29 September 2013. | `test_r4_*` |
| R5 | Commissioning: gauge readings before the well first produced. They are real readings of a well not yet started, so R5 adds a note and leaves them valid | Downhole pair | note, stays valid | 180 days: F-14 151, F-11 13, F-1 C 12, F-15 D 4. Of the 180 downhole pressures, 148 are dropouts (failed), 4 also carry R4, and 28 are valid. | `test_r5_*` |
| R6 | Cold reading: more than 5 °C colder than usual for the well in the same state. Shut in, against its median shut-in temperature; flowing all day, against its previous 30 days of full flowing days; part of a day, against the colder of the two. A cold shut-in reading within 2 days of the wellhead pressure rising by 10 bar or more, with the downhole pressure no lower than before the rise, is fluid pumped into the well, as in a bullhead kill: a note, and the reading stays valid | Downhole pair | suspect; pumping is a note | Cold, 10 days. Flowing or part flowing, 6: F-12 on 20 and 21 May and 29 and 30 June 2008, F-14 on 27 September 2013 and 27 June 2014. Shut in, 4: F-14 on 1 August 2016, the gauge's last part-day, and F-15 D on 13 July and 1 and 2 August 2016, where its readings froze. Pumping, 5: F-15 D on 10 to 12 July 2016 and F-14 on 30 and 31 July 2016. | `test_r6_*` |
| R7 | Physical order: downhole pressure above wellhead pressure, downhole temperature above wellhead temperature, choke 0 to 100%, at most 24 hours on stream (25 on the autumn clock change) | Flagged on the downhole channel, the choke or the hours | suspect | Pressure 2 days, both part-day outages. Temperature 19 days: 15 R4 days, F-12 on 20 and 21 May 2008, and F-14 on 27 September 2013 and 27 June 2014. Every one of the 21 also carries R4 or R6, so R7 never flags a reading on its own in this file. No choke or hours out of range; a test with made-up rows checks both. | `test_order.py`, `test_review.py`: `test_r7_never_flags_a_reading_on_its_own` |
| R8 | From a failed input: a calculated value whose input on the same day failed, is suspect or is missing | Tubing pressure drop, oil rate, water cut, gas-oil ratio | from_failed_input | Tubing pressure drop 2,454, including all 2,095 of F-12's after its gauge failed, which equal the wellhead pressure. Oil rate 6. Water cut 3, the days R10 flags. | `test_trust.py`: `test_r8_*` |
| R9 | Volumes against hours. A volume on a day with zero hours on stream: under a tenth of the well's usual full day, the volume is flagged as a trace; larger, the hours are flagged, since the well flowed. Hours on stream with no volume: the volumes are flagged only when the wellhead warmed to at least half its usual flowing temperature, showing the well flowed. A negative volume flags itself | Hours, volumes | suspect | Volume with zero hours 34 days: the hours flagged on 2 (F-11's 1,027 Sm³ of oil on 17 January 2015 and F-4's 6,264 Sm³ injected on 18 June 2011), a trace flagged on 32 (water injected on F-4 17 and F-5 13; gas and water on F-12 and F-14 on 26 December 2011). Hours with no volume, 6 of the 12 producer days; the injectors have no wellhead readings, so the check stays silent on their 4. Negative water 4. | `test_volumes.py` |
| R10 | Volume against instruments: a producer's oil, water or gas rate more than five times the median of the 15 days around it, or under a fifth of it, by at least 300 Sm³ of oil or water or 45,000 Sm³ of gas, on a day of 12 hours or more when the choke, wellhead pressure and wellhead temperature all sat near their own medians | Oil, gas, water | suspect | 3 days, all F-12 water: 8,020 Sm³ on each of 24 and 25 May 2008, against 8 to 30 Sm³ on the days around, and 683 Sm³ on 22 November 2008, the day after 734 Sm³ on a part day, against 7 to 172 Sm³ on the other days of that fortnight | `test_rules_r10_r13.py`: `test_r10_*` |
| R11 | Field-wide hold: three or more wells repeat every working pressure and temperature from the day before, to 0.001. The data system held its values, and the day was never recorded | Downhole pair, wellhead pair | suspect | 5 days: 22 to 24 August 2014 and 18 and 19 January 2015, on F-1 C, F-11, F-14 and F-15 D, and on F-12's wellhead pair. 90 readings. Separate faults on three wells in 2016 don't count as a hold. | `test_r11_*` |
| R12 | Allocated gas: a producer's gas-oil ratio equals another producer's on the same day, to within 0.01%, so its gas was booked with one field-wide ratio | Gas, gas-oil ratio | allocated | 6,192 well-days on 2,083 dates from July 2008 to August 2016, none in 2012: F-12 2,014, F-14 1,771, F-11 1,089, F-15 D 762, F-1 C 427, F-5 129. On 15 June 2015 all five producers share one ratio. | `test_r12_*` |
| R13 | Level shift after an outage: downhole minus wellhead pressure moves by more than 5 bar between up to 7 full flowing days either side of a gauge outage, while the choke stays within 2 points and the oil rate within 10%. Days whose choke or rate departs from their side's median are left out first, and each side needs 3 days left | Downhole pressure | suspect | None in this file. A planted 8 bar step on F-14 in November 2008 is caught on all 7 days after it. Shut-in days aren't compared: work from surface can move a shut-in well's wellhead pressure by tens of bar. | `test_r13_*` |

The downhole rules R1 to R5 agree day for day with the dashboard's gauge states at commit `5a64715` of `volve-field-data-analysis`: all 2,469 of its findings, plus one more, F-14 on 7 April 2009, a gauge coming back part-way through a shut-in day (`test_the_downhole_gauge_rules_agree_with_the_dashboard`). R5 still finds the same days as the dashboard; here it leaves them valid.

A measured channel that reads exactly zero on every day of a well's role is labelled not fitted, like a gauge the well doesn't have: no working instrument reads exactly zero for years. That covers the injectors' choke pressure drop, zero on all 6,185 days F-4 and F-5 report it as injectors, while F-5's reads normally once it produces, and F-1 C's annulus pressure, zero on all 17 days it reports it (`test_a_measured_channel_at_zero_for_a_whole_role_is_not_fitted`).

R14 was a candidate for allocation updates: a step in water cut at the turn of a month while the choke and wellhead pressure held steady, the mark of a monthly allocation factor changing. None of the 190 month boundaries in the file shows one. The largest, on F-15 D on 1 October 2014, follows a restart on 29 and 30 September. R14 was dropped.

## Planted faults

`python -m surveillance.faults` plants faults of one kind at a time in clean stretches of the real data, runs the whole pipeline on the copy, and counts what the rules catch. A clean stretch is 30 days or more of a producer flowing all day with every reading the rules look at usable: 1,490 days in 34 stretches. Plants sit at least 45 days apart on a well and 12 days from the ends of their stretch. Each kind runs three rounds of up to 40 plants, with seed 2026.

A plant counts as caught when at least one reading it should get flagged ends up flagged. A false flag is a reading in a clean stretch that the plant didn't change, usable before and flagged after. The intervals are Wilson 95% intervals.

| Fault planted | Rule meant to catch it | Caught | 95% interval | Caught by that rule | False flags | Clean readings checked |
|---|---|---|---|---|---|---|
| Gauge repeats one day's pressure and temperature for 3 to 6 days | R3 | 94 of 94 | 96.1 to 100% | 94 | 5 | 39,402 |
| Gauge reads zero for a day | R2 | 93 of 93 | 96.0 to 100% | 93 | 0 | 40,044 |
| Pressure and temperature both at 30 to 90% of the real value | R4 | 96 of 96 | 96.2 to 100% | 94 | 0 | 40,038 |
| A one-day dropout, then the gauge reads 6 to 20 bar off for 10 days | R13 | 70 of 96 | 63.3 to 80.8% | 70 | 0 | 39,078 |
| 1,000 to 8,000 Sm³ of water added to one day | R10 | 37 of 97 | 29.1 to 48.1% | 37 | 0 | 40,133 |
| A producing day booked with zero hours | R9 | 97 of 97 | 96.2 to 100% | 97 | 0 | 40,133 |
| Every producer repeats the day before's readings for 1 or 2 days | R11 | 9 of 9 | 70.1 to 100% | 9 | 1 | 40,050 |

The bench was run again after the changes made in answer to the first review round, and gave identical results, plant for plant.

What the numbers mean:

- The two part-day plants caught by another rule were caught by R6. Both fell on days F-11's rate changed, where R4's comparison with the days either side doesn't hold.
- The six false flags on held values and field-wide holds are one effect. On each, the reading the plant copied was already within 0.001 of the day before it, so once the plant repeated it, R3 counted that reading as the start of the run. That is how R3 is defined. A real gauge that drifted by less than 0.001 and then stuck would be flagged the same way.
- R13 misses 26 shifts, all where production changed: the choke moved more than 2 points between the two sides on 13, the oil rate moved more than 10% on 8, and on 5 one side had fewer than 3 steady days. With production changing, a step in downhole minus wellhead pressure can be real, so R13 leaves it alone.
- R10 only acts on a rate five times the usual or more. Of the 44 spikes that took the day's water past five times what the well produced that day, R10 caught 37. The other 53 stayed under that line. By the water already flowing: under 500 Sm³ a day, 31 of 38 caught; 500 to 2,000, 6 of 11; over 2,000, none of 48.
- The first full run found 7 false flags from R13 after a part-day plant on F-11 on 30 March 2015. The days before it included a three-day choke-back, and medians over the 7 days hid it. R13 now leaves out days whose choke or rate departs from their side's median. That removed the 7 false flags and cost 3 caught shifts, from 73 to 70.

## Blind review

### Round 1

`python -m surveillance.review` drew a sample of 200 readings to be judged from the raw data alone. 120 carry a flag from a rule that rests on judgement: R3 37, R2 on the wellhead 23, R4 15, R6 12, R9 12, R5 10, R11 8 and R10 3. R7 and R13 have no readings of their own to draw. 80 carry no flag: 50 on days the well changed and 30 on other days. Rules whose findings follow from the data with certainty aren't sampled: R1, R2 on the downhole gauge, R8 and R12. Each item is a different well-day, drawn with seed 2026, and the sample is fixed in `review/sample.csv`.

Two AI agents labelled every item, each on a different large language model and each briefed as a petroleum engineer with [review/reviewer_brief.md](../review/reviewer_brief.md), which says nothing about the rules. `python -m surveillance.agent_review` writes their batches and collects their answers. Their labels and notes are in `review/labels_agent_a.csv` and `review/labels_agent_b.csv`, and [how-it-works.md](how-it-works.md#blind-review) sets out the method, what the review found and the changes it points to.

The agents gave the same label to 158 of the 200 items (Cohen's kappa 0.68), and agreed on data fault or not for 167 of the 184 items both decided (kappa 0.81).

The share of each rule's decided items that an agent called a data fault, with its 95% interval:

| Rule | Items | Agent A | Agent B | Both agree |
|---|---|---|---|---|
| R11 Field-wide hold | 8 | 100% (68 to 100) | 100% (68 to 100) | 100% (68 to 100) |
| R10 Volume against instruments | 3 | 100% (44 to 100) | 100% (44 to 100) | 100% (44 to 100) |
| R4 Part-day outage | 15 | 100% (80 to 100) | 100% (80 to 100) | 100% (80 to 100) |
| R6 Cold reading | 12 | 67% (39 to 86) | 91% (62 to 98) | 88% (53 to 98) |
| R3 Held value | 37 | 78% (62 to 88) | 86% (72 to 94) | 88% (72 to 95) |
| R2 Dropout, at the wellhead | 23 | 73% (52 to 87) | 25% (11 to 47) | 50% (24 to 76) |
| R9 Volumes and hours | 12 | 30% (11 to 60) | 30% (11 to 60) | 43% (16 to 75) |
| R5 Commissioning | 10 | 10% (2 to 40) | 14% (3 to 51) | 17% (3 to 56) |
| No flag: share judged sound | 80 | 95% (88 to 98) | 100% (95 to 100) | 100% (95 to 100) |

The scores are for the rules as they stood when the sample was drawn, at commit `fdc5b6d`; scoring `review/labels_agent_a.csv` with the rules at that commit reproduces a column. The changes that followed are set out in [how-it-works.md](how-it-works.md#changes-made-after-round-1).

### Round 2

`python -m surveillance.review draw2` drew a second sample after the changes, with seed 2027, from well-days the first sample doesn't use: 177 items, 97 flagged (R3 37, R2 on the wellhead 23, R4 15, R9 12, R11 8 and R6 2) and 80 not (50 on days the well changed and 30 on other days). R10's 3 flags, and all but 2 of R6's 10 cold days, were in the first sample. The same brief and the same two agents labelled every item. The sample is in `review/sample_round2.csv`, the labels in `review/labels_agent_a_round2.csv` and `review/labels_agent_b_round2.csv`.

The agents gave the same label to 146 of the 177 items (Cohen's kappa 0.74), and agreed on data fault or not for 158 of the 174 items both decided (kappa 0.81).

| Rule | Items | Agent A | Agent B | Both agree |
|---|---|---|---|---|
| R11 Field-wide hold | 8 | 100% (68 to 100) | 100% (68 to 100) | 100% (68 to 100) |
| R4 Part-day outage | 15 | 100% (80 to 100) | 100% (80 to 100) | 100% (80 to 100) |
| R6 Cold reading | 2 | 100% (34 to 100) | 100% (34 to 100) | 100% (34 to 100) |
| R2 Dropout, at the wellhead | 23 | 100% (86 to 100) | 43% (26 to 63) | 100% (72 to 100) |
| R9 Volumes and hours | 12 | 80% (49 to 94) | 80% (49 to 94) | 89% (57 to 98) |
| R3 Held value | 37 | 59% (44 to 74) | 68% (52 to 80) | 65% (48 to 79) |
| No flag: share judged sound | 80 | 100% (95 to 100) | 100% (95 to 100) | 100% (95 to 100) |

`python -m surveillance.review score review/labels_agent_a_round2.csv review/sample_round2.csv` reproduces a column.
