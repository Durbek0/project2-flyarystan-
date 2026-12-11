# Where FlyArystan's delays get stuck: the aircraft turnaround

**Data Analytics Project 2, Task 2** · Individual B2B analytics case · Analysis period **1 January – 31 August 2026**

> ⚠️ **About the data.** The flight log in this repository is **simulated on a real base**: it is built from published FlyArystan
> figures (on-time performance, turnaround time, flights per aircraft, fleet, load factor, share of external delays), real climate
> normals and **real airport coordinates (OurAirports open data)**. **No row is a real FlyArystan flight.** The results show what
> these public figures imply and must be confirmed with the airline's own flight records. See [`data_note.pdf`](data_note.pdf).

## Results in one table

| | Pair 1: delay chain | Pair 2: turnaround buffer |
|---|---|---|
| H0 | Mean departure delay is the same after a late (>15 min) and an on-time inbound aircraft | Share of departures delayed >15 min is the same for tight (≤35 min) and buffered (≥40 min) turnarounds |
| Test | Welch two-sample t-test | Chi-square test of independence (2×2) |
| Groups (n) | late inbound 688 · on-time inbound 4,088 | tight 2,628 · buffered 2,148 |
| Result | **40.3 vs 5.1 min**, gap +35.2 min (95% CI 31.4–38.9) | **23.1% vs 17.4%** delayed, gap +5.7 pp (95% CI 3.4–8.0) |
| Statistic | t = 18.50, df = 719, p < 0.001 | χ²(1) = 23.71, p < 0.001 |
| Effect size | Hedges g = 1.40 (large) | Cramér's V = 0.070 (small overall); after a late inbound: 83% vs 55% |
| Decision | **H0 rejected** | **H0 rejected** |

**One-page memo for managers:** [`memo.pdf`](memo.pdf) · **Full analysis:** [`analysis.ipynb`](analysis.ipynb)

---

## 1. Company and why this case was chosen

**FlyArystan** is Kazakhstan's low-cost airline (part of Air Astana Group): 28 Airbus A320-family aircraft, about 4.5 million passengers in 2025
(roughly 29% of all passengers of Kazakh airlines) [S9, S10, S12].

| Candidate case (from the brief) | Public evidence | Can the bottleneck be measured? | Decision |
|---|---|---|---|
| **FlyArystan: turnaround and delay chains** | Strong: OTP figures by period, two regulator fines, the airline's own explanation of 30-min turns and the "domino effect", fleet and engine reports | Yes: flight-level process with a clear target (minutes late, late yes/no) | **Selected** |
| Almaty Airport: passport-control queues | Mostly 2023 complaints; the new terminal opened in 2024, so the problem may be smaller today (the brief itself warns about this) | Yes, but the evidence is getting old | Not selected |
| Kaspi.kz: seller delivery tariffs | Good (tariff change from 1 Jan 2026) | Seller margins are private, so profit per order would be mostly assumed | Not selected |
| Kazatomprom: sulphuric acid supply | Strong (company statements) | Only quarterly totals are public; mine-level data would be almost fully invented | Not selected |
| Kazakhtelecom / Tele2: fraud screening | Medium | Call-level fraud labels are not public; a screening problem is less of a flow bottleneck | Not selected |

The comparison of the other cases uses the public anchors given in the brief plus a quick check. FlyArystan was the only case where **the company itself
describes the bottleneck step**, numbers are published for the outcome (OTP), and the process can be rebuilt flight by flight.

## 2. Business problem (what hurts), with evidence

* **About 1 flight in 5 still leaves more than 15 minutes late.** OTP was 81% in Jan–Aug 2026 (76% a year earlier), 84% in Jun–Aug 2026 (73% a year earlier) [S1, S2]. OTP = share of flights that departed no more than 15 minutes after schedule.
* **Long delays bring fines.** The Civil Aviation Committee fined FlyArystan **1,000 MRP = 3,692,000 ₸** (Part 2, Article 567 of the Administrative Code) after a long Almaty–Astana delay where passengers got no hotel or transfer [S5, S6], and fined it again after an Almaty–Karaganda delay on 11 July 2024 [S7].
* **Passengers complain publicly**, e.g. about a flight moved by more than 18 hours and a missed connection [S8].

