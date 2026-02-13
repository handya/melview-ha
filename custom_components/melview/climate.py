from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.climate import ClimateEntity
from homeassistant.components.climate.const import (
    ClimateEntityFeature,
    HVACMode,
)
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import SETMODE_TO_HVAC, HVAC_TO_SETMODE
from .coordinator import MelViewCoordinator


def _to_float(v: Any) -> float | None:
    try:
        if v is None:
            return None
        return float(v)
    except (ValueError, TypeError):
        return None


def _to_int(v: Any) -> int | None:
    try:
        if v is None:
            return None
        return int(float(v))
    except (ValueError, TypeError):
        return None


@dataclass(frozen=True)
class MelViewUnit:
    unit_id: str
    name: str | None = None


async def async_setup_entry_like(
    hass: HomeAssistant,
    coordinators: list[tuple[MelViewCoordinator, MelViewUnit]],
    async_add_entities,
) -> None:
    entities: list[MelViewClimate] = []
    for coord, unit in coordinators:
        entities.append(MelViewClimate(coord, unit))
    async_add_entities(entities)


class MelViewClimate(CoordinatorEntity[MelViewCoordinator], ClimateEntity):
    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_target_temperature_step = 0.5

    def __init__(self, coordinator: MelViewCoordinator, unit: MelViewUnit) -> None:
        super().__init__(coordinator)
        self._unit = unit

        self._attr_unique_id = f"melview_{unit.unit_id}"
        self._attr_name = unit.name or f"MELView {unit.unit_id}"

        self._attr_supported_features = (
            ClimateEntityFeature.TARGET_TEMPERATURE
        )

        # Fan modes in HA are strings; we'll expose "auto", "1".."6"
        self._attr_fan_modes = ["auto", "1", "2", "3", "4", "5", "6"]

        self._attr_hvac_modes = [
            HVACMode.OFF,
            HVACMode.HEAT,
            HVACMode.DRY,
            HVACMode.COOL,
            HVACMode.FAN_ONLY,
            HVACMode.AUTO,
        ]

    @property
    def available(self) -> bool:
        return super().available and isinstance(self.coordinator.data, dict)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        d = self.coordinator.data or {}
        return {
            "unit_id": self._unit.unit_id,
            "standby": d.get("standby"),
            "setmode_raw": d.get("setmode"),
            "automode": d.get("automode"),
            "setfan_raw": d.get("setfan"),
            "airdir": d.get("airdir"),
            "airdirh": d.get("airdirh"),
            "fault": d.get("fault"),
            "api_error": d.get("error"),
        }

    @property
    def current_temperature(self) -> float | None:
        return _to_float((self.coordinator.data or {}).get("roomtemp"))

    @property
    def target_temperature(self) -> float | None:
        return _to_float((self.coordinator.data or {}).get("settemp"))

    @property
    def hvac_mode(self) -> HVACMode:
        d = self.coordinator.data or {}
        power = _to_int(d.get("power")) or 0
        if power == 0:
            return HVACMode.OFF

        setmode = _to_int(d.get("setmode"))
        hvac = SETMODE_TO_HVAC.get(setmode or -1, "auto")

        return {
            "heat": HVACMode.HEAT,
            "dry": HVACMode.DRY,
            "cool": HVACMode.COOL,
            "fan_only": HVACMode.FAN_ONLY,
            "auto": HVACMode.AUTO,
        }.get(hvac, HVACMode.AUTO)

    @property
    def hvac_action(self):
        # MELView payload doesn't clearly expose "heating/cooling active" state.
        # We'll leave this undefined; HA will show mode + temps.
        return None

    @property
    def fan_mode(self) -> str | None:
        d = self.coordinator.data or {}
        sf = _to_int(d.get("setfan"))
        if sf is None:
            return None
        if sf == 0:
            return "auto"
        return str(sf)

    async def async_turn_on(self) -> None:
        await self.coordinator.api.send_command(self._unit.unit_id, "PW1")
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self) -> None:
        await self.coordinator.api.send_command(self._unit.unit_id, "PW0")
        await self.coordinator.async_request_refresh()

    async def async_set_temperature(self, **kwargs: Any) -> None:
        temp = kwargs.get("temperature")
        if temp is None:
            return
        # Keep as-is (supports .5). MELView examples include TS26.5
        await self.coordinator.api.send_command(self._unit.unit_id, f"TS{temp}")
        await self.coordinator.async_request_refresh()

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        if hvac_mode == HVACMode.OFF:
            await self.async_turn_off()
            return

        # Ensure powered on first
        await self.coordinator.api.send_command(self._unit.unit_id, "PW1")

        mode_key = {
            HVACMode.HEAT: "heat",
            HVACMode.DRY: "dry",
            HVACMode.COOL: "cool",
            HVACMode.FAN_ONLY: "fan_only",
            HVACMode.AUTO: "auto",
        }.get(hvac_mode)

        if mode_key is None:
            return

        setmode = HVAC_TO_SETMODE[mode_key]
        await self.coordinator.api.send_command(self._unit.unit_id, f"MD{setmode}")
        await self.coordinator.async_request_refresh()

    async def async_set_fan_mode(self, fan_mode: str) -> None:
        if fan_mode == "auto":
            cmd = "FS0"
        else:
            # accept "1".."6"
            cmd = f"FS{int(fan_mode)}"
        await self.coordinator.api.send_command(self._unit.unit_id, cmd)
        await self.coordinator.async_request_refresh()

from homeassistant.core import HomeAssistant
from homeassistant.helpers.typing import ConfigType, DiscoveryInfoType

async def async_setup_platform(
    hass: HomeAssistant,
    config: ConfigType,
    async_add_entities,
    discovery_info: DiscoveryInfoType | None = None,
) -> None:
    # discovery_info contains our callback to add entities
    if not discovery_info:
        return
    add_entities_cb = discovery_info.get("add_entities_cb")
    if add_entities_cb:
        await add_entities_cb(async_add_entities)
