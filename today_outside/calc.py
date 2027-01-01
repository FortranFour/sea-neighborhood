"""What Today Outside works out, without Home Assistant: times are Unix seconds, heights feet.

Made with Claude (Anthropic) for the SEA Neighborhood page.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, timedelta
from functools import lru_cache
import math
import re
from typing import Any

FOOT = 3.28084
QUARTER = 900
HOUR = 3600
DAY = 86400

# ---- The walk along the beach, past the points south of the Mushroom House --------------------
#
# A hiking guide calls it easiest at a tide of 0 ft or less at Scripps Pier, and possible up to
# about 2 ft with wet feet. Those are the heights of the sea here, and big waves add to them.
# To tune it: raise a limit if it says "blocked" when people get through, lower it if not.
LIKELY_FT = 0.5
MAYBE_FT = 2.0
WAVES_FT = 5.0
# Waves of a usual day, 3 ft every 12 s, are in the guide's limits already.
USUAL = (0.9, 12.0)
SLOPE = 0.04


def runup(height: float, period: float) -> float:
    """How far up waves run on a beach, in meters (Stockdon and others, 2006)."""
    reach = math.sqrt(height * 1.56 * period * period)
    return 1.1 * (0.35 * SLOPE * reach + 0.5 * reach * math.sqrt(0.563 * SLOPE**2 + 0.004))


def _at(values: list[float], x: float) -> float | None:
    if not 0 <= x <= len(values) - 1:
        return None
    i = min(len(values) - 2, int(x))
    return values[i] + (x - i) * (values[i + 1] - values[i])


class Sea:
    """The sea level and the waves on the way, from what Earth & Universe has."""

    def __init__(self, tide: dict[str, Any], waves: dict[str, Any] | None) -> None:
        self.tide = tide
        self.waves = waves
        spots = (waves or {}).get("spots") or []
        ends = [s["site"] for s in spots if s.get("name") in ("Scripps Pier", "Sumner Canyon")]
        self.way = [s for s in spots if len(ends) == 2 and min(ends) <= s["site"] <= max(ends)]

    def level(self, when: float) -> float | None:
        """Feet above the datum of the tide tables, with NOAA's forecast of what is on top of the tide."""
        height = _at(self.tide["heights"], (when - self.tide["start"]) / self.tide["step"])
        if height is None:
            return None
        if surge := self.tide.get("surge"):
            x = min(max(0.0, (when - surge["start"]) / surge["step"]), len(surge["above"]) - 1.0)
            height += _at(surge["above"], x) or 0.0
        return height * FOOT

    def tide_alone(self, when: float) -> float | None:
        """Meters, by the tables."""
        return _at(self.tide["heights"], (when - self.tide["start"]) / self.tide["step"])

    def wave(self, when: float) -> tuple[float, float] | None:
        """The highest waves between the canyon and the pier: meters, seconds."""
        if not self.way:
            return None
        x = (when - self.waves["start"]) / self.waves["step"]
        found = [(_at(s["height"], x), _at(s["period"], x)) for s in self.way]
        return max((h / 100, p) for h, p in found) if all(h is not None and p for h, p in found) else None

    def walk(self, when: float) -> int | None:
        """2 likely open, 1 maybe, 0 blocked, None unknown."""
        level, wave = self.level(when), self.wave(when)
        if level is None or wave is None:
            return None
        if wave[0] * FOOT > WAVES_FT:
            return 0
        level += (runup(*wave) - runup(*USUAL)) * FOOT
        return 2 if level <= LIKELY_FT else 1 if level <= MAYBE_FT else 0


def spans(values: list[int | None], start: float, least: int) -> list[list[float]]:
    """From when to when the walk is at least this open, for half an hour or more."""
    out: list[list[float]] = []
    for i, value in enumerate(values):
        if value is None or value < least:
            continue
        begin = start + i * QUARTER
        if out and out[-1][1] == begin:
            out[-1][1] = begin + QUARTER
        else:
            out.append([begin, begin + QUARTER])
    return [s for s in out if s[1] - s[0] >= 2 * QUARTER]


