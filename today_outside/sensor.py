"""One sensor that holds what the card shows."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
import logging
from typing import Any

import aiohttp
from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.sun import get_astral_event_date
from homeassistant.util import dt as dt_util

from . import DOMAIN, VERSION, calc

_LOGGER = logging.getLogger(__name__)
EVERY = timedelta(minutes=10)
# The Weather Service is asked every two hours, for places out at sea toward the sunset, in km.
SKY_EVERY = 2 * calc.HOUR
OUT = (12, 30, 50, 75)
API = "https://api.weather.gov"
AGENT = {"User-Agent": "SEA Neighborhood page", "Accept": "application/geo+json"}


async def async_setup_platform(hass: HomeAssistant, config: Any, add: Any, discovery_info: Any = None) -> None:
    """Add the sensor."""
    if discovery_info is not None:
        add([TodayOutside(hass, discovery_info)])


class TodayOutside(SensorEntity):
    """Its state is the best time in words; the rest is in its attributes."""

    _attr_name = "Today Outside"
    _attr_unique_id = DOMAIN
    _attr_icon = "mdi:beach"
    _attr_should_poll = False
    _unrecorded_attributes = frozenset({"best", "walk", "week", "flash", "wildlife", "banner", "day", "tomorrow", "sunset", "limits", "lows", "henge", "salk", "glide", "spouts", "stop"})

    def __init__(self, hass: HomeAssistant, config: dict[str, Any]) -> None:
        self.hass = hass
        self._config = config
        self._sky: list[dict[str, Any]] = []
        self._sky_next = 0.0
        self._lows: dict[int, list[list[float]]] = {}
        self._winds: dict[float, dict[str, Any]] = {}
        self._busy = asyncio.Lock()
        self._attr_native_value = None
        self._attr_extra_state_attributes: dict[str, Any] = {}

    async def async_added_to_hass(self) -> None:
        """Start, and look again every ten minutes."""
        self.async_on_remove(async_track_time_interval(self.hass, self._async_again, EVERY))
        self.async_on_remove(async_track_time_interval(self.hass, self._async_soon, timedelta(minutes=1)))
        self.hass.async_create_background_task(self._async_again(), DOMAIN)

    async def _async_soon(self, _now: Any = None) -> None:
        """After a start, until Earth & Universe has its data."""
        if not self._attr_extra_state_attributes.get("walk"):
            await self._async_again()

    async def _async_again(self, _now: Any = None) -> None:
        async with self._busy:
            try:
                value, more = await self._async_work_out()
            except Exception:  # The card keeps what it has.
                _LOGGER.exception("Today Outside could not be worked out")
                return
            self._attr_native_value, self._attr_extra_state_attributes = value, more
            self.async_write_ha_state()

    # -- what it is made from -----------------------------------------------------------------

    def _number(self, name: str) -> float | None:
        state = self.hass.states.get(self._config.get(name) or "none.none")
        try:
            value = float(state.state)
        except (AttributeError, ValueError):
            return None
        return value * 1.8 + 32 if state.attributes.get("unit_of_measurement") == "°C" else value

    def _sea(self) -> calc.Sea | None:
        """From Earth & Universe, which has the tides, the sea level and the waves."""
        for entry in self.hass.config_entries.async_entries("earth_universe"):
            if entry.state is ConfigEntryState.LOADED and (tide := entry.runtime_data.tide_card()):
                return calc.Sea(tide, entry.runtime_data.waves_card())
        return None

    async def _async_lows(self, year: int) -> list[list[float]]:
        """The lowest daytime tides of a year, worked out once from the tide tables."""
        if year in self._lows:
            return self._lows[year]
        station = next(
            (getattr(e.runtime_data, "station", None) for e in self.hass.config_entries.async_entries("earth_universe")
             if e.state is ConfigEntryState.LOADED), None)
        if station is None:
            return []
        zone = dt_util.get_default_time_zone()
        months = [datetime(year + m // 12, m % 12 + 1, 1, tzinfo=zone).timestamp() for m in range(13)]

        def read() -> list[tuple[float, float]]:
            from custom_components.earth_universe.tides import TideModel

            return [(t.time, t.height * calc.FOOT) for a, b in zip(months, months[1:])
                    for t in TideModel(station, a, b).turns if not t.high]

        def light(when: float) -> bool:
            day = datetime.fromtimestamp(when, zone).date()
            rise, down = (get_astral_event_date(self.hass, which, day).timestamp() for which in ("sunrise", "sunset"))
            return rise <= when <= down

        try:
            self._lows = {year: calc.lowest_lows(await self.hass.async_add_executor_job(read), light)}
        except Exception:  # Only this picture goes without.
            _LOGGER.exception("The lowest tides of the year could not be worked out")
            self._lows = {year: []}
        return self._lows[year]

    def _alerts(self, which: Any) -> list[calc.Alert]:
        state = self.hass.states.get(self._config.get("alerts") or "none.none")
        return calc.read_alerts(state.attributes.get("features") if state else None, which)

    def _glide(self, hours: list[tuple[float, dict[str, Any]]], midnight: datetime, now: float, closed: list[calc.Alert], sun: Any) -> list[dict[str, Any]]:
        """The days ahead at the gliderport."""
        # The forecast starts with this hour, so the earlier ones of the day are kept.
        self._winds = {t: h for t, h in self._winds.items() if t > now - calc.DAY} | dict(hours)
        out = []
        for i in range(6):
            day = dt_util.start_of_local_day(midnight.date() + timedelta(days=i)).replace(hour=calc.FIRST_FLIGHT)
            one = calc.glide_day(self._winds, day.timestamp(), sun("sunset", day.date()), now, closed)
            if one is None:
                break
            out.append(one)
        return out

    async def _async_hours(self) -> list[tuple[float, dict[str, Any]]]:
        try:
            answer = await self.hass.services.async_call(
                "weather", "get_forecasts", {"entity_id": self._config["weather"], "type": "hourly"},
                blocking=True, return_response=True,
            )
        except Exception as err:  # noqa: BLE001 - it may still be starting
            _LOGGER.debug("No hourly forecast: %s", err)
            return []
        rows = (answer or {}).get(self._config["weather"], {}).get("forecast") or []
        return [(dt_util.parse_datetime(r["datetime"]).timestamp(), r) for r in rows]

    async def _async_read_sky(self, now: float) -> None:
        """The clouds, humidity and air temperature forecast for places on the way to the sunset."""
        if now < self._sky_next:
            return
        self._sky_next = now + 900
        from astral import Observer
        from astral.sun import azimuth

        latitude, longitude = self.hass.config.latitude, self.hass.config.longitude
        down = get_astral_event_date(self.hass, "sunset", dt_util.now().date())
        bearing = round(azimuth(Observer(latitude, longitude), down) / 5) * 5
        session = async_get_clientsession(self.hass)

        async def read(url: str) -> dict[str, Any]:
            async with session.get(url, headers=AGENT, timeout=aiohttp.ClientTimeout(total=30)) as answer:
                answer.raise_for_status()
                return (await answer.json(content_type=None))["properties"]

        found, seen = [], set()
        for km in OUT:
            place = calc.toward(latitude, longitude, bearing, km)
            try:
                url = (await read(f"{API}/points/{place[0]},{place[1]}")).get("forecastGridData")
                if not url or url in seen:
                    continue
                seen.add(url)
                grid = await read(url)
                found.append({name: grid[name]["values"] for name in ("skyCover", "relativeHumidity", "temperature")})
            except (aiohttp.ClientError, TimeoutError, KeyError, TypeError, ValueError) as err:
                _LOGGER.debug("No clouds for %s km out: %s", km, err)
        if found:
            self._sky = found
            self._sky_next = now + SKY_EVERY

    def _flash(self, down: float, sea: calc.Sea | None, now: float) -> dict[str, Any] | None:
        """For one sunset."""
        def mean(name: str, places: list[dict[str, Any]]) -> float | None:
            got = [v for p in places if (v := calc.grid_value(p[name], down)) is not None]
            return sum(got) / len(got) if got else None

        sky = mean("skyCover", self._sky)
        air = mean("temperature", self._sky[:1])
        water = self._number("water")
        wave = sea.wave(down) if sea else None
        above = None
        # What the thermometers say now holds for a sunset in the next hours only.
        if -900 < down - now < 3 * calc.HOUR:
            bluff, beach = self._number("bluff_air"), self._number("beach_air")
            above = None if bluff is None or beach is None else bluff - beach
        return calc.flash(
            sky, mean("relativeHumidity", self._sky[:1]), self._number("aqi") if down - now < calc.DAY else None,
            None if air is None or water is None else water - (air * 1.8 + 32), above,
            wave[0] * calc.FOOT if wave else None, dt_util.as_local(datetime.fromtimestamp(down, UTC)).month,
        )

    @staticmethod
    def _moons(day: datetime) -> list[datetime]:
        import ephem  # Comes with Earth & Universe.

        out, at = set(), ephem.Date(day.astimezone(UTC).replace(tzinfo=None) - timedelta(days=5))
        for find in (ephem.next_new_moon, ephem.next_full_moon):
            one = find(at)
            out.add(one.datetime().replace(tzinfo=UTC))
            out.add(find(one + 1).datetime().replace(tzinfo=UTC))
        return sorted(out)

    # -- the whole ----------------------------------------------------------------------------

    async def _async_work_out(self) -> tuple[str | None, dict[str, Any]]:
        clock = dt_util.now()
        now = clock.timestamp()

        def sun(which: str, day: Any) -> float:
            return get_astral_event_date(self.hass, which, day).timestamp()

        # From a little after sunset it is about tomorrow.
        tomorrow = now > sun("sunset", clock.date()) + 900
        midnight = dt_util.start_of_local_day(clock.date() + timedelta(days=1 if tomorrow else 0))
        rise, down = sun("sunrise", midnight.date()), sun("sunset", midnight.date())
        await self._async_read_sky(now)
        sea, hours = self._sea(), await self._async_hours()
        zone = midnight.tzinfo
        stay_in, off_beach = self._alerts(calc.STAY_IN), self._alerts(calc.OFF_BEACH)
        stop: dict[str, Any] = {}

        light = [(t, h) for t, h in hours if t >= rise - 1200 and t + calc.HOUR <= down + 1800 and t + 1800 > now]
        safe = [(t, h) for t, h in light if not calc.covered(stay_in, t, t + calc.HOUR)]
        best = calc.best_time(safe, sea) if sea else None
        if len(light) >= 2 > len(safe):
            stop["best"] = calc.names(stay_in, light[0][0], light[-1][0] + calc.HOUR)

        week = []
        for i in range(7):
            date = midnight.date() + timedelta(days=i)
            found = calc.walk_day(sea, sun("sunrise", date), sun("sunset", date), off_beach) if sea and sea.way else None
            if found is None:
                break
            week.append(found)
        if week and not any(b - 1800 > now for _, b in week[0]["maybe"]):
            on = [one for one in off_beach if one[1] < down and one[2] > max(now, rise)]
            if on:
                last = max(on, key=lambda one: one[2])
                stop["walk"] = {"name": last[0], "end": last[2]}
        gliding = self._glide(hours, midnight, now, stay_in, sun)
        spouts = calc.spotting(light, sea, stay_in)

        flash = self._flash(down, sea, now)
        if flash:
            flash["sunset"] = down
            others = []
            for i in range(1, 6):
                later = sun("sunset", midnight.date() + timedelta(days=i))
                if (one := self._flash(later, sea, now)) and one["word"] != "Unlikely":
                    others.append((one["chance"], later))
            if others and max(others)[0] > flash["chance"] + 0.04:
                flash["better"] = max(others)[1]

        day = midnight.replace(hour=12)
        yesterday = dt_util.start_of_local_day(clock.date() - timedelta(days=1))
        here = [
            {"key": key, "name": name, "when": when, "how": how} for key, name, _, _, when, how in calc.in_season(day)
        ]
        if any(one["key"] == "grunion" for one in here) or (day.month, day.day) >= (2, 20) and day.month < 3:
            nights = calc.grunion_nights(yesterday, sea.tide_alone if sea else lambda _t: None, self._moons(yesterday))
            # Last night's run may go on past midnight, and tonight's starts after sunset.
            nights = [n for n in nights if calc.run_end(n) > now]
        else:
            nights = []
        wildlife = {"here": here, "grunion": nights[:4]}

        lows = await self._async_lows(clock.year)
        # From midnight to sunset of its day.
        low = next((one for one in lows if dt_util.as_local(datetime.fromtimestamp(one[0], UTC)).date() == clock.date()), None)
        if low and now > sun("sunset", clock.date()):
            low = None
        line = calc.henge(now, clock.date()) or calc.salk(now, clock.date())

        value = None
        if best:
            hour = lambda t: datetime.fromtimestamp(t, zone).strftime("%-I %p")  # noqa: E731
            value = f"{hour(best['from'])} to {hour(best['to'])}"
        elif stop.get("best"):
            value = "Not tomorrow" if tomorrow else "Not today"
        return value, {
            "day": midnight.timestamp(), "tomorrow": tomorrow, "best": best, "walk": week[0] if week else None,
            "week": week, "flash": flash, "wildlife": wildlife, "glide": gliding, "spouts": spouts, "stop": stop,
            "banner": calc.banner(now, nights, sea and sea.waves, clock.date(), low, line, now > sun("sunset", clock.date())), "lows": lows, "henge": [f"{one[0]} to {one[-1]}" for one in calc.henge_evenings(clock.year)],
            "salk": [f"{one[0]} to {one[-1]}" for one in calc.salk_evenings(clock.year)], "version": VERSION,
        }
