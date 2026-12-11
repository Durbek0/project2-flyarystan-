"""
generate_data.py  -  builds data_raw.csv for Project 2 (FlyArystan turnaround bottleneck)

WHAT THIS IS
    A SIMULATED flight log for 4 anonymised FlyArystan-type aircraft (A320/A320neo)
    flying the domestic network from the Almaty and Astana bases, 1 Jan - 31 Aug 2026.
    It is NOT a real FlyArystan record. It is "simulated on a real base":
      * real airport coordinates  -> OurAirports open data (reference/kz_airports_ourairports.csv)
      * real published numbers    -> on-time performance, turnaround interval, flights per day,
                                     seats, load factor, share of external delays, snowy-day normals
    Every anchor is listed in ANCHORS below with its source; full URLs are in sources.md.

HOW DELAYS ARE CREATED (mechanism, fixed before any hypothesis was tested)
    1. Each aircraft flies out-and-back pairs from its base, 6-8 legs per day.
    2. The scheduled ground time between two legs is 30-60 min (mostly 30-45 min).
    3. The real turnaround process needs ~27 min (normal, sd 3.5, clipped 21-40 min).
    4. A leg can get a "primary" (root-cause) delay: airport/ATC, passengers, weather/de-icing,
       technical, ground handling, crew. Probability is higher on snow days.
    5. A late arrival is passed to the next leg ONLY if it is bigger than the slack
       (scheduled ground time - actual process time). That is the "domino effect".
    The only tuned parameter is the monthly probability of a primary delay, set so the simulated
    monthly departure OTP matches the published FlyArystan OTP figures (see OTP_TARGET).

REPRODUCIBILITY
    python generate_data.py   -> writes data_raw.csv (same file every time, seeds fixed)

DIRT
    data_raw.csv is deliberately messy, the way a manual operations export usually is
    (mixed date formats, Russian/English names, duplicates, missing values, unit problems).
    The kinds and rates of dirt are listed in DIRT below and in the data note.
"""

import math
import calendar
import numpy as np
import pandas as pd

SEED = 2026
START, END = "2026-01-01", "2026-08-31"

# --------------------------------------------------------------------------------------
# REAL ANCHORS (see sources.md for full references)
# --------------------------------------------------------------------------------------
ANCHORS = {
    # BES.media 11 Sep 2026: OTP Jan-Aug 2026 = 81%, Jun-Aug 2026 = 84%, Jun-Jul 2026 = 83%
    # OTP = departed no later than 15 min after schedule.
    # Monthly split is OUR ASSUMPTION, constrained to reproduce the three published figures:
    #   Jun=Jul=83 (Jun-Jul 83), Aug=86 (Jun-Aug 84), Jan-May mean 79.2 (Jan-Aug 81).
    "OTP_TARGET": {1: 0.750, 2: 0.770, 3: 0.800, 4: 0.815, 5: 0.825, 6: 0.830, 7: 0.830, 8: 0.860},
    # Bizmedia 19 Dec 2025: interval between landing and next departure is 30-45 min;
    # one aircraft can fly up to 8 flights a day in peak season.
    "SCHED_GROUND_MIN": [30, 35, 40, 45, 50, 55, 60],
    "SCHED_GROUND_P":   [0.30, 0.25, 0.20, 0.15, 0.05, 0.03, 0.02],   # assumption: mostly 30-45
    "PAIRS_PER_DAY": {  # out-and-back pairs per aircraft per day (assumption; max 8 legs in peak)
        "winter": ([3, 4], [0.80, 0.20]),   # Jan-Apr
        "may":    ([3, 4], [0.55, 0.45]),
        "summer": ([3, 4], [0.30, 0.70]),   # Jun-Aug
    },
    # Wikipedia FlyArystan: A320-200 180 seats, A320neo 188 seats, fleet 15 + 13
    "SEATS": {"A320-200": 180, "A320-200N": 188},
    # BES.media (Air Astana Group 2025 results): load factor 85% and higher -> mean 0.86
    "LOAD_FACTOR_BETA": (17.2, 2.8),
    # Informburo 23 Dec 2025: ~68% of 2025 delays were not caused by the airline;
    # Bizmedia 19 Dec 2025: ~70% external. Cause mix below is tuned to give ~70% external.
    "CAUSE_MIX":      {"ATC_AIRPORT": 0.33, "PASSENGER": 0.27, "WEATHER": 0.07,
                       "TECHNICAL": 0.13, "GROUND_HANDLING": 0.12, "CREW": 0.08},
    "CAUSE_MIX_SNOW": {"ATC_AIRPORT": 0.25, "PASSENGER": 0.20, "WEATHER": 0.33,
                       "TECHNICAL": 0.09, "GROUND_HANDLING": 0.08, "CREW": 0.05},
    # Snowy days per month, climate normals 1991-2020 (Wikipedia climate tables, Pogoda.ru.net)
    "SNOWY_DAYS_ASTANA": {1: 25, 2: 23, 3: 19, 4: 6, 5: 1, 6: 0.1, 7: 0, 8: 0},
    "SNOWY_DAYS_ALMATY": {1: 11, 2: 13, 3: 8, 4: 2, 5: 0.2, 6: 0, 7: 0, 8: 0},
}

