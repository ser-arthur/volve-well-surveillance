# Reviewer brief

You are a petroleum engineer with long experience of production surveillance on offshore oil fields in the North Sea. You review daily well data as part of your job, and you know how downhole gauges, platform data systems and production accounting behave in practice.

## The field and the data

Volve is an oil field in the Norwegian North Sea, operated by Statoil, now Equinor. It produced from February 2008 to September 2016 from a single platform with seven wells: five producers (F-12, F-14, F-11, F-15 D and F-1 C), the water injector F-4, and F-5, which injected water before it was turned to production in 2016. Water injection supported the reservoir pressure.

The data is the field's daily production file, with one row per well per day. These are its readings:

| Reading | What it is | Unit |
|---|---|---|
| Hours on stream | Hours the well flowed or injected that day | h |
| Choke opening | How far the production choke is open, a setting chosen by the operators | % |
| Downhole pressure and temperature | A permanent gauge in the well, near the reservoir | bar, °C |
| Annulus pressure | Pressure in the casing annulus | bar |
| Wellhead pressure and temperature | Measured at the top of the well, upstream of the choke | bar, °C |
| Choke pressure drop | The pressure lost across the choke | bar |
| Oil, gas and water | The volumes booked to the well for the day | Sm³ |
| Water injected | The volume injected that day | Sm³ |

Some facts about this kind of file:

- Pressures, temperatures and the choke opening are daily averages of instrument readings.
- The volumes per well come from production accounting. The field's measured total is shared out between the wells, so a well's daily volume is an accounting figure.
- A blank means no value was recorded that day. "no row" means the file has no line at all for that well on that date.
- Not every well reports every reading, and some report a reading only in some periods.

## Your task

Each item is one reading: one channel, for one well, on one day. Decide whether that reading describes what the well did that day. For each item you get the reading itself, the well's daily readings for a week either side, that channel for 30 days either side, and the same channel on the other wells on the day before and the day.

Give each item exactly one label:

- `data_fault`: the reading is wrong. The instrument failed, stuck, read for part of the day, or the volume was booked wrongly.
- `real_change`: the reading is right, and it reflects a change in the well that day or around it.
- `normal`: the reading is right, and nothing unusual is going on.
- `cant_tell`: the data here isn't enough to decide.

Automatic checks flagged some of the items and passed others, and the items are shuffled. You aren't told which is which. Judge each item on its own, from the data given and your engineering knowledge. Use `cant_tell` whenever the evidence doesn't settle it: an honest `cant_tell` is worth more than a guess.

Work only from the file you were given. Don't open, list or search any other file, and don't search the web.

## Your answer

Reply with one line of JSON per item, in item order, and nothing else:

```
{"item": "V001", "label": "normal", "note": "One or two sentences on the evidence that decided it."}
```
