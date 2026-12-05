# Volve Well Surveillance

Which of the Volve field's daily well readings can be trusted, and why.

Volve is an oil field in the Norwegian North Sea, operated by Statoil, now Equinor. It produced from February 2008 to September 2016, and in 2018 Equinor released its data to the public. The daily production file has a row per well per day for seven wells: hours on stream, downhole and wellhead pressures and temperatures, the annulus pressure, the choke opening and the pressure drop across it, and the oil, gas and water booked to each well or the water injected into it.

An unusual number in that file has two possible explanations: the record is wrong, or the well changed. Both happen. F-12's downhole gauge failed in October 2010 and reported zero for the next six years. A gauge that worked for part of a day reports an average that counts the missing hours as zero. The file's tubing pressure drop, downhole minus wellhead pressure, depends on the downhole gauge, so after the failure it shows the wellhead pressure itself. And for much of the field's life, gas was booked to the wells by one field-wide ratio. Meanwhile the wells were shut in (closed at the wellhead), restarted and choked back (throttled at the valve that sets their rate), and those real changes can look like faults.

This project gives every reading two labels: what the well was doing that day, and whether the reading can be used, with the reasons. Nothing is deleted, and real well events stay usable, so a later step can look for abnormal behaviour in readings it can trust. [docs/how-it-works.md](docs/how-it-works.md) explains the reasoning from start to finish.

**Status:** first version, in progress. Thirteen rules, R1 to R13, are built and covered by tests. They have been checked three ways: against faults planted in clean stretches of the real data; by two rounds of blind review, in which two AI agents judged real readings without seeing the rules, once before the rules were changed in answer to the first round and once after; and against the daily drilling reports the crews wrote at the time. An optional events layer, off by default, adds four reasons of its own, E1 to E4, from well events in those reports.

## The labels

A reading is one value for one well on one day, such as F-14's wellhead pressure on 3 March 2009. A channel is one kind of reading. There are 16: the file's 13, and 3 calculated from them, the oil rate while on stream, the water cut and the gas-oil ratio. A well's role is producer or water injector; F-5 injected water until April 2016 and then produced.

**Context**, one per well and day:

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

**Trust**, one per reading, from most usable to least:

| Trust | Meaning |
|---|---|
| `valid` | Passes every rule for its channel |
| `allocated` | A volume booked with a field-wide ratio: right for field totals, and only an estimate for the well |
| `suspect` | Probably wrong |
| `from_failed_input` | Calculated from a reading that failed, is suspect or is missing |
| `failed` | The instrument gave no reading. The file still holds a number there, usually a zero |
| `missing` | No value recorded |
| `not_fitted` | The well never reports this channel in its role, or a measured channel reads exactly zero on every day of the role |

Every label from `allocated` to `failed` comes with the reasons that set it. Some valid readings carry a note, such as a reading taken before the well first produced.

## The rules

Each rule looks for one kind of data fault, and every flag it raises carries a reason code.

| Rule | What it finds |
|---|---|
| R1 Failed gauge | A downhole gauge reading zero from one day to the end of the record, or a few days of readings standing alone |
| R2 Dropout | A zero that can't be a reading |
| R3 Held value | A reading that repeats exactly for days, or a pressure that stays flat for two weeks |
| R4 Part-day outage | A gauge that worked for only part of the day |
| R5 Commissioning | Readings from before the well first produced: a note, and the reading stays valid |
| R6 Cold reading | A downhole gauge much colder than usual. Cold fluid pumped into a shut-in well gets a note |
| R7 Physical order | Something that can't happen, such as downhole pressure below wellhead pressure |
| R8 From a failed input | A calculated value whose input failed, is suspect or is missing |
| R9 Volumes and hours | A volume with zero hours on stream, hours with no volume, or a negative volume |
| R10 Volume against instruments | A volume that jumps while the choke and wellhead readings hold steady |
| R11 Field-wide hold | Three or more wells repeating every reading from the day before: the recording system stopped |
| R12 Allocated gas | Gas booked with one ratio shared across wells |
| R13 Level shift | A downhole gauge back from an outage reading several bar off |

Two of them find nothing on their own in this file: every R7 finding is also caught by R4 or R6, and R13 finds no shift, though it catches planted ones. E1 to E4 are the reasons the optional events layer adds: no tree at the wellhead, no downhole gauge connected, the annulus opened, and flow with no hours booked. [docs/rules.md](docs/rules.md) has each rule's thresholds, counts, reason codes and tests.

## How well the rules work

**Planted faults.** We copied the data, planted faults of seven kinds in stretches where every reading was usable, and ran the rules on each copy: 93 to 97 plants of each of six kinds, and 9 field-wide holds. Every gauge hold, dropout, part-day outage, zero-hours day and field-wide hold was caught, all but two by the rule meant for it. R13 caught 70 of 96 gauge shifts after an outage. Most of the ones it missed came with a change in choke or oil rate, where a real step can't be told from a gauge step, and the rest had too few steady days to compare. R10 caught 37 of 97 water spikes, all of them among the 44 that took the day's water past five times the well's usual, the line R10 acts on. About 40,000 untouched readings were checked for each kind, and across all seven kinds the rules flagged 6 of them by mistake. [docs/rules.md](docs/rules.md#planted-faults) has the details.