# Climate group per airport (assumption): north/centre use Astana normals, south use Almaty
# normals, west coast (Aktau, Atyrau) uses half of Almaty normals (milder winters, no snow table).
CLIMATE = {"NQZ": "N", "KGF": "N", "PWQ": "N", "UKK": "N", "AKX": "N", "URA": "N",
           "ALA": "S", "CIT": "S", "HSA": "S", "KZO": "S", "SCO": "W", "GUW": "W"}

# Modelled domestic route mix per base (assumption; routes reported in Kazakh media, weights ours)
ROUTES = {
    "ALA": {"NQZ": .26, "CIT": .11, "GUW": .09, "SCO": .09, "AKX": .06, "URA": .07,
            "KGF": .09, "KZO": .06, "UKK": .08, "PWQ": .09},
    "NQZ": {"ALA": .30, "CIT": .15, "HSA": .12, "SCO": .09, "GUW": .09, "AKX": .06,
            "KZO": .08, "UKK": .11},
}

# Sample of 4 anonymised aircraft lines (2 per main base, one of each type)
AIRCRAFT = [("AC01", "A320-200N", "ALA"), ("AC02", "A320-200", "ALA"),
            ("AC03", "A320-200N", "NQZ"), ("AC04", "A320-200", "NQZ")]

# Turnaround process time (assumption for an A320 LCC turn): normal(27, 3.5) clipped 21-40 min
PROC_MEAN, PROC_SD, PROC_MIN, PROC_MAX = 27.0, 3.5, 21.0, 40.0
SNOW_MULTIPLIER = 2.2            # primary-delay probability multiplier on a snow day at origin
CANCEL_P, CANCEL_P_SNOW = 0.004, 0.012   # per out-and-back pair

# --------------------------------------------------------------------------------------
airports = pd.read_csv("reference/kz_airports_ourairports.csv").set_index("iata_code")


def great_circle_km(a, b):
    la1, lo1 = math.radians(airports.at[a, "latitude_deg"]), math.radians(airports.at[a, "longitude_deg"])
    la2, lo2 = math.radians(airports.at[b, "latitude_deg"]), math.radians(airports.at[b, "longitude_deg"])
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(h))


def sched_block_min(a, b):
    """Scheduled block time: 25 min taxi/climb allowance + cruise at 800 km/h, rounded to 5 min."""
    return int(5 * round((25 + great_circle_km(a, b) / 800 * 60) / 5))


FLIGHT_NO = {}
for base, dests in ROUTES.items():
    for d in dests:
        for o, t in ((base, d), (d, base)):
            if (o, t) not in FLIGHT_NO:
                FLIGHT_NO[(o, t)] = f"FS{7001 + len(FLIGHT_NO):04d}"   # synthetic numbers