**What we want to find:** on which step of the aircraft's day delays are created and passed on, and whether the **planned turnaround time** changes how
often a departure is late, measured as minutes of departure delay and the share of departures >15 min late, Jan–Aug 2026.

## 3. Process map and the bottleneck

![Process map](figures/fig0_process_map.png)

```mermaid
flowchart LR
  A[Leg 1: first flight of the day] --> T1[TURNAROUND 30-45 min]
  T1 --> B[Leg 2] --> T2[TURNAROUND] --> C[Legs 3 ... 8] --> D[Last arrival at base]
  T1 -. late arrival larger than slack is passed on .-> T2
  style T1 fill:#fff1ea,stroke:#f47230
  style T2 fill:#fff1ea,stroke:#f47230
```

**Bottleneck = the turnaround between two legs, when the inbound aircraft is late and the planned ground time leaves little slack.**
FlyArystan plans 30–45 minutes between landing and the next departure and flies up to 8 flights per aircraft per day in peak season [S4]; its ground-operations
director explains that, because aircraft fly back-to-back with minimum 30-minute intervals, one late departure can start a "domino effect" through the
rest of the day [S3]. In the data:

* the share of late departures rises from **11%** on the first flight of the day to **24%** on the 6th ([figure](figures/fig3_delay_by_leg.png));
* **46%** of all delay minutes are *reactionary* (caused by a late inbound aircraft), more than any root cause ([figure](figures/fig4_delay_minutes_by_cause.png)).

## 4. Possible reasons (3–4, not overlapping)

| # | Reason | Handled by |
|---|---|---|
| R1 | **Delay propagation:** the inbound aircraft is late and the turn cannot absorb it (most likely: the airline names it) | **Pair 1** |
| R2 | **Schedule design:** planned ground time is too tight, so there is no slack | **Pair 2** |
| R3 | **Slow turnaround process:** de-icing queues on snow days, ground handling, late passengers/baggage [S3, S4] | Control variable (snow) in the robustness check |
| R4 | **No recovery capacity:** no spare aircraft because of engine groundings, so a late aircraft cannot be swapped | Not testable with this data → bonus section |

## 5. Research questions and hypotheses (pre-registered)

Both tests use legs 2+ of an aircraft's day (operated flights with an inbound aircraft), α = 0.05, two-sided. Hypotheses were written **before** the tests were run and were not changed afterwards.

| | RQ1: Does a late inbound make the next departure later? | RQ2: Are tight turnarounds delayed more often? |
|---|---|---|
| Grouping variable | `inbound_status`: late (>15 min) vs on time (≤15 min) | `turnaround_group`: tight (≤35 min) vs buffered (≥40 min) |
| Target variable | `dep_delay_min` (minutes) | `delayed_15` (1 = left >15 min late) |
| H0 | Mean departure delay is the same in both groups | Share of delayed departures is the same in both groups |
| H1 | Mean departure delay differs | Share of delayed departures differs |
| Test and why | Welch t-test: compares two means; Levene's test shows unequal variances (p < 0.001), so the equal-variance t-test is not used; n is large, so the mean is approximately normal despite skew. Checked with Mann–Whitney U and without extreme delays | Chi-square test of independence: compares two shares (yes/no); all expected counts ≥ 5 (smallest 442) |

## 6. Data: sources, method and description

**Type:** combined. **Real:** airport coordinates (OurAirports file, downloaded 11 Dec 2026) → great-circle distances and block times; published FlyArystan
figures and climate normals used as anchors. **Simulated:** each flight, its times, delay, cause and passengers (`generate_data.py`, seed 2026).

