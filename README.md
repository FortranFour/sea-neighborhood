# SEA Neighborhood: how the page works

This is the code behind the SEA Neighborhood page, shared so that neighbors can see where its numbers come from and how they are worked out.

**It is a copy for reading, not for installing.** It was taken on January 1, 2027, when Today Outside was at version 1.7.0. The page itself runs on a small home computer in the neighborhood, using [Home Assistant](https://www.home-assistant.io), which is free and open source. A few private details have been removed; they are listed at the end.

## The idea

Work out as much as possible here, and ask others as little as possible. The tides, the Sun, the Moon and the night sky are calculated on that one computer from astronomy and published measurements. Forecasts, such as the weather and the waves, have to come from elsewhere, and come mostly from public agencies.

## Where each thing comes from

| On the page | Where it comes from | How far to trust it |
|---|---|---|
| **Best time** | Calculated here from the hourly forecast, tide and waves | A rule of thumb. It gives way to serious weather alerts. |
| **Beach walk** | Calculated here from the tide, sea level and waves | An estimate. It does not know how much sand there is. Look before you go. |
| **Green flash** | Calculated here from clouds offshore, haze, waves, and air and water temperature | Odds, not a promise. Even good conditions often show nothing. |
| **Gliders** | Calculated here from the wind forecast and the gliderport's stated limits | New, and still being tuned. |
| **In season** | A calendar of local wildlife, with grunion nights worked out from the Moon and the tide | The seasons are reliable. Whether you see anything is luck. |
| **Tides** | Calculated here, for Scripps Pier | Within about 2 minutes and 0.03 ft of NOAA's own predictions |
| **Sea level, water temperature** | NOAA | Good for a day or two. The water temperature forecast is experimental. |
| **Waves** | The Coastal Data Information Program at Scripps Institution of Oceanography | A forecast model. Surf at the beach differs. |
| **Weather** | Pirate Weather, which uses NOAA's models | Like any forecast |
| **Weather alerts** | National Weather Service | Official, but can be some minutes old. Do not rely on this page in an emergency. |
| **Wildfires, earthquakes** | National Interagency Fire Center, US Geological Survey | Wildfires of 10 acres or more that have been mapped. New ones can be missing. |
| **Air quality** | AirNow (US EPA) | An average for the area |
| **Night sky, sunlight, sunburn** | Calculated here | Very good for the sky. Time to sunburn is a rough guide and depends on your skin. |
| **Aircraft** | adsb.fi and adsb.lol, which are run by volunteers | Live. Some aircraft are not shown. |
| **Ships** | For now, a link to the live map at [AIS-catcher](https://www.aiscatcher.org) | See "Ships" below |
| **Airport time** | Waze | An estimate for driving from the neighborhood |
| **Trash and mail** | Pickup calendars, and one household's own equipment | It says only what was seen. Nothing shown does not mean nothing came. |

## How a few of them work

**Beach walk.** From the foot of Sumner Canyon south to the pier, the narrow spot is at the rocky points south of the Mushroom House. A hiking guide calls the walk easiest at a tide of 0 ft or less, and possible up to about 2 ft with wet feet. The code takes the expected sea level, adds how far the day's waves run up the beach beyond a usual day's, and compares the result with those limits. Waves over 5 ft close it.

**Green flash.** Andrew Young of San Diego State University, who has studied it for decades, sees one at about 1 in 6 ocean sunsets here by eye. The code starts from there and raises or lowers the odds for clouds toward the sunset, haze, waves, and whether the water is warmer than the air.

**Scrippshenge and Salkhenge.** Twice a year the Sun sets in line with Scripps Pier, and at each equinox in line with the water channel at the Salk Institute. The code calculates the Sun's direction at sunset and finds the evenings when it matches.

**Gliders.** The Torrey Pines Gliderport looks for a wind of 7 to 20 mph from about due west. The code checks each hour of the forecast for that, for gusts, and for rain.

**Ships.** Channel Niner can also show ships on a live map like the one for aircraft. It gets their positions from [Open Waters](https://openwaters.io/ais/), a free network that gathers radio signals picked up by receivers on shore. On January 1, 2027, the network [lost two of its sources](https://openwaters.io/updates/ais-coverage-is-changing/), and with them nearly all reports from San Diego, so the ship map was taken off the page. The plan is to set up a compatible receiver in the neighborhood and bring the map back, with an update to Channel Niner to go with it.

## What is here

| Folder | What it holds |
|---|---|
| [`today_outside`](today_outside) | The Today Outside card and the banner. **Start with [`calc.py`](today_outside/calc.py):** all of the rules and limits are there, with notes in plain words. |
| [`page`](page) | The layout of the page, and the small formulas that put numbers into words |

The larger pieces have their own repositories and can be installed by anyone:

- [Earth & Universe](https://github.com/FortranFour/earth-universe): tides, waves, currents, night sky and sunlight
- [Channel Niner](https://github.com/FortranFour/channel-niner): the aircraft map, and the ship map when it returns
- [Public Access](https://github.com/FortranFour/ha-public-access): shows the page read-only, with no sign-in. It builds on [work by dllfpp](https://github.com/dllfpp/ha-public-access).

The page also uses these free cards by others: [Mushroom](https://github.com/piitaya/lovelace-mushroom), [Stack In Card](https://github.com/custom-cards/stack-in-card), [Multiple Entity Row](https://github.com/benct/lovelace-multiple-entity-row), [Weather Radar Card](https://github.com/Makin-Things/weather-radar-card) and [Weather Forecast Card](https://github.com/troinine/ha-weather-forecast-card).

## Banner pictures

The pictures are not in this copy, because their owners have different terms.

| Banner | Credit |
|---|---|
| Ordinary days | Photo by Suzy Ticho, from the SEA website |
| Big waves | After Hokusai, about 1831 |
| Very low tide | Photo by FortranFour |
| Scrippshenge | Photo by Dan Kinney, from Pexels |
| Salkhenge | ["Salk Institute Equinox"](https://www.flickr.com/photos/ajax8055/7003234313/) by Andy Kennelly, [CC BY-NC 2.0](https://creativecommons.org/licenses/by-nc/2.0/), cropped |
| Roger Revelle | [NOAA Photo Library](https://www.flickr.com/photos/noaaphotolib/5142792691/), [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/), cropped |
| Keeling Curve | Photo by the NOAA Corps. Data from Scripps and NOAA. |
| Grunion, leopard sharks, Ellen Browning Scripps, Walter Munk | Made with the help of AI |

## Privacy and limits

This page has no sign-in, ads or tracking cookies, and its owner does not try to identify visitors. Cloudflare, which delivers the page, shows the owner visitor totals and a sample of recent requests, including internet addresses. Home Assistant's cloud service also carries the traffic and may keep its own logs. Maps, radar, wildfires and earthquakes load directly from their providers, which also see visitors' addresses.

Links on the page lead to other sites, including GitHub (owned by Microsoft), where this note is kept. Those sites have their own privacy policies and may use cookies. GitHub shows the owner how many people view this repository, but not who they are.

About 65 pages can be open at once, and 4 per household. If the page is full, it says so and opens by itself when there is room.

## What was removed

- How the trash and mail lines are worked out, because that describes one household's private equipment
- Passwords and keys, and the address of the computer
- The exact point used for weather alerts. Scripps Pier stands in for it here.
- The names of some household devices, and styling that has no effect on the numbers

## Who made it

A neighbor, with Claude, an AI model made by Anthropic. Most of the code was written by Claude and checked against public data. It is a hobby project, not an official page of Scripps Estates Associates, and it comes with no guarantee.

The code is under the [MIT license](LICENSE). That does not cover the pictures listed above.