def snow_prob(airport, month):
    days = calendar.monthrange(2026, month)[1]
    g = CLIMATE[airport]
    if g == "N":
        return ANCHORS["SNOWY_DAYS_ASTANA"][month] / days
    base = ANCHORS["SNOWY_DAYS_ALMATY"][month] / days
    return base if g == "S" else base / 2


def draw_primary(rng, cause):
    if cause == "PASSENGER":        # offloading baggage takes up to ~20 min (Bizmedia)
        return rng.uniform(5, 22)
    med, s = {"ATC_AIRPORT": (15, .6), "WEATHER": (22, .7), "TECHNICAL": (40, .9),
              "GROUND_HANDLING": (14, .6), "CREW": (25, .7)}[cause]
    return float(rng.lognormal(math.log(med), s))


def simulate_month(month, p_primary):
    """Simulate all legs of all sample aircraft for one month. Deterministic given month."""
    rng = np.random.default_rng(SEED * 100 + month)
    days = pd.date_range(f"2026-{month:02d}-01", periods=calendar.monthrange(2026, month)[1])
    # daily snow flag per airport (shared by all aircraft that day)
    snow = {(ap, d): rng.random() < snow_prob(ap, month) for ap in CLIMATE for d in days}
    season = "winter" if month <= 4 else ("may" if month == 5 else "summer")
    pair_vals, pair_p = ANCHORS["PAIRS_PER_DAY"][season]
    rows = []
    for d in days:
        for ac, actype, base in AIRCRAFT:
            n_pairs = rng.choice(pair_vals, p=pair_p)
            t = d + pd.Timedelta(minutes=int(rng.choice(np.arange(360, 455, 5))))  # 06:00-07:30
            prev_arr = None                          # actual arrival of last OPERATED leg
            dests = list(ROUTES[base]); w = np.array(list(ROUTES[base].values())); w = w / w.sum()
            day_end = d + pd.Timedelta(hours=23, minutes=55)   # aircraft must be back before midnight
            for p in range(n_pairs):
                dest = rng.choice(dests, p=w)
                p_cnl = CANCEL_P_SNOW if (snow[(base, d)] or snow[(dest, d)]) else CANCEL_P
                cancelled = rng.random() < p_cnl
                if t + pd.Timedelta(minutes=sched_block_min(base, dest) * 2 + 60) > day_end:
                    break                                       # pair does not fit in the day
                for leg_i, (o, de) in enumerate(((base, dest), (dest, base))):
                    blk = sched_block_min(o, de)
                    s_dep, s_arr = t, t + pd.Timedelta(minutes=blk)
                    rec = dict(flight_date=d.date(), aircraft_id=ac, aircraft_type=actype,
                               flight_no=FLIGHT_NO[(o, de)], origin=o, destination=de,
                               sched_dep=s_dep, sched_arr=s_arr, sched_block=blk,
                               snow_at_origin=snow[(o, d)], seats=ANCHORS["SEATS"][actype])
                    if cancelled:
                        rec.update(status="CANCELLED", actual_dep=pd.NaT, actual_arr=pd.NaT,
                                   delay_code=None, passengers=np.nan)
                    else:
                        # 1) propagated (reactionary) part
                        if prev_arr is None:
                            propagated = 0.0
                        else:
                            proc = float(np.clip(rng.normal(PROC_MEAN, PROC_SD), PROC_MIN, PROC_MAX))
                            ready = prev_arr + pd.Timedelta(minutes=proc)
                            propagated = max(0.0, (ready - s_dep).total_seconds() / 60)
                        # 2) primary (root-cause) part. All random values are drawn on every leg
                        #    (common random numbers), so results change smoothly with p_primary.
                        is_snow = snow[(o, d)]
                        pr = min(0.95, p_primary * (SNOW_MULTIPLIER if is_snow else 1.0))
                        u = rng.random()
                        mix = ANCHORS["CAUSE_MIX_SNOW" if is_snow else "CAUSE_MIX"]
                        cause_draw = rng.choice(list(mix), p=list(mix.values()))
                        amount = draw_primary(rng, cause_draw)
                        primary, cause = (amount, cause_draw) if u < pr else (0.0, None)
                        jitter = float(np.clip(rng.normal(-1.0, 2.5), -6, 5))
                        dep_delay = max(-8.0, propagated + primary + jitter)
                        blk_dev = float(np.clip(rng.normal(-5, 6), -20, 30))  # schedule padding
                        a_dep = s_dep + pd.Timedelta(minutes=round(dep_delay))
                        a_arr = a_dep + pd.Timedelta(minutes=round(blk + blk_dev))
                        if dep_delay > 5:
                            code = "REACTIONARY" if propagated >= primary and propagated > 0 else (cause or "MISC")
                        else:
                            code = None
                        lf = rng.beta(*ANCHORS["LOAD_FACTOR_BETA"])
                        rec.update(status="OPERATED", actual_dep=a_dep, actual_arr=a_arr,
                                   delay_code=code, passengers=int(round(rec["seats"] * lf)))
                        prev_arr = a_arr
                    rows.append(rec)
                    # next leg scheduled after a planned ground time
                    t = s_arr + pd.Timedelta(minutes=int(rng.choice(ANCHORS["SCHED_GROUND_MIN"],
                                                                    p=ANCHORS["SCHED_GROUND_P"])))
    return pd.DataFrame(rows)