**Blind review.** Two AI agents, each briefed as a petroleum engineer and each running on a different language model, judged a sample of real readings, flagged and unflagged, without seeing the rules. They judged the rules whose findings need judgement: R2 at the wellhead, R3, R4, R5, R6, R9, R10 and R11. The other rules' findings follow from the data with certainty, such as a downhole pressure of zero, and weren't sampled. In the first round, of 200 readings, the agents found that R5 and two of R9's checks mostly flagged readings that were right, and drew attention to the injectors' choke pressure drop, zero on every day and labelled valid. The rules were changed in answer, and cold downhole readings while fluid was pumped into a shut-in well, as in the 2016 well kills, became a note. The changed rules were scored again on 177 fresh readings. Weighted by how often each judged rule fires, Agent A confirmed 72% of those rules' flags in the first round and 82% in the second, and Agent B 55% and 67%. Part of the rise comes from R5 becoming a note. Neither agent called any of the second round's 80 unflagged readings a fault. R3's held temperatures on steady flow are now the weakest point. The two agents agreed on data fault or not for 91% of the items both could decide, and no engineer has checked their labels yet. [docs/how-it-works.md](docs/how-it-works.md#blind-review) has both rounds, the changes and the limits of a review by agents.

**The crew's records.** Equinor's release also holds the daily drilling reports, written by the crew for every day a rig worked on a well. We read them only after the second review round was recorded in this repository's history, so the reading made from the production file was on record first. They confirm the rules at almost every point they reach: the 2016 well kills, when seawater was pumped down F-15 D and F-14 to stop them flowing before they were plugged for good; the downhole gauge cables cut after the kills; F-14's gauge coming into service in 2008; R9's flags on a morning of flow with no volume booked; and the day's context on every day of well work read in full, except one. They also showed that most of the zero wellhead pressures R2 had stopped flagging after the first round were no reading at all, so R2 flags them again. And they contradicted the rules in three places. Two are now caught by checks that read only the production file: a downhole reading on F-14 a month before its gauge was installed, as a few days of readings standing alone, and six weeks of wellhead pressure on F-14 after its Christmas tree, the valves and gauges on top of the well, was lifted off, as a pressure that stays flat for weeks. The strongest evidence came next. That flat check found four more flat runs that nobody had pointed it at, all after the wells were plugged, and the reports confirm three of them: there was nothing left to measure. The third contradiction, three hours of flow on F-1 C with none booked, leaves nothing in the production file to find. [docs/how-it-works.md](docs/how-it-works.md#the-crews-records) has the details.

**The events layer.** The optional events layer adds 12 well events from the reports, such as a tree lifted or a gauge cable cut, as a separate input with reasons of its own, and reports what that adds. The events cover 1,236 readings. The rules, reading only the production file, flag 1,215 of them, up from 848 before the reports were read. The reports prompted those changes, so the rise is no independent evidence; it shows how far the production file can go once it is clear what to look for. For the 276 of those readings the rules call suspect, the rules could see that something was wrong, and the crew's records say what: with the events, they become failed. The events also flag 21 more: 11 pressures in the first days after the tubing was pulled or a tree lifted, before a flat run is long enough to see; 9 of F-5's wellhead temperatures after its tree was lifted; and F-1 C's unbooked flow. [docs/how-it-works.md](docs/how-it-works.md#9-the-events-layer) has the comparison.

## Run it

Python 3.12 or later.

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m surveillance
pytest
```

`python -m surveillance` writes the labelled table to `output/trust.parquet`, one row per well, day and reading, and prints a count of readings by channel and trust.

`python -m surveillance.faults` plants faults in clean stretches of the data and scores the rules on them. It takes a few minutes and writes its results to `output/`.

`python -m surveillance.review page` writes the blind review page to `output/blind_review.html`, for the sample in `review/sample.csv`. `python -m surveillance.review score labels.csv [sample.csv]` scores labels saved from that page, or the agents' labels in `review/`, against the first sample or the one given. `python -m surveillance.agent_review` writes the batch files for the agents and collects their answers. It doesn't run the agents: they are given the batch files, and their replies are saved for it to collect.

`python -m surveillance.records` reads the drilling reports in `data/drilling_reports/` and counts them by the day's context. `python -m surveillance.events` builds the table with the well events in `events/well_events.csv` and without them, and prints what changes.

## Data and licence

The data is from the Volve field, made available by Equinor and the Volve licence partners under the [Equinor Open Data Licence](https://www.equinor.com/content/dam/statoil/documents/what-we-do/Equinor-HRS-Terms-and-conditions-for-licence-to-data-Volve.pdf). The files in `data/` are Equinor's, as published in the Volve data village, unchanged: `Volve production data.xlsx`, and in `drilling_reports/` the 466 daily drilling reports that fall within the wells' production records. They remain under that licence, as do the excerpts from the reports quoted in `events/` and `review/`.

The code is under the Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

The production dashboard built on the same data is at [ser-arthur/volve-field-data-analysis](https://github.com/ser-arthur/volve-field-data-analysis).