def walk_day(sea: Sea, rise: float, down: float, closed: list[Alert] | None = None) -> dict[str, Any] | None:
    """One day by quarters of an hour, from the hour of sunrise to that of sunset. Blocked during an alert."""
    start, end = rise // HOUR * HOUR, math.ceil(down / HOUR) * HOUR
    steps = [start + i * QUARTER for i in range(round((end - start) / QUARTER))]
    values = [sea.walk(t + QUARTER / 2) if rise - QUARTER <= t < down else 0 for t in steps]
    if any(v is None for v in values):
        return None
    values = [0 if covered(closed or [], t, t + QUARTER) else v for t, v in zip(steps, values)]
    return {"start": start, "open": "".join(map(str, values)), "likely": spans(values, start, 2), "maybe": spans(values, start, 1)}


# ---- Weather alerts ----------------------------------------------------------------------------
#
# Those of the National Weather Service that keep people in, and those that keep them off the walk.
# Left out on purpose: coastal flood advisories, which come with the highest tides of the year and so
# with the lowest, and beach hazard statements. The walk's own estimate has the tide and the waves.
STAY_IN = re.compile(r"Tornado|Thunderstorm|Flash Flood|Flood Warning|Tsunami|Hurricane|Tropical Storm|High Wind|Wind Advisory|Extreme (Heat|Wind)|Excessive Heat Warning|Evacuation|Shelter", re.I)
OFF_BEACH = re.compile(r"Tornado|Thunderstorm|Flash Flood|Flood Warning|Tsunami|Hurricane|Tropical Storm|High Surf|Extreme Wind|Evacuation|Shelter", re.I)

Alert = tuple[str, float, float]


def read_alerts(features: Any, which: re.Pattern[str]) -> list[Alert]:
    """Name, start and end of the alerts of a kind, without those that were cancelled."""
    out = []
    for one in features if isinstance(features, list) else []:
        facts = one.get("properties") if isinstance(one, dict) else None
        if not isinstance(facts, dict) or facts.get("messageType") == "Cancel" or facts.get("status", "Actual") != "Actual":
            continue
        name = str(facts.get("event") or "")
        if not which.search(name):
            continue
        try:
            start = datetime.fromisoformat(facts.get("onset") or facts.get("effective")).timestamp()
            end = datetime.fromisoformat(facts.get("ends") or facts.get("expires")).timestamp()
        except (TypeError, ValueError):
            continue
        short = name.replace("Severe ", "")
        out.append((short[:1].upper() + short[1:].lower(), start, end))
    return sorted(set(out), key=lambda a: a[1:])


def covered(alerts: list[Alert], start: float, end: float) -> bool:
    """Whether an alert is on at any time between two."""
    return any(a < end and b > start for _, a, b in alerts)


def names(alerts: list[Alert], start: float, end: float) -> str:
    """The two most pressing alerts between two times, as the order of the list above has them."""
    order = ("tornado", "tsunami", "evacuation", "shelter", "thunderstorm", "flash", "hurricane", "tropical", "extreme", "high wind", "flood")
    found = {n: next((i for i, w in enumerate(order) if w in n.lower()), 99) for n, a, b in alerts if a < end and b > start}
    two = sorted(found, key=found.get)[:2]
    return ", ".join(n if i == 0 else n[:1].lower() + n[1:] for i, n in enumerate(two))


# ---- Gliders at Torrey Pines --------------------------------------------------------------------
#
# The gliderport asks for 230 to 290 degrees and 7 to 20 mph for tandem paragliders. The limits on
# gusts are ours. To tune them: compare with who is in the air.
FLY = {"way": (230, 290), "wind": (7, 20), "gust": 24}
FLY_MAYBE = {"way": (220, 300), "wind": (6, 22), "gust": 28}
FIRST_FLIGHT = 9  # The hour the gliderport opens.
WINDS = ("north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest")


