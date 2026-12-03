# How it works

This document follows the project's reasoning in order: the data, the problem with it, what this version sets out to do, how it does it, and how we check that it works. The rule-by-rule detail, with counts and tests, is in [rules.md](rules.md).

## 1. The data

Volve is an oil field in the Norwegian North Sea, operated by Statoil, now Equinor. It produced from February 2008 to September 2016, and in 2018 Equinor released its data to the public. This project uses the daily production file: one row per well per day for seven wells.

| Well | Role |
|---|---|
| F-12, F-14, F-11, F-15 D, F-1 C | Producers |
| F-4 | Water injector |
| F-5 | Water injector, then a producer from April 2016 |

Each row holds the numbers recorded for that well on that day. Most are measured by an instrument; the rest are the time on stream, a setting, the volumes booked to the well, and one calculated value:

| Reading | What it is | Kind |
|---|---|---|
| Hours on stream | How long the well flowed or injected that day | Time |
| Downhole pressure and temperature | From a gauge deep in the well, near the reservoir | Measured |
| Wellhead pressure and temperature | Measured at the top of the well | Measured |
| Annulus pressure | Pressure in the space between the tubing and the casing | Measured |
| Choke pressure drop | The pressure lost across the choke | Measured |
| Choke opening | How far the choke valve is open, in % | Setting |
| Tubing pressure drop | Downhole minus wellhead pressure | Calculated, though the file gives it as a reading |
| Oil, gas and water | The volumes booked to the well | Booked volume |
| Water injected | The volume injected | Booked volume |

To these the project adds three calculated values: the oil rate while on stream, the water cut, and the gas-oil ratio.

The file has 15,634 rows. Giving every well one entry for every calendar day from its first row to its last makes 15,862 well-days. With 16 readings each, that is 253,792 readings, of which 149,866 have a value.

## 2. Terms used here

- **Reading:** one number for one well on one day, such as F-14's wellhead pressure on a given date.
- **Channel:** one kind of reading, such as wellhead pressure or water volume. Each channel is a column of the file, or a value calculated from the file. There are 16: 13 from the file and 3 calculated.
- **Well-day:** one well on one day. It holds 16 readings, one per channel.
- **Data fault:** the number is wrong. The well was doing something, and the record doesn't describe it.
- **Well event:** the number is right, and the well changed. Some events are planned, such as a shut-in, a choke change or a restart. Others aren't, such as water breaking through to a well.
- **Abnormal behaviour:** a well event nobody planned. Finding these is the aim of a later phase.
- **Anomaly:** anything unusual in the data. Every anomaly is either a data fault or a well event.
- **Flag:** a rule's finding on a reading, with the reason for it.

## 3. The problem

An unusual number has two possible explanations: the record is wrong, or the well changed. The two can look alike.

Take a wellhead pressure of zero. On a day the well flowed, it can't be a reading: fluid is moving up the tubing, so there must be pressure behind it. On a day the well was shut in, the wellhead pressure is normally high, since the column of fluid below still pushes up, and a zero is still possible if the crew bled the well down on purpose. The same number is a data fault on one day and a plausible reading on another.

Data faults come from four places:

1. **The instrument.** A gauge fails, sticks on one value, or works for only part of the day.
2. **The data system.** The platform's recording system stops and carries the previous day's values forward.
3. **Bookkeeping.** Volumes aren't measured well by well. The field's total is shared out between the wells, so a well's gas can be an estimate, and a volume can land on the wrong day.
4. **Calculation.** A value worked out from a bad input inherits the problem. After F-12's downhole gauge failed in October 2010, it read zero for six years, and the file's tubing pressure drop for F-12, downhole minus wellhead pressure, became equal to the wellhead pressure. It looks like a real number, and it isn't.

The faults have to be found first. Anything that looks for abnormal behaviour in the raw file finds broken gauges and bookkeeping before it finds anything about the wells. Equally, the faults must be found without treating real well events as faults, since those events are exactly what the later phase needs to see.

## 4. What this version does

It gives every reading two labels: what the well was doing that day, and whether the reading can be used, with the reasons. Three principles follow from the problem:

- **Nothing is deleted.** A reading that can't be used is labelled, and stays in the table with its reasons. Whoever uses the data decides what to do with it. Gas booked with a field-wide ratio, for example, says nothing about one well and is still right for the field's total.
- **Well events stay usable.** A shut-in, a restart or a change of choke is never a fault in itself.
- **Every label explains itself.** Each finding names the rule that made it.

This version doesn't look for abnormal behaviour, and it doesn't replace bad readings with estimates. Both come later, and both depend on this step.

## 5. Step 1: what the well was doing

Each well-day gets one context:

