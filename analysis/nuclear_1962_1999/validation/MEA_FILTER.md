# WP1: who speaks in the MEA Record? (4 November 2026)

## The problem

`extract.py` cut each year of the *Foreign Affairs Record* into 400-word chunks, without looking at who was speaking. The Record also reprints:
- visiting leaders' replies and banquet speeches;
- joint communiqués;
- conference texts.

So the "MEA voice" was not purely the Indian executive. Example: W0001 (1965), which talks of "aggressive provocations of imperialist forces", comes from the Czechoslovak Prime Minister's reply.

## What was done

`mea_items.py` splits every year from 1962 to 1999 at the Record's `Date :` item headers, giving 9,610 items. It then classifies each item by rules applied to the section header, the item title and the opening lines. No model is used.

| speaker_class | meaning | items |
| --- | --- | --- |
| indian_exec | PM, President, EAM, ministers, Indian delegates, the Official Spokesman, GoI press releases | 6,467 |
| joint | joint communiqués and statements; bilateral agreements and MoUs; the Six-Nation and Stockholm texts | 1,660 |
| foreign | visiting leaders' speeches and replies | 446 |
| multilateral_text | resolutions, final communiqués of conferences, treaty texts | 35 |
| other | tables of contents and front matter | 452 |
| unknown | no rule fired | 550 |

Each item also gets an audience: `multilateral` (UN, CD/ENDC/CCD, NAM, Commonwealth, IAEA), `domestic` (Parliament, the press in New Delhi, broadcasts), `bilateral` (visits, banquets, letters) or `unknown`.

The script then rebuilds `extract.py`'s MEA chunks with the same rule and the same pids. It maps every coded MEA passage (704, in `sample.csv` and `sample2.csv`) to the item holding the middle of its text. All 704 were located. 144 passages straddle two items; a variant that drops them is reported below. **Nothing was recoded.**

`mea_filter_series.py` reruns the weapons-and-security series, using the same gold codes, rule and bootstrap as `validated_series.py`, with the MEA restricted in several ways. The variant `all` reproduces `series_gap.csv` exactly.

## Composition of the relevant MEA passages (weapons and security)

| Era | Relevant | Indian exec | Joint | Foreign | Multilateral text | Other/unknown |
| --- | --- | --- | --- | --- | --- | --- |
| 1962–68 | 95 | 79 | 10 | 2 | 4 | 0 |
| 1969–79 | 84 | 62 | 18 | 4 | 0 | 0 |
| 1980–89 | 90 | 71 | 10 | 5 | 0 | 4 |
| 1990–93 | 61 | 57 | 3 | 0 | 1 | 0 |
| 1994–97 | 72 | 68 | 3 | 0 | 0 | 1 |
| 1998–99 | 68 | 59 | 5 | 1 | 3 | 0 |

In 1962–89, 17–26% of the relevant "MEA" passages are not the Indian executive speaking. Most of these are joint communiqués. After 1990 the share falls to 5–13%.

## Frame gap, MEA vs members (JSD, 90% bootstrap CI)

| Era | All MEA (as published) | Indian exec only | Indian exec, no straddling | Indian exec + joint |
| --- | --- | --- | --- | --- |
| 1962–68 | 0.33 (0.26–0.41) | 0.31 (0.25–0.40) | 0.31 (0.25–0.40) | 0.32 |
| 1969–79 | 0.36 (0.29–0.46) | 0.34 (0.28–0.45) | 0.35 (0.28–0.46) | 0.37 |
| 1980–89 | 0.17 (0.12–0.27) | 0.16 (0.11–0.26) | 0.17 (0.12–0.27) | 0.17 |
| 1990–93 | 0.26 (0.20–0.38) | 0.27 (0.21–0.38) | 0.24 (0.18–0.36) | 0.27 |
| 1994–97 | 0.06 (0.03–0.12) | 0.06 (0.03–0.12) | 0.05 (0.03–0.15) | 0.06 |
| 1998–99 | 0.08 (0.05–0.12) | 0.08 (0.05–0.12) | 0.09 (0.06–0.14) | 0.08 |

The stance gap for Indian exec only is 0.25, 0.31, 0.16, 0.29, 0.18 and 0.30 by era. Before filtering it was 0.25, 0.33, 0.16, 0.30, 0.20 and 0.31.

**Verdict: the headline survives the speaker filter.** The frame gap falls from 0.31 (1962–68) to 0.06 (1994–97), compared with 0.33 to 0.06 before. The non-Indian items shifted no era by more than 0.02.

## Numbers quoted in the paper that change

These are MEA, Indian executive only, weapons scope:
- Disarmament as a share of the MEA's frame uses: 60% in 1962–68 (paper: 64%), 32% in 1994–97 (paper: 33%).
- Disarmament stance: 67 of 79 passages in 1962–68 (85%; paper: 82 of 95, 86%), and 26 of 68 in 1994–97 (38%; paper: 29 of 72, 40%).
- Keep-the-option stance: 15 of 68 in 1994–97 (22%; paper: 21%).

## Audience: multilateral fora vs everything else (Indian exec only)

| Era | Multilateral: gap to members (n) | Domestic + bilateral: gap to members (n) |
| --- | --- | --- |
| 1962–68 | 0.34 (49) | 0.28 (30) |
| 1969–79 | 0.38 (45) | 0.32 (17) |
| 1980–89 | 0.41 (17) | 0.12 (54) |
| 1990–93 | 0.50 (9) | 0.28 (48) |
| 1994–97 | 0.06 (17) | 0.09 (51) |
| 1998–99 | 0.18 (22) | 0.05 (37) |

Read with care, since several cells have fewer than 30 passages. Still, two points stand out:
- In 1962–79 the executive's domestic and bilateral speech was almost as far from the House as its speech at Geneva and the UN. So the 1960s gap is not only a matter of audience.
- From the 1980s the multilateral voice stays further from the House than the rest of the executive's speech, except in 1994–97.

This supports the "two voices" reading. A gap-by-audience analysis on more passages, which would mean coding more MEA items, is the natural next step.

## Limits and the author check

- The rules are heuristic. `mea_items_check.csv` holds 100 items (seed 20261026, stratified by speaker_class among items that carry coded passages). The author should mark `author_speaker_ok` and `author_audience_ok` (1/0), with a note where a code is wrong. Target: misclassification ≤ 5% on speaker.
- Known weak spots:
  - titles that name both an Indian and a foreign leader (for example "Message conveyed by Mr. Nawaz Sharif ... to the Prime Minister of India"), which the Indian-first rule labels `indian_exec`;
  - 1990s press releases on foreign visits, which are counted as the GoI voice.
- Within an Indian item, the passage can still quote a foreign text (for example an Indian delegate citing a UN resolution). The item-level filter cannot see this.

## Files

- `mea_items.py`, `output/mea_items.csv`: all 9,610 items, with speaker_class, audience and rule_fired.
- `validation/mea_passage_items.csv`: the 704 coded MEA passages, each with its item.
- `mea_filter_series.py`, `validation/series_gap_mea_filter.csv`, `validation/series_mea_filter_profile.csv`.
- `validation/mea_items_check.csv`: the author's check sheet.

Reproduce:
```
python3 -I mea_items.py <corpus_root> output validation
python3 -I mea_filter_series.py validation
```