def glide(hour: dict[str, Any]) -> tuple[int, str]:
    """2 likely, 1 maybe, 0 unlikely, and what is against it."""
    wind, way = hour.get("wind_speed"), hour.get("wind_bearing")
    if wind is None or not isinstance(way, (int, float)):
        return 0, "No wind forecast"
    wind, gust = float(wind), float(hour.get("wind_gust_speed") or wind)
    if float(hour.get("precipitation_probability") or 0) >= 30 or float(hour.get("precipitation") or 0) > 0.01:
        return 0, "Rain in the forecast"
    for level, fit in ((2, FLY), (1, FLY_MAYBE)):
        if fit["way"][0] <= way <= fit["way"][1] and round(wind) >= fit["wind"][0] and round(wind) <= fit["wind"][1] and gust <= fit["gust"]:
            return level, ""
    if round(wind) < FLY_MAYBE["wind"][0]:
        return 0, "Too little wind"
    if not FLY_MAYBE["way"][0] <= way <= FLY_MAYBE["way"][1]:
        return 0, f"Wind from the {WINDS[round(way / 45) % 8]}"
    return 0, "Too windy" if wind > FLY_MAYBE["wind"][1] else "Too gusty"


def glide_day(hours: dict[float, dict[str, Any]], start: float, down: float, now: float, closed: list[Alert]) -> dict[str, Any] | None:
    """One day from the opening of the gliderport to the hour of sunset. `hours` has what is known, past ones too."""
    steps = [start + i * HOUR for i in range(max(1, round((down - start) / HOUR)))]
    ahead = [t for t in steps if t + HOUR > now]
    if ahead and sum(t in hours for t in ahead) < len(ahead):
        return None
    marks = {t: glide(hours[t]) if t in hours else (0, "") for t in steps}
    for t in steps:
        if covered(closed, t, t + HOUR):
            marks[t] = 0, marks[t][1] or names(closed, t, t + HOUR)
    values = [marks[t][0] for t in steps for _ in range(4)]
    likely, maybe = spans(values, start, 2), spans(values, start, 1)
    against: dict[str, int] = {}
    for t in ahead:
        if marks[t][1]:
            against[marks[t][1]] = against.get(marks[t][1], 0) + 1
    good = [hours[t] for t in ahead if marks[t][0] == max((marks[a][0] for a in ahead), default=0) and marks[t][0]]
    wind = ""
    if good:
        low, high = (round(f(float(h["wind_speed"]) for h in good)) for f in (min, max))
        way = WINDS[round(sum(h["wind_bearing"] for h in good) / len(good) / 45) % 8]
        wind = f"{way} wind {low if low == high else f'{low}–{high}'} mph"
    return {"start": start, "open": "".join(map(str, values)), "likely": likely, "maybe": maybe, "wind": wind,
            "against": max(against, key=against.get) if against else ""}


# ---- Whether whales can be seen from the bluff --------------------------------------------------

def spotting(hours: list[tuple[float, dict[str, Any]]], sea: Sea | None, closed: list[Alert]) -> dict[str, Any] | None:
    """Calm water shows spouts, whitecaps hide them. For the daylight hours left: calm from and to, or chop, or rough."""
    def state(t: float, hour: dict[str, Any]) -> int:
        wind = float(hour.get("wind_speed") or 0)
        wave = sea.wave(t + HOUR / 2) if sea else None
        feet = wave[0] * FOOT if wave else 0.0
        if covered(closed, t, t + HOUR) or wind > 16 or feet > 6 or float(hour.get("precipitation_probability") or 0) >= 60:
            return 0
        return 2 if wind < 10 and feet < 4 and hour.get("condition") != "fog" else 1

    if not hours:
        return None
    marks = [(t, state(t, h)) for t, h in hours]
    runs: list[list[float]] = []
    for t, mark in marks:
        if mark == 2:
            if runs and runs[-1][1] == t:
                runs[-1][1] = t + HOUR
            else:
                runs.append([t, t + HOUR])
    if runs:
        start, end = max(runs, key=lambda r: r[1] - r[0])
        if end - start >= 2 * HOUR or len(marks) == 1:
            return {"sea": "calm", "from": start, "to": end, "all": end - start >= len(marks) * HOUR}
    return {"sea": "rough" if all(mark == 0 for _, mark in marks) else "chop"}


# ---- The best time of the day ------------------------------------------------------------------

def _clamp(x: float) -> float:
    return min(1.0, max(0.0, x))