| Context | Meaning |
|---|---|
| `flowing` | Produced for the whole day |
| `flowing_part` | Produced for part of the day |
| `injecting` | Injected water for the whole day |
| `injecting_part` | Injected water for part of the day |
| `shut_in` | Zero hours on stream and no volume |
| `before_start` | A row from before the well's first volume |
| `empty_row` | A row with nothing recorded in it |
| `no_row` | A date the file leaves out |

The context comes from the record's own hours on stream and volumes. A full day is at least 23.5 hours, or 22.5 on the day the clocks go forward. When hours and volumes disagree, such as a volume booked against zero hours, the well counts as on stream for part of the day, and rule R9 flags the disagreement. Whether a well is a producer or an injector comes from the operator's own column in the file.

Shut-in days matter more than they might seem to. When a well stops flowing, its downhole pressure climbs back towards the pressure of the reservoir around it. A shut-in is the cleanest measurement the record holds of reservoir pressure, which shows how fast the field is being drained and whether water injection is holding the pressure up. While a well flows, its downhole pressure is that reservoir pressure less whatever it takes to push the fluid in. Plotting shut-in pressures over time is standard practice in reservoir engineering, so a method that treated shut-in readings as suspect would throw away some of the most valuable data in the file.

Other clues could confirm a shut-in: the choke closing, the wellhead cooling, the downhole pressure rising. They aren't used yet. When they are, they will act as checks on the context, flagging a day whose clues disagree with its hours and volumes. The context itself stays defined by hours and volumes, so the extra clues can't make it stricter than the record.

## 6. Step 2: whether a reading can be used

Each reading gets one trust label:

| Trust | Meaning | Reasons given |
|---|---|---|
| `valid` | Passes every rule for its channel | None needed |
| `allocated` | A volume booked with a field-wide factor: right for field totals, and only an estimate for the well | Yes |
| `suspect` | Probably wrong | Yes |
| `from_failed_input` | Calculated from a reading that failed or is suspect | Yes |
| `failed` | The instrument gave no reading | Yes |
| `missing` | Nothing was recorded | None needed: there is no value |
| `not_fitted` | The well has no such instrument in that role, such as a downhole gauge on the injectors | None needed |

A reading can collect several reasons. It takes the most serious trust among them, in the order of the table, and all its reasons stay listed.

Trust belongs to each reading. A label for the whole day would throw information away: after F-12's gauge failed, its downhole readings are useless, while its wellhead pressure, choke and volumes are as good as before. A summary per day, such as which channels can be used, can be derived from the readings whenever it's needed.

Across the record, 129,107 of the 149,866 readings with a value are valid, 12,363 allocated, 715 suspect, 2,506 calculated from a failed input, and 5,175 failed.

## 7. The rules

Each rule looks for one kind of data fault. They are grouped here by where the fault comes from.

| Source | Rule | What it finds | Trust it gives |
|---|---|---|---|
| Instrument | R1 Failed gauge | A gauge that reads zero from one day to the end of the record | failed |
| | R2 Dropout | A zero that can't be a reading, such as a downhole pressure of zero | failed |
| | R3 Held value | A measured reading repeats the same value, to 0.001, for two or more days after the first: the gauge has stuck. It checks the downhole and wellhead pressures and temperatures, the annulus pressure and the choke pressure drop. The choke is left out, since it's a setting an operator can leave alone for weeks | suspect |
| | R4 Part-day outage | Pressure and temperature both down by the same fraction: the gauge worked for part of the day, and the missing hours averaged in as zero | suspect |
| | R5 Commissioning | Gauge readings from before the well first produced | suspect |
| | R6 Cold reading | A gauge much colder than usual for the well in the same state | suspect |
| | R13 Level shift | After an outage, the gauge comes back reading several bar off while the well produces the same way | suspect |
| Physics | R7 Physical order | Something that can't happen, such as downhole pressure below wellhead pressure | suspect |
| Data system | R11 Field-wide hold | Three or more wells repeat every reading from the day before: the recording system stopped | suspect |
| Bookkeeping | R9 Volumes and hours | A volume with zero hours on stream, hours with no volume, or a negative volume | suspect |
| | R10 Volume against instruments | A volume five times the usual, or under a fifth of it, while the choke and wellhead readings stay where they were | suspect |
| | R12 Allocated gas | A gas-oil ratio equal to another well's on the same day: the gas was booked with one shared ratio | allocated |
| Calculation | R8 From a failed input | A calculated value whose input failed or is suspect | from_failed_input |

Two findings from building them: R7 never flags a reading on its own in this file, since every one of its findings is also caught by R4 or R6. And a candidate R14, for a water cut that steps when a monthly allocation factor changes, found nothing and was dropped.