def month_otp(df):
    op = df[df.status == "OPERATED"]
    dd = (op.actual_dep - op.sched_dep).dt.total_seconds() / 60
    return (dd <= 15).mean()


def calibrate(month, target, lo=0.0, hi=0.6, iters=22):
    """Bisection on the primary-delay probability so simulated OTP matches the published target."""
    for _ in range(iters):
        mid = (lo + hi) / 2
        if month_otp(simulate_month(month, mid)) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# --------------------------------------------------------------------------------------
# DIRT: how a messy manual export looks (rates are documented in the data note)
# --------------------------------------------------------------------------------------
DIRT = {
    "date_ddmmyyyy": 0.06, "date_slash": 0.04, "city_name_instead_of_iata": 0.04,
    "aircraft_type_variant": 0.20, "status_variant": 0.10, "actual_dep_missing": 0.006,
    "actual_dep_wrong_day": 0.0015, "block_as_h_m": 0.03, "pax_missing_minus1": 0.02,
    "pax_impossible": 0.003, "snow_flag_variant": 0.03, "exact_duplicates": 0.015,
}
CITY_NAMES = {"ALA": ["Алматы", "Almaty"], "NQZ": ["Астана", "Astana", "Nur-Sultan"],
              "CIT": ["Шымкент", "Shymkent"], "HSA": ["Туркестан", "Turkistan"],
              "KZO": ["Кызылорда", "Kyzylorda"], "SCO": ["Актау", "Aktau"],
              "GUW": ["Атырау", "Atyrau"], "AKX": ["Актобе", "Aktobe"], "URA": ["Уральск", "Oral"],
              "KGF": ["Караганда", "Karaganda"], "UKK": ["Усть-Каменогорск", "Oskemen"],
              "PWQ": ["Павлодар", "Pavlodar"]}