def penalties(hour: dict[str, Any], level: float | None, wave: tuple[float, float] | None) -> dict[str, float]:
    """What is against being on the beach in an hour, each from 0 to about 1."""
    f = float(hour.get("temperature") if hour.get("temperature") is not None else 68)
    chance = float(hour.get("precipitation_probability") or 0) / 100
    return {
        "rain": _clamp(chance * 1.2 + (0.4 if (hour.get("precipitation") or 0) > 0.03 else 0)),
        "wind": 0.7 * _clamp((float(hour.get("wind_speed") or 0) - 6) / 16),
        "cold": 0.5 * _clamp((60 - f) / 18),
        "heat": 0.8 * _clamp((f - 78) / 14),
        "sun": 0.6 * _clamp((float(hour.get("uv_index") or 0) - 5) / 6),
        "tide": 0.0 if level is None else 0.45 * _clamp((level - 0.5) / 4.5),
        "waves": 0.0 if wave is None else 0.3 * _clamp((wave[0] * FOOT - 3) / 6),
    }


WHY = {"rain": "driest", "wind": "least wind", "cold": "warmest", "heat": "coolest", "sun": "gentler sun",
       "tide": "lower tide", "waves": "smaller waves"}


def best_time(hours: list[tuple[float, dict[str, Any]]], sea: Sea) -> dict[str, Any] | None:
    """Two or three hours in a row, of the daylight hours given, and what speaks for them."""
    if len(hours) < 2:
        return None
    rows = [(t, penalties(h, sea.level(t + HOUR / 2), sea.wave(t + HOUR / 2))) for t, h in hours]
    cost = [sum(p.values()) for _, p in rows]

    def mean(i: int, n: int) -> float:
        return sum(cost[i : i + n]) / n

    first = min(range(len(rows) - 1), key=lambda i: mean(i, 2))
    size = 2
    for begin in (first, first - 1):
        if begin >= 0 and begin + 3 <= len(rows) and mean(begin, 3) <= mean(first, 2) + 0.03:
            first, size = begin, 3
            break
    chosen = rows[first : first + size]
    gains = {}
    for name in WHY:
        whole = sum(p[name] for _, p in rows) / len(rows)
        gains[name] = whole - sum(p[name] for _, p in chosen) / size
    why = [WHY[n] for n in sorted(gains, key=gains.get, reverse=True) if gains[n] >= 0.03][:2]
    rain = max(float(h.get("precipitation_probability") or 0) for t, h in hours if chosen[0][0] <= t <= chosen[-1][0])
    return {"from": chosen[0][0], "to": chosen[-1][0] + HOUR, "why": why, "rain": round(rain),
            "good": mean(first, size) < 0.75}


# ---- Wildlife ----------------------------------------------------------------------------------

# Name, first and last day (month, day), its best months in words, and where or how to look.
SEASONS = [
    ("grunion", "Grunion", (3, 1), (8, 31), "March through August",
     "Small silver fish that come ashore to spawn, for about two hours after the night's high tide. Go without lights and leave them room."),
    ("sharks", "Leopard sharks", (6, 25), (12, 5), "Most in August and September",
     "Hundreds gather in the warm shallows off the south end of La Jolla Shores. They are harmless to people."),
    ("gray", "Gray whales", (12, 15), (4, 30), "Mid-December through April",
     "They pass on their way between Alaska and Baja California. Look for spouts from the bluff on a calm morning."),
    ("blue", "Blue whales", (6, 15), (9, 30), "Mid-June through September",
     "They feed offshore. You will need a boat to see them well."),
    ("seals", "Harbor seal pups", (12, 15), (5, 15), "Mid-December to mid-May",
     "At the Children's Pool. The beach there is closed, so watch from the sea wall."),
    ("lions", "Sea lion pups", (5, 1), (10, 31), "May through October",
     "At Point La Jolla, which is closed then. Watch from the walk above."),
]


def in_season(day: datetime) -> list[tuple]:
    """Those that are here on a day."""
    now = (day.month, day.day)
    return [s for s in SEASONS if (s[2] <= now <= s[3] if s[2] <= s[3] else now >= s[2] or now <= s[3])]