## 8. Checking the rules

### Three kinds of evidence

Two questions need answering. Do the rules work as designed? That is verification. Does the design match what really happened at Volve? That is validation. Each kind of evidence covers a gap in the one before it.

| Evidence | Where the answer comes from | What it proves | What it can't prove |
|---|---|---|---|
| Tests on known cases | Our own audit of the data | Each rule does what it was meant to do | The rules were built from these cases, so the check is partly circular |
| Planted faults | Faults we put into clean data ourselves, so the truth is certain | How many faults of each kind get caught, and how many clean readings get flagged by mistake | Real faults may not look like the ones we invented, and no real well events appear in it |
| Blind review | An engineer's judgement on real readings | How often a flag is right on the real record, and what the rules miss | It rests on one person's judgement, and some groups are small |

As an analogy from machine learning: the rules are a model written by hand, the known cases are its training data, the planted faults are a test set with certain answers, and the blind review is a held-out test set labelled by a person.

### Tests on known cases

The audit that came before the rules found cases of each kind of fault, and each rule has tests that hold its findings in place. Some of those cases are certain. A gauge reading zero for six years while its well kept producing has failed, a downhole pressure of zero is impossible, and five wells sharing a gas-oil ratio to within 0.01% is arithmetic. Others were our judgement, such as a temperature that repeats or a volume that jumps while nothing else moves. Each was checked by hand against what the well was doing, and a test can only show that a rule agrees with that judgement.

The downhole gauge rules also agree, day for day, with the gauge states of the production dashboard built on the same data.

### Planted faults

Faults of seven kinds were planted in clean stretches of the real data, the whole pipeline was run on each copy, and the results were counted. A clean stretch is 30 days or more of a producer flowing all day with every reading usable.

| Fault planted | Rule meant to catch it | Caught | False flags | Clean readings checked |
|---|---|---|---|---|
| The gauge repeats one day's readings for 3 to 6 days | R3 | 94 of 94 | 5 | 39,402 |
| The gauge reads zero for a day | R2 | 93 of 93 | 0 | 40,044 |
| Pressure and temperature both at 30 to 90% of the real value | R4 | 96 of 96 | 0 | 40,038 |
| A one-day dropout, then the gauge reads 6 to 20 bar off | R13 | 70 of 96 | 0 | 39,078 |
| 1,000 to 8,000 Sm³ of water added to one day | R10 | 37 of 97 | 0 | 40,133 |
| A producing day booked with zero hours | R9 | 97 of 97 | 0 | 40,133 |
| Every producer repeats the day before's readings | R11 | 9 of 9 | 1 | 40,050 |

The misses are where the rules can't tell a fault from a real change. R13 misses gauge shifts that come with a change in choke or oil rate, where a real step in pressure looks the same. R10 acts only on a volume five times the usual or more, and caught 37 of the 44 spikes that big. The six false flags are one effect of how R3 rounds to 0.001. The planted faults also changed a rule: in the first run, R13 flagged 7 clean readings after a planted outage, because the days it compared included a choke-back, and R13 was fixed. [rules.md](rules.md#planted-faults) has the details.

### Blind review

The first two kinds of evidence share a limit: in both, we wrote the answer key. The blind review gets an answer key from someone else, on the real record, where real well events appear.

**How the sample was drawn.** The review covers 200 readings, chosen in five steps.

1. Every rule runs on every one of the 253,792 readings.
2. Each flagged reading goes into the group of the rule that flagged it. A reading flagged by two rules goes to the more specific one: a field-wide hold also repeats values, so it counts under R11 before R3, and a part-day outage or a cold reading comes before R7. The groups then split in two. Rules whose findings are certain stay out of the review: R1, R2 on the downhole gauge, R8 and R12. A gauge that reads zero for six years, a downhole pressure of zero, a calculation from a bad input and two identical gas-oil ratios leave nothing for an engineer to judge. The rules that involve judgement go in.
3. A set number of each judgement rule's readings is drawn at random, from the 12 channels shown on the review page. The calculated channels aren't reviewed.

| Rule | Flagged readings on the channels reviewed | Drawn |
|---|---|---|
| R2 Dropout, at the wellhead | 551 | 23 |
| R3 Held value | 386 | 37 |
| R11 Field-wide hold | 90 | 8 |
| R9 Volumes and hours | 78 | 12 |
| R4 Part-day outage | 66 | 15 |
| R5 Commissioning | 60 | 10 |
| R6 Cold reading | 32 | 12 |
| R10 Volume against instruments | 3 | 3 |
| Total | 1,266 | 120 |