| Real number used | Source |
|---|---|
| OTP 81% (Jan–Aug 2026), 84% (Jun–Aug), 83% (Jun–Jul); D15 definition → monthly OTP targets | S1 |
| 30–45 min planned ground time; up to 8 flights per aircraft per day; ~70% external delays; offload ≤20 min | S4 |
| 30-min turns, domino effect, de-icing queues; ~68% of delays not caused by the airline | S3 |
| Fleet 15 A320 (180 seats) + 13 A320neo (188 seats) | S9, S10 |
| Load factor 85%+ → mean 0.86 | S11 |
| Snowy days per month, 1991–2020 normals (Astana, Almaty) | S13, S14 |
| Coordinates of 12 Kazakh airports (**real data file**) | S15 |

**How delays are generated:** each aircraft flies 3–4 out-and-back pairs per day from Almaty or Astana (≤8 legs, home before 23:55). Planned ground time
30–60 min (mostly 30–45). The actual turnaround takes Normal(27, 3.5) minutes. A leg may get a root-cause delay (airport/ATC, passengers, weather, technical,
ground handling, crew; probability ×2.2 on snow days). A late arrival passes to the next leg **only beyond the slack** (planned ground time − actual turnaround).
**Only one parameter was tuned**, the monthly root-cause probability, so the simulated OTP matches the published numbers:

| Period | Published OTP | Simulated OTP |
|---|---|---|
| Jan-Aug 2026 | 81% | 81.1% |
| Jun-Aug 2026 | 84% | 84.1% |
| Jun-Jul 2026 | 83% | 83.0% |

Check against a number that was **not** tuned: 70% of root-cause delays are external (published ~68–70% [S3, S4]).

**Dataset:** `data_raw.csv` 5,879 rows × 17 columns (messy on purpose: duplicates, 3 date formats, Russian/English names, unit problems, missing codes).
`data_clean.csv` **5,792 rows × 33 columns** (5,748 operated, 44 cancelled flights). Column types: numeric
(e.g. `dep_delay_min`, `sched_ground_min`, `distance_km`, `passengers`), categorical (e.g. `inbound_status`, `turnaround_group`, `origin`, `aircraft_type`),
date/time (`flight_date`, `sched_dep`, `actual_dep`), targets `dep_delay_min` and `delayed_15`. No names, phone numbers, IIN or addresses; aircraft are anonymised.

**Cleaning (raw → clean, in `analysis.ipynb`):**

| Step | Rows affected | Check / decision |
|---|---|---|
| C1 exact duplicates removed | 87 |  |
| C2 dates converted from non-ISO formats | 592 | all agree with sched_dep |
| C3 city names mapped to IATA codes | 481 | all codes found in OurAirports |
| C4 aircraft type spellings unified | 1188 | A320neo=188 seats, A320ceo=180 |
| C5 status labels unified | 592 |  |
| C6 block time converted from h:mm to minutes | 170 | matches sched_arr - sched_dep |
| C7a actual_dep moved +1 day (typing error) | 10 | delay was about -1,440 min |
| C7b actual_dep imputed from actual_arr | 26 | median block deviation = -5 min |
| C8 passengers -1 code -> missing | 125 |  |
| C8 passengers above seat count -> missing | 12 | physically impossible |
| C9 snow flag unified to True/False | 153 |  |
| C11 long delays checked (kept) | 294 | real-type events; robustness test without them |

## 7. Statistical methods

* Descriptive statistics, OTP by month and by leg of day, delay minutes by cause.
* **Pair 1:** Welch t-test, 95% CI of the mean difference, Hedges g; robustness: Mann–Whitney U, and the t-test without delays above Q3 + 3·IQR.
* **Pair 2:** Pearson chi-square (also with Yates correction), risk difference with 95% CI, odds ratio, Cramér's V.
* **Robustness check (not a new hypothesis):** logistic regression of `delayed_15` on late inbound, tight turn, snow, month, base and aircraft type.
* **What-if scenario (model-based):** the same simulation with no turnaround shorter than 40 minutes.

## 8. Results

![Pair 1](figures/fig5_h1_delay_chain.png)

**Pair 1, H0 rejected.** After a late inbound, the next flight leaves on average **40.3 min** late, compared with **5.1 min**
after an on-time inbound: a gap of **35.2 min (95% CI 31.4–38.9)**, Welch t = 18.50, p < 0.001,
Hedges g = 1.40. 71% of these flights leave >15 min late vs 12%.
Mann–Whitney U (p < 0.001, rank-biserial r = 0.77) and the test without extreme delays (p < 0.001) give the same decision.