def grunion_nights(day: datetime, height: Any, moons: list[datetime]) -> list[list[float]]:
    """The likely nights from this day on: the four from a new or full Moon, for two hours from the high tide.

    Without the time where the tide is not known yet. Checked against the state's list for March 2026.
    """
    out = []
    for moon in moons:
        for i in range(4):
            night = (moon.astimezone(day.tzinfo) + timedelta(days=i)).replace(hour=20, minute=0, second=0, microsecond=0)
            if night.date() < day.date() or not (3, 1) <= (night.month, night.day) <= (8, 31):
                continue
            tides = [(height(night.timestamp() + j * 300), night.timestamp() + j * 300) for j in range(73)]
            if any(h is None for h, _ in tides):
                out.append([night.timestamp(), None])
            elif tides[0][1] < (high := max(tides)[1]) < tides[-1][1]:
                out.append([night.timestamp(), high])
    return sorted(out, key=lambda n: n[0])


# ---- The green flash ---------------------------------------------------------------------------

# Andrew T. Young, who knows them best, sees one at about 1 in 6 sunsets in San Diego without
# binoculars. At their best the checks below come to about 2 in 5, and usual ones to about that.
AT_BEST = 0.4


def flash(sky: float | None, humid: float | None, aqi: float | None, warmer: float | None,
          above: float | None, wave: float | None, month: int) -> dict[str, Any] | None:
    """How likely by eye alone. Temperatures are differences in °F: the water less the air, the bluff less the beach."""
    if sky is None:
        return None
    clear = _clamp((85 - sky) / 65) ** 1.3
    haze = 1.0 if humid is None else 1 - 0.6 * _clamp((humid - 65) / 30)
    if aqi is not None:
        haze *= 1 - 0.7 * _clamp((aqi - 40) / 60)
    calm = 1.0 if wave is None else 1 - 0.4 * _clamp((wave - 3) / 5)
    # Water warmer than the air makes the usual kind, for eyes close to the water.
    beach = (0.45 if warmer is None else 0.15 + 0.85 * _clamp((warmer + 1) / 4)) * calm
    # Warm air on top of cool makes the other, for eyes above it: late fall, and spring into summer.
    usual = 0.5 if month in (4, 5, 6, 10, 11) else 0.3
    bluff = usual if above is None else 0.15 + 0.85 * _clamp((above - 0.5) / 4)

    def word(kind: float) -> str:
        chance = AT_BEST * clear * haze * kind
        return "Good" if chance >= 0.24 else "Fair" if chance >= 0.1 else "Unlikely"

    checks = [
        ["Clear sky offshore", 2 if sky <= 40 else 1 if sky <= 70 else 0, f"{round(sky)}% cloud"],
        ["Clear, dry air", 2 if haze >= 0.8 else 1 if haze >= 0.5 else 0, "" if humid is None else f"{round(humid)}% humidity"],
    ]
    if warmer is not None:
        said = f"{abs(round(warmer))}°F {'warmer' if warmer > 0 else 'cooler'}" if round(warmer) else "about the same"
        checks.insert(1, ["Water warmer than the air", 2 if warmer >= 2 else 1 if warmer > 0 else 0, said])
    if wave is not None:
        checks.append(["Calm sea", 2 if wave < 4 else 1 if wave < 7 else 0, f"{round(wave)} ft waves"])
    where = "beach" if beach >= bluff else "bluff"
    return {"word": word(max(beach, bluff)), "chance": round(AT_BEST * clear * haze * max(beach, bluff), 3),
            "beach": word(beach), "bluff": word(bluff), "where": where, "checks": checks,
            "short": "cloudy offshore" if clear < 0.35 else "hazy" if haze < 0.5 else f"watch from the {where}"}


def grid_value(values: list[dict[str, Any]], when: float) -> float | None:
    """What a National Weather Service grid says for a moment."""
    for row in values:
        begin, _, length = row["validTime"].partition("/")
        start = datetime.fromisoformat(begin).timestamp()
        days, _, rest = length[1:].partition("T")
        hours = int(days[:-1] or 0) * 24 if days else 0
        for part in rest.replace("H", "H ").split():
            hours += int(part[:-1]) if part.endswith("H") else 0
        if start <= when < start + max(1, hours) * HOUR:
            return row["value"]
    return None


def toward(latitude: float, longitude: float, bearing: float, km: float) -> tuple[float, float]:
    """A place some way off in a direction, to about 1 km."""
    a = math.radians(bearing)
    north = km * math.cos(a) / 111.2
    east = km * math.sin(a) / (111.2 * math.cos(math.radians(latitude)))
    return round(latitude + north, 2), round(longitude + east, 2)


