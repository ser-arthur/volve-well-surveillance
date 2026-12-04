# Volve Well Surveillance

Which of the Volve field's daily well readings can be trusted, and why.

Volve is an oil field in the Norwegian North Sea, operated by Statoil, now Equinor. It produced from February 2008 to September 2016, and in 2018 Equinor released its data to the public. The daily production file has a row per well per day for seven wells: hours on stream, downhole and wellhead pressures and temperatures, choke opening, and the oil, gas and water booked to each well.

An unusual number in that file has two possible explanations: the record is wrong, or the well changed. Both happen. F-12's downhole gauge failed in October 2010 and reported zero for the next six years. A gauge that worked for part of a day reports an average that counts the missing hours as zero. The tubing pressure drop is calculated from the downhole gauge, so after the failure it equals the wellhead pressure. And for much of the field's life, gas was booked to the wells by one field-wide ratio. Meanwhile the wells were shut in, restarted and choked back, and those real changes can look like faults.

This project gives every reading two labels: what the well was doing that day, and whether the reading can be used, with the reasons. Nothing is deleted, and real well events stay usable, so a later step can look for abnormal behaviour in readings it can trust. [docs/how-it-works.md](docs/how-it-works.md) explains the reasoning from start to finish.

**Status:** first version in progress. Rules R1 to R13 are built and tested, and scored against faults planted in clean stretches of the real data and two rounds of blind review by two AI agents: one before the rules were changed in answer to it, and one after, on fresh readings.

## The labels

**Context**, one per well and day:

| Context | Meaning |
|---|---|
| `flowing` | Produced for the whole day |
| `flowing_part` | Produced for part of the day |
| `injecting` | Injected water for the whole day |
| `injecting_part` | Injected water for part of the day |
| `shut_in` | Zero hours on stream and no volume |
| `before_start` | Rows from before the well's first volume |
| `empty_row` | A row with nothing recorded in it |
| `no_row` | A date the file leaves out |

**Trust**, one per reading:

| Trust | Meaning |
|---|---|
| `valid` | Passes every rule for its channel |
| `missing` | No value recorded |
| `not_fitted` | The well never reports this channel in its role, or a measured channel reads exactly zero on every day of the role |
| `failed` | The instrument gave no reading |
| `suspect` | The value may be wrong |
| `from_failed_input` | Calculated from a reading that failed or is suspect |
| `allocated` | A volume booked by a field-wide factor |

Every label other than `valid`, `missing` and `not_fitted` comes with the reasons that set it. Some valid readings carry a note, such as a reading taken before the well first produced. The rules and their evidence are in [docs/rules.md](docs/rules.md).

## How well the rules work

Faults of seven kinds were planted in clean stretches of the real data, 93 to 97 of six kinds and 9 field-wide holds, and the whole pipeline was run on each copy. Every gauge hold, dropout, part-day outage, zero-hours day and field-wide hold was caught, all but two by the rule meant for it. R13 caught 70 of 96 gauge shifts after an outage; the ones it missed came with a change in choke or oil rate, where a real step can't be told from a gauge step. R10 caught 37 of 97 water spikes, all of them among the 44 that took the day's water past five times the usual. Across about 40,000 clean readings checked per kind, the rules raised 6 false flags. The details are in [docs/rules.md](docs/rules.md#planted-faults).

A blind review then judged real readings, flagged and unflagged, without seeing the rules. Two AI agents, each briefed as a petroleum engineer and each running on a different language model, labelled every item independently, and in each round agreed on data fault or not for 91% of the items both decided. In the first round, of 200 readings, they found that R5 and two of R9's checks mostly flagged readings that were right, and drew attention to the injectors' choke pressure drop, zero on every day and labelled valid. The rules were changed in answer, with the 2016 well kills judged to be pumping, and scored again on 177 fresh readings. Weighted by how often each rule fires, the share of flags the agents confirm rose from 72% and 55% to 82% and 67%, and neither agent found a fault among the 80 unflagged readings. R3's held temperatures on steady flow are now the weakest point. [docs/how-it-works.md](docs/how-it-works.md#blind-review) has both rounds, the changes, the evidence on the kills and the limits of a review by agents.

## Run it

Python 3.12 or later.

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m surveillance
pytest
```

`python -m surveillance` writes the table to `output/trust.parquet`, one row per well, day and reading, and prints a count of readings by channel and trust.

`python -m surveillance.faults` plants faults in clean stretches of the data and scores the rules on them. It takes a few minutes and writes its results to `output/`.

`python -m surveillance.review page` writes the blind review page to `output/blind_review.html`, for the sample in `review/sample.csv`. `python -m surveillance.review score labels.csv [sample.csv]` scores labels saved from that page, or the agents' labels in `review/`, against the first sample or the one given. `python -m surveillance.agent_review` writes the agents' batches and collects their answers.

## Data and licence

The data is from the Volve field, made available by Equinor and the Volve licence partners under the [Equinor Open Data Licence](https://www.equinor.com/content/dam/statoil/documents/what-we-do/Equinor-HRS-Terms-and-conditions-for-licence-to-data-Volve.pdf). The file in `data/` remains under that licence.

The code is under the Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

The production dashboard built on the same data is at [ser-arthur/volve-field-data-analysis](https://github.com/ser-arthur/volve-field-data-analysis).