![Pair 2](figures/fig6_h2_turnaround_buffer.png)

**Pair 2, H0 rejected.** 23.1% of tight turnarounds vs 17.4% of buffered turnarounds leave >15 min late:
**+5.7 pp (95% CI 3.4–8.0)**, χ²(1) = 23.71, p < 0.001, odds ratio 1.43.
**Statistical vs practical importance:** the overall effect is small (Cramér's V = 0.070), because most inbound aircraft are on time and then
the buffer hardly matters (13% vs 11%). **After a late inbound the buffer
matters a lot: 83% vs 55% delayed.**

**Robustness:** holding month, snow, base and aircraft type constant, the odds of a >15-min delay are ×18.3 after a late inbound
(95% CI 15.0–22.2) and ×1.59 for a tight turn (95% CI 1.34–1.89).

**What-if (model estimate, not an observation):** with no turn shorter than 40 min, OTP rises from 81.1% to 82.4% and
reactionary delays fall from 646 to 462 (−28%),
but 2.2% of flights no longer fit in the day. A blanket buffer is expensive, which is why the advice is targeted.

## 9. Business recommendations (Goldratt's 5 steps)

| Step | What FlyArystan should do |
|---|---|
| 1. Identify | The constraint is the turnaround after a late inbound (Pairs 1 and 2). Track it daily: reactionary delay minutes per base. |
| 2. Exploit (no cost) | When an inbound is >15 min late, run a **priority turn**: fast-turn team ready at the gate, early boarding call, swap-or-wait decision within 10 minutes of landing. Protect the first wave of the morning. |
| 3. Subordinate | Plan ground time **by risk, not by a fixed 30 min**: 40+ min only where the inbound is often late (later legs of the day, snow days, routes with a record of late arrivals); keep 30-min turns where inbounds are reliable. |
| 4. Elevate (invest) | In winter and summer peaks keep a **spare aircraft** at Almaty/Astana and add de-icing/ground capacity at the bases. |
| 5. Repeat | After the fix, the next constraint is likely aircraft availability (R4, see bonus). |
| Prove it | 4-week **A/B pilot**: 40-min turns on half of the risky rotations. H0: "the share of delayed departures is the same in both groups". |

## 10. Bonus candidate: a second bottleneck not listed in the brief

**Spare-aircraft availability caused by Pratt & Whitney GTF engine removals.** The brief lists turnaround and delay chains for FlyArystan; the engine
problem behind its aircraft availability is not in the brief. Evidence:

* Air Astana Group (FlyArystan's parent) had **22 unscheduled PW1100G engine removals in 2025**, which grounded **up to 13 aircraft in Q3 2025**, the peak season [S16];
* Q3 2025 capacity and profit were hit by these removals [S18]; the group grounds neo aircraft in the low season to save engine life and leased 4 extra A320s that went to FlyArystan [S17];
* FlyArystan flies 13 A320neo aircraft; group groundings fell by ~60% year-on-year in 2026 [S10], the same year summer OTP rose from 73% to 84% [S1].

That timing fits the idea that fewer spare aircraft make delays harder to recover, but two time points are not a test. **This repo does not claim it as
proven.** The next hypothesis pair, for real data, would be *H0: the share of delayed departures is the same on days with and without a spare aircraft
at the base*.

## 11. Limitations and bias check

* **Missing from the data:** international flights, the Aktau base, crew duty limits, aircraft swaps and other recovery decisions, real daily weather.
* **Period:** Jan–Aug 2026 only, a period of improving OTP; autumn is not covered.
* **Direction of bias:** with no recovery tools, the model may **overstate** how far delays travel; without international legs and slot limits it may **understate** other causes. 4 of 28 aircraft are modelled.
* **Because the data is simulated**, the tests show what the published figures plus the turnaround mechanism imply. They must be repeated on FlyArystan's real flight log before decisions are made.

## 12. Repository files

| File | What it is |
|---|---|
| `README.md` | This page |
| `memo.pdf` | One-page business memo: Problem → Bottleneck → H1 → H0 → Result → Advice |
| `data_note.pdf` | One-page data note: sources, method, columns, missing values, bias check, what not to use it for |
| `analysis.ipynb` | Executed notebook: loading, cleaning (raw → clean), EDA, both hypothesis tests, robustness, what-if |
| `data_raw.csv` | Raw (messy) simulated export |
| `data_clean.csv` | Final clean dataset used for all tests |
| `data_dictionary.csv` | Every column of both files: meaning, type, unit, allowed range, observed range, missing-value code |
| `generate_data.py` | Builds `data_raw.csv` from the real anchors (seed 2026) |
| `sources.md` | All sources with URLs, dates and what each supports; facts vs assumptions vs simulation |
| `requirements.txt` | Python packages |
| `figures/` | All charts (PNG) and the process map |
| `reference/` | Real airport file (OurAirports), calibrated parameters, cleaning log, results (JSON) |

## 13. How to reproduce

```bash
pip install -r requirements.txt
python generate_data.py                       # rebuilds data_raw.csv (identical file, seed 2026)
jupyter nbconvert --to notebook --execute analysis.ipynb --output analysis.ipynb   # cleaning + tests, writes data_clean.csv and figures
```

## 14. Data dictionary (`data_clean.csv`)

| Column | Meaning | Type | Unit | Allowed range / categories | Observed range | Missing-value code |
|---|---|---|---|---|---|---|
| `flight_id` | Unique ID of the flight record (raw record_id) | integer (ID) | – | unique positive integer | 1 to 5792 | never missing |
| `flight_date` | Operating day of the aircraft (local time, UTC+5) | date | YYYY-MM-DD | 2026-01-01 to 2026-08-31 | 2026-01-01 to 2026-08-31 | never missing |
| `month` | Month number of flight_date | integer | month | 1 to 8 | 1 to 8 | never missing |
| `weekday` | Day of the week | categorical | – | Monday … Sunday | Friday / Monday / Saturday / Sunday / Thursday / Tuesday / Wednesday | never missing |
| `flight_no` | Flight number (synthetic numbers, one per direction of a route) | categorical | – | FS7001 to FS7034 | 34 values, e.g. FS7001, FS7002, FS7003 | never missing |
| `aircraft_id` | Anonymised aircraft (no real registrations) | categorical | – | AC01, AC02, AC03, AC04 | AC01 / AC02 / AC03 / AC04 | never missing |
| `aircraft_type` | Aircraft model | categorical | – | A320neo, A320ceo | A320ceo / A320neo | never missing |
| `seats` | Seats on board (type standard) | integer | seats | 180 (A320ceo) or 188 (A320neo) | 180 to 188 | never missing |
| `base` | Home base of the aircraft | categorical | IATA code | ALA (Almaty), NQZ (Astana) | ALA / NQZ | never missing |
| `origin` | Departure airport | categorical | IATA code | 12 Kazakh airports in reference file | 12 values, e.g. AKX, ALA, CIT | never missing |
| `destination` | Arrival airport | categorical | IATA code | 12 Kazakh airports in reference file | 12 values, e.g. AKX, ALA, CIT | never missing |
| `route` | origin-destination | categorical | – | e.g. ALA-NQZ (34 directed routes) | 34 values, e.g. AKX-ALA, AKX-NQZ, ALA-AKX | never missing |
| `distance_km` | Great-circle distance from real airport coordinates (OurAirports) | integer | km | 500 to 2,500 | 626 to 2097 | never missing |
| `leg_of_day` | Position of the flight in the aircraft's day (1 = first) | integer | leg | 1 to 8 | 1 to 8 | never missing |
| `sched_dep` | Scheduled departure | datetime | local time | within flight_date, 06:00–23:55 | 2026-01-01 06:15 to 2026-08-31 20:05 | never missing |
| `sched_arr` | Scheduled arrival | datetime | local time | after sched_dep, before 23:55 | 2026-01-01 07:55 to 2026-08-31 21:25 | never missing |
| `sched_block_min` | Scheduled block time (gate to gate) | integer | minutes | 50 to 240 | 70 to 180 | never missing |
| `actual_dep` | Actual departure (off-block) | datetime | local time | sched_dep −30 min to +10 h | 2026-01-01 06:15 to 2026-08-31 20:33 | blank = cancelled flight |
| `actual_arr` | Actual arrival (on-block) | datetime | local time | after actual_dep | 2026-01-01 07:49 to 2026-08-31 21:36 | blank = cancelled flight |
| `dep_imputed` | True if actual_dep was missing in raw and was imputed (cleaning step C7b) | boolean | – | True / False | True / False | never missing |
| `status` | Flight status | categorical | – | OPERATED, CANCELLED | CANCELLED / OPERATED | never missing |
| `dep_delay_min` | TARGET (Pair 1). Departure delay = actual_dep − sched_dep; negative = early | numeric | minutes | −30 to 600 | -14 to 413 | blank = cancelled flight |
| `arr_delay_min` | Arrival delay = actual_arr − sched_arr | numeric | minutes | −60 to 600 | -25 to 406 | blank = cancelled flight |
| `delayed_15` | TARGET (Pair 2). 1 = departed more than 15 min late (OTP definition), 0 = on time | binary | 0/1 | 0 or 1 | 0 to 1 | blank = cancelled flight |
| `delay_code` | Main reason for a delay of more than 5 min. REACTIONARY = late inbound aircraft | categorical | – | REACTIONARY, ATC_AIRPORT, PASSENGER, WEATHER, TECHNICAL, GROUND_HANDLING, CREW | ATC_AIRPORT / CREW / GROUND_HANDLING / PASSENGER / REACTIONARY / TECHNICAL / WEATHER | blank = left ≤5 min late, or cancelled |
| `sched_ground_min` | Planned turnaround: sched_dep − scheduled arrival of the inbound (previous operated) leg | numeric | minutes | ≥ 30 | 30 to 400 | blank = first leg of the day, or cancelled |
| `turnaround_group` | GROUP (Pair 2). Planned turnaround class | categorical | – | first of day / tight (<=35 min) / buffered (>=40 min) | buffered (>=40 min) / first of day / tight (<=35 min) | blank = cancelled flight |
| `inbound_arr_delay_min` | Arrival delay of the inbound (previous operated) leg of the same aircraft | numeric | minutes | −60 to 600 | -25 to 406 | blank = first leg of the day, or cancelled |
| `inbound_status` | GROUP (Pair 1). Was the inbound aircraft late? | categorical | – | first of day / late (>15 min) / on time (<=15 min) | first of day / late (>15 min) / on time (<=15 min) | blank = cancelled flight |
| `snow_at_origin` | Snow day at the departure airport (simulated from real snowy-day normals) | boolean | – | True / False | True / False | never missing |
| `passengers` | Passengers on board | integer | passengers | 0 to seats | 85 to 187 | blank = unknown (raw −1 or impossible value) or cancelled |
| `load_factor` | passengers / seats | numeric | share | 0 to 1 | 0.472 to 0.995 | blank when passengers is blank |
| `dep_hour` | Hour of scheduled departure | integer | hour | 0 to 23 | 6 to 22 | never missing |

The raw-file columns are described in [`data_dictionary.csv`](data_dictionary.csv) (`file = data_raw.csv`).

## Sources

Main sources (full list with titles, dates and URLs in [`sources.md`](sources.md); accessed 11 Dec 2026):
S1 BES.media (11 Sep 2026), FlyArystan OTP · S3 Informburo.kz (23 Dec 2025), interview with FlyArystan's ground-services director · S4 Bizmedia.kz (19 Dec 2025),
what makes an on-time departure · S5 BES.media (9 Aug 2024) and S6 Kazpravda.kz, Civil Aviation Committee fine · S7 BES.media (24 Jul 2024), second fine ·
S10 ch-aviation (10 Aug 2026), fleet and groundings · S15 OurAirports open data · S16 CAPA (6 Aug 2026), engine removals.
