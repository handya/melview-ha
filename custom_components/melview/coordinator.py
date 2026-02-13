from __future__ import annotations

import asyncio
import logging
from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import MelViewApi

_LOGGER = logging.getLogger(__name__)


class MelViewCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    def __init__(
        self,
        hass: HomeAssistant,
        api: MelViewApi,
        unit_id: str,
        scan_interval_s: int,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"melview_{unit_id}",
            update_interval=timedelta(seconds=scan_interval_s),
        )
        self.api = api
        self.unit_id = unit_id

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            # Avoid hammering if multiple entities update at once
            await asyncio.sleep(0)
            data = await self.api.get_status(self.unit_id)
            if not isinstance(data, dict):
                raise UpdateFailed(f"Unexpected response type: {type(data)}")
            return data
        except Exception as err:
            raise UpdateFailed(str(err)) from err