def add_dirt(df, rng):
    df = df.copy()
    n = len(df)
    fmt = lambda d: d.strftime("%Y-%m-%d")
    dates = []
    for d in pd.to_datetime(df.flight_date):
        r = rng.random()
        if r < DIRT["date_ddmmyyyy"]:
            dates.append(d.strftime("%d.%m.%Y"))
        elif r < DIRT["date_ddmmyyyy"] + DIRT["date_slash"]:
            dates.append(d.strftime("%Y/%m/%d"))
        else:
            dates.append(fmt(d))
    df["flight_date"] = dates
    for col in ("origin", "destination"):
        m = rng.random(n) < DIRT["city_name_instead_of_iata"]
        df.loc[m, col] = [rng.choice(CITY_NAMES[c]) for c in df.loc[m, col]]
    variants = {"A320-200N": ["A320neo", "A320N", "a320-200n"], "A320-200": ["A320ceo", "A320", "a320-200"]}
    m = rng.random(n) < DIRT["aircraft_type_variant"]
    df.loc[m, "aircraft_type"] = [rng.choice(variants[t]) for t in df.loc[m, "aircraft_type"]]
    svar = {"OPERATED": ["operated", "Выполнен", "Operated"], "CANCELLED": ["cnl", "Отменён", "cancelled"]}
    m = rng.random(n) < DIRT["status_variant"]
    df.loc[m, "status"] = [rng.choice(svar[s]) for s in df.loc[m, "status"]]
    op = df.status.isin(["OPERATED"]) & df.actual_dep.notna()
    m = op & (rng.random(n) < DIRT["actual_dep_missing"])
    df.loc[m, "actual_dep"] = pd.NaT
    m = op & ~m & (rng.random(n) < DIRT["actual_dep_wrong_day"])
    df.loc[m, "actual_dep"] = df.loc[m, "actual_dep"] - pd.Timedelta(days=1)
    df["sched_block"] = df["sched_block"].astype(object)
    m = rng.random(n) < DIRT["block_as_h_m"]
    df.loc[m, "sched_block"] = [f"{int(b)//60}h{int(b)%60:02d}" for b in df.loc[m, "sched_block"]]
    df["passengers"] = df["passengers"].astype("Float64")
    has = df.passengers.notna()
    m = has & (rng.random(n) < DIRT["pax_missing_minus1"])
    df.loc[m, "passengers"] = -1
    m2 = has & ~m & (rng.random(n) < DIRT["pax_impossible"])
    df.loc[m2, "passengers"] = df.loc[m2, "seats"] + rng.integers(40, 90, m2.sum())
    df["snow_at_origin"] = np.where(df.snow_at_origin, "Y", "N").astype(object)
    m = rng.random(n) < DIRT["snow_flag_variant"]
    df.loc[m, "snow_at_origin"] = [rng.choice(["yes", "да"]) if v == "Y" else rng.choice(["no", "нет"])
                                   for v in df.loc[m, "snow_at_origin"]]
    for c in ("sched_dep", "sched_arr", "actual_dep", "actual_arr"):
        df[c] = df[c].dt.strftime("%Y-%m-%d %H:%M")
    df.insert(0, "record_id", np.arange(1, n + 1))
    dup = df.sample(frac=DIRT["exact_duplicates"], random_state=SEED)
    df = pd.concat([df, dup], ignore_index=True)
    return df.sample(frac=1, random_state=SEED).reset_index(drop=True)   # export is unsorted


if __name__ == "__main__":
    p_by_month, frames = {}, []
    for m, target in ANCHORS["OTP_TARGET"].items():
        p_by_month[m] = calibrate(m, target)
        sim = simulate_month(m, p_by_month[m])
        frames.append(sim)
        print(f"month {m}: p_primary={p_by_month[m]:.4f}  OTP={month_otp(sim):.3f} (target {target})  legs={len(sim)}")
    clean_truth = pd.concat(frames, ignore_index=True)
    raw = add_dirt(clean_truth, np.random.default_rng(SEED + 999))
    cols = ["record_id", "flight_date", "flight_no", "aircraft_id", "aircraft_type", "seats",
            "origin", "destination", "sched_dep", "sched_arr", "sched_block", "actual_dep",
            "actual_arr", "status", "delay_code", "passengers", "snow_at_origin"]
    raw[cols].to_csv("data_raw.csv", index=False, encoding="utf-8")
    pd.Series(p_by_month, name="p_primary").to_csv("reference/calibrated_p_primary.csv",
                                                     index_label="month")
    print("rows written:", len(raw))
