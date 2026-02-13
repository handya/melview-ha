from __future__ import annotations

import logging
import voluptuous as vol

from homeassistant.core import HomeAssistant
from homeassistant.helpers import aiohttp_client
from homeassistant.helpers.discovery import async_load_platform
from homeassistant.helpers.typing import ConfigType
import homeassistant.helpers.config_validation as cv

from .api import MelViewApi
from .const import (
    DOMAIN,
    CONF_AUTH_COOKIE,
    CONF_UNIT_IDS,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
)
from .coordinator import MelViewCoordinator
from .climate import MelViewUnit, async_setup_entry_like

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = vol.Schema(
    {
        DOMAIN: vol.Schema(
            {
                vol.Required(CONF_AUTH_COOKIE): cv.string,
                vol.Required(CONF_UNIT_IDS): vol.All(cv.ensure_list, [cv.string]),
                vol.Optional(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): cv.positive_int,
            }
        )
    },
    extra=vol.ALLOW_EXTRA,
)

PLATFORMS = ["climate"]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    if DOMAIN not in config:
        return True

    conf = config[DOMAIN]
    auth_cookie = conf[CONF_AUTH_COOKIE]
    unit_ids = conf[CONF_UNIT_IDS]
    scan_interval = conf[CONF_SCAN_INTERVAL]

    session = aiohttp_client.async_get_clientsession(hass)
    api = MelViewApi(session, auth_cookie)

    coordinators: list[tuple[MelViewCoordinator, MelViewUnit]] = []
    for unit_id in unit_ids:
        coord = MelViewCoordinator(hass, api, unit_id, scan_interval)
        await coord.async_config_entry_first_refresh()
        coordinators.append((coord, MelViewUnit(unit_id=unit_id)))

    # Store for platforms if needed later
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN]["coordinators"] = coordinators

    # Manually add entities (simple YAML-style integration)
    async def _add_entities(async_add_entities):
        await async_setup_entry_like(hass, coordinators, async_add_entities)

    await async_load_platform(hass, "climate", DOMAIN, {"add_entities_cb": _add_entities}, config)
    return True