The numbers drawn were set by judgement, with no formula, towards three aims. First, each rule gets enough items for its score to mean something. With 10 items, a rule confirmed on 9 of them has a 95% interval of 60% to 98%; with 37 items, 33 confirmed gives 75% to 96%. A rule with fewer flags than that gives all it has, as R10 does with 3. Second, rules whose flags vary most get more. R3 covers six channels, and its held temperatures were the flags most in need of checking when the rules were built, so it gets the most. R2 at the wellhead flagged more readings, and a zero reading is seldom in doubt, so it gets fewer. Third, the total stays near 120, so the whole review takes two to three hours.

4. 80 readings no rule flagged are drawn: valid readings with no reason attached. A simple test marks the days the well changed. It is separate from the rules and has no effect on any flag. Compared with the day before, a day counts as a change day when the choke moved by more than 2 points, the hours on stream by more than 1, the wellhead or downhole pressure by more than 5 bar, the oil and water together or the water injected by more than 25% (on volumes over 100 Sm³), or the context changed, such as from flowing to shut in. 4,345 of the 15,862 well-days pass. 50 readings come from those days and 30 from the rest. For each, a well-day is drawn first, then one of its unflagged readings.

The sample leans towards change days on purpose. On a quiet day almost every reading is plainly fine, so a sample of quiet days would say little. Change days are where a rule is most likely to miss a fault or to take a real event for one. The 30 from other days are a baseline. The test's thresholds are deliberately loose, and the choke and pressure ones match the tolerances the rules use for a steady choke and a pressure step. They decide only where the 50 are drawn from.

5. Each reading comes from a different well-day. The 200 are shuffled and numbered V001 to V200, so their order gives nothing away. One random generator, started from seed 2026, makes every choice in turn: the draws within each rule, the unflagged days and readings, and the shuffle. Anyone who runs the same code gets the same 200 in the same order. The sample is kept in `review/sample.csv`, which lists only the item, well, date and channel.

**What the reviewer sees.** For each item, one reading to judge, with the well's raw data for a week either side, that reading over 30 days either side, and the same channel on the other wells. The reviewer doesn't see whether a rule flagged it, or why, and the items are shuffled. Each item is one reading. The rest of the day is there as evidence for judging it.

**What the reviewer decides.** Whether the reading is a data fault, a real change, normal, or can't be told from what's shown. This is an engineer's judgement, made the way it would be on a real asset: does the reading fit the physics, the other readings that day, the other wells and the well's own history? It isn't written down as rules, because rules written for the review would bring back the circularity the review is there to break. The reviewer can add a note on each item to record the reasoning.

**How it is scored.** Each reviewed reading falls into one of four outcomes:

| | Reviewer says: data fault | Reviewer says: real change or normal |
|---|---|---|
| **A rule flagged it** | True positive: the rule was right | False positive: a false alarm, often a well event mistaken for a fault |
| **No rule flagged it** | False negative: a fault the rules missed | True negative |

Items marked "can't tell" are counted and kept out of the scores. For each rule, the share of its flags the reviewer confirms is reported with a 95% interval. Each rule is sampled at its own rate, so its score stands on its own; a single figure for all flags together has to weight each rule by its share of the 1,266 flagged readings. The unflagged readings give the share of faults the rules miss, on those days.

**Its limits.** The reviewer helped build the project and has seen some of the cases the rules were built from. Some of those cases may come up in the sample, so the scores are reported twice: on all items, and on the items that weren't among the cases studied while building the rules. The unflagged sample leans towards days the well changed, so its miss rate describes those days. A second reviewer labelling the same items would show how far two engineers agree.

**Results:** pending, until the review is complete.

## 9. Limits

- The file holds daily averages, so anything that happens within a day is seen only through its effect on the average.
- Volumes are shared out from the field's total. R12 finds gas booked with a shared ratio; any other effect of how volumes were allocated is invisible in this file.
- The context comes from hours and volumes alone, as recorded.
- R10 finds only large jumps, at steady instruments. R13 can't separate a gauge step from a real one while production is changing.
- The blind review rests on one reviewer.

## 10. What comes next

- Score the blind review, then fix or drop any rule the scores don't support, and publish the results.
- Use the choke, wellhead temperature and pressure trend as checks on the context.
- Plot trusted shut-in downhole pressures over time for each well, as a view of reservoir pressure.
- Look for abnormal behaviour using only trusted readings.
- Rebuild F-12's downhole pressure after its gauge failed, from the readings that still work.
- Check what Equinor's full Volve release adds. It may hold readings taken more often than daily, which would let the rules be checked against the source the daily file was built from, and well tests and reports that could check the allocated volumes. Its contents haven't been reviewed yet.