# ---- The banner of the neighborhood page -------------------------------------------------------

BIG_FT = 7.0
AHEAD = 2 * DAY


def run_end(night: list[float]) -> float:
    """When a grunion run is over: two hours from the high tide, or 2 AM where that is not known."""
    return night[1] + 2 * HOUR if night[1] else night[0] + 6 * HOUR


def big_waves(waves: dict[str, Any] | None, now: float) -> dict[str, float] | None:
    """The highest waves at Scripps Pier in the next two days, if they are big."""
    for spot in (waves or {}).get("spots") or []:
        if spot.get("name") == "Scripps Pier":
            rows = [(h, waves["start"] + i * waves["step"]) for i, h in enumerate(spot["height"]) if h is not None]
            near = [(h / 100 * FOOT, t) for h, t in rows if now - waves["step"] / 2 <= t <= now + AHEAD]
            if near and round(max(near)[0], 1) >= BIG_FT:
                # Say how high they get, also when that is a little later than two days.
                top = max((h / 100 * FOOT, t) for h, t in rows if now - waves["step"] / 2 <= t <= now + AHEAD + DAY)
                return {"feet": round(top[0], 1), "at": top[1]}
    return None


# Days with a picture of their own, the same every year.
DAYS = {(3, 7): "revelle", (3, 29): "keeling", (10, 18): "ellen", (10, 19): "munk"}


def day_banner(today: date) -> dict[str, Any] | None:
    """The picture of a day: the ones above, and the leopard sharks on the weekends of August."""
    if kind := DAYS.get((today.month, today.day)):
        return {"kind": kind}
    if today.month == 8 and today.weekday() >= 5:
        return {"kind": "sharks"}
    return None


# How many days a year have the picture for a very low tide.
LOW_DAYS = 3


def lowest_lows(lows: list[tuple[float, float]], light: Any) -> list[list[float]]:
    """The lowest low tides of a year that come by daylight, one a day: when, and feet. `light` says whether it is."""
    out: list[list[float]] = []
    for when, feet in sorted(lows, key=lambda low: low[1]):
        if len(out) == LOW_DAYS:
            break
        # Two lows of one day are 12 hours apart.
        if light(when) and all(abs(when - other[0]) > 18 * HOUR for other in out):
            out.append([when, round(feet, 2)])
    return sorted(out)


# ---- Scrippshenge -------------------------------------------------------------------------------
#
# Twice a year the sun goes down in line with Scripps Pier. The direction, in degrees from true
# north with the sun just above the sea, is the middle of the evenings photographers and UC San
# Diego reported from 2018 to 2026: May 2 and 3, and August 7 to 9.
PIER = (32.8665, -117.2555)
PIER_WAY = 288.9
# Days of notice before the first of the three evenings.
HENGE_NOTICE = 2


def _sun(when: float) -> tuple[float, float]:
    """The height of the sun as it is seen from the pier, and its direction, in degrees."""
    n = when / DAY + 2440587.5 - 2451545.0
    mean = math.radians((357.528 + 0.9856003 * n) % 360)
    along = math.radians((280.460 + 0.9856474 * n) % 360 + 1.915 * math.sin(mean) + 0.020 * math.sin(2 * mean))
    tilt = math.radians(23.439 - 4e-7 * n)
    ra, dec = math.atan2(math.cos(tilt) * math.sin(along), math.cos(along)), math.asin(math.sin(tilt) * math.sin(along))
    hour = math.radians((280.46061837 + 360.98564736629 * n) % 360 + PIER[1]) - ra
    lat = math.radians(PIER[0])
    up = math.degrees(math.asin(math.sin(lat) * math.sin(dec) + math.cos(lat) * math.cos(dec) * math.cos(hour)))
    way = math.degrees(math.atan2(-math.cos(dec) * math.sin(hour), math.sin(dec) * math.cos(lat) - math.cos(dec) * math.cos(hour) * math.sin(lat))) % 360
    if up > -2:
        up += 1.02 / 60 / math.tan(math.radians(up + 10.3 / (up + 5.11)))
    return up, way


