"""Today Outside: the best time, the walk to the pier, the green flash and the wildlife, for SEA.

Made with Claude (Anthropic) for the SEA Neighborhood page. The rules and limits are in calc.py.
"""

from __future__ import annotations

from pathlib import Path

import voluptuous as vol

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.discovery import async_load_platform
from homeassistant.helpers.typing import ConfigType

DOMAIN = "today_outside"
VERSION = "1.7.0"
CONFIG_SCHEMA = vol.Schema(
    {
        DOMAIN: vol.Schema(
            {
                vol.Required("weather"): cv.entity_id,
                vol.Optional("water"): cv.entity_id,
                vol.Optional("beach_air"): cv.entity_id,
                vol.Optional("bluff_air"): cv.entity_id,
                vol.Optional("aqi"): cv.entity_id,
                # A sensor whose attribute `features` has the National Weather Service's alerts.
                vol.Optional("alerts"): cv.entity_id,
            }
        )
    },
    extra=vol.ALLOW_EXTRA,
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the card and start the sensor."""
    if DOMAIN not in config:
        return True
    static = f"/{DOMAIN}_static"
    await hass.http.async_register_static_paths([StaticPathConfig(static, str(Path(__file__).parent / "www"), True)])
    add_extra_js_url(hass, f"{static}/today-outside-card.js?v={VERSION}")
    hass.async_create_task(async_load_platform(hass, "sensor", DOMAIN, dict(config[DOMAIN]), config))
    return True