def _evening(day: date, height: float) -> float:
    """When the middle of the sun comes down to a height, in degrees, seen from the beach."""
    # From 4 PM to 10 PM in summer time.
    early = (day - date(1970, 1, 1)).days * DAY + 23 * HOUR
    late = early + 6 * HOUR
    for _ in range(40):
        middle = (early + late) / 2
        if _sun(middle)[0] > height:
            early = middle
        else:
            late = middle
    return early


def _low_sun(day: date) -> float:
    """The direction of the sun just above the sea on the evening of a day."""
    return _sun(_evening(day, 0.6))[1]


def beach_sunset(day: date) -> float:
    """When the last of the sun goes at the pier. From a house on the hill it is some two minutes later."""
    return _evening(day, -0.27)


def _in_line(year: int, way: float, starts: tuple[tuple[int, int], ...]) -> list[list[date]]:
    """The evening nearest a direction in the 16 days from each start, with the evenings either side."""
    out = []
    for month, day in starts:
        first = date(year, month, day)
        best = min((first + timedelta(i) for i in range(16)), key=lambda d: abs(_low_sun(d) - way))
        out.append([best - timedelta(1), best, best + timedelta(1)])
    return out


def _aligned(kind: str, all_evenings: list[list[date]], sunset: Callable[[date], float], now: float, today: date) -> dict[str, Any] | None:
    """A sunset in line with something, from two days ahead to the last of its evenings."""
    for evenings in all_evenings:
        if not evenings[0] - timedelta(HENGE_NOTICE) <= today <= evenings[-1] or now > sunset(evenings[-1]):
            continue
        tonight = today in evenings and now <= sunset(today)
        a, b = evenings[0], evenings[-1]
        days = f"{a:%b} {a.day}–{b.day}" if a.month == b.month else f"{a:%b} {a.day}–{b:%b} {b.day}"
        return {"kind": kind, "at": round(sunset(today if tonight else evenings[1])), "days": days, "tonight": tonight}
    return None


@lru_cache(maxsize=4)
def henge_evenings(year: int) -> list[list[date]]:
    """The three evenings in spring and the three in summer."""
    return _in_line(year, PIER_WAY, ((4, 25), (8, 1)))


def henge(now: float, today: date) -> dict[str, Any] | None:
    """Scrippshenge from two days ahead to the last of its sunsets."""
    return _aligned("henge", henge_evenings(today.year), beach_sunset, now, today)


# ---- Salkhenge ----------------------------------------------------------------------------------
#
# At the equinoxes the sun goes down at the end of the water channel in the Salk Institute's
# courtyard, which looks due west.
SALK_WAY = 270.0


def salk_sunset(day: date) -> float:
    """When the last of the sun goes at the courtyard, some 350 ft up, a minute or two after the beach."""
    return _evening(day, -0.57)


@lru_cache(maxsize=4)
def salk_evenings(year: int) -> list[list[date]]:
    """The three evenings at each equinox."""
    return _in_line(year, SALK_WAY, ((3, 13), (9, 15)))


def salk(now: float, today: date) -> dict[str, Any] | None:
    """Salkhenge from two days ahead to the last of its sunsets."""
    return _aligned("salk", salk_evenings(today.year), salk_sunset, now, today)


def banner(
    now: float, nights: list[list[float]], waves: dict[str, Any] | None, today: date | None = None,
    low: list[float] | None = None, line: dict[str, Any] | None = None, dark: bool = False,
) -> dict[str, Any] | None:
    """What is special now: a grunion night, big waves, a very low tide, or else the day. None on ordinary days.

    Big waves come before the low tide: the beach is no place to go then. `line` is Scrippshenge
    or Salkhenge, which comes before a grunion night until it is `dark`, though not before big waves.
    """
    big = big_waves(waves, now)
    if line and not big and not dark:
        return line
    for night in nights:
        # The night starts at 8 PM; its picture comes at noon.
        if night[0] - 8 * HOUR <= now < run_end(night):
            return {"kind": "grunion", "at": night[1]}
    if big:
        return {"kind": "waves", **big}
    if line:
        return line
    if low:
        return {"kind": "lowtide", "at": low[0], "feet": low[1]}
    return day_banner(today) if today else None
