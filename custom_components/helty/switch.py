"""Switch platform for the Helty Flow integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import HeltyConfigEntry, HeltyDataUpdateCoordinator
from .entity import HeltyEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HeltyConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Helty LED panel switch."""
    async_add_entities([HeltyLedSwitch(entry.runtime_data)])


class HeltyLedSwitch(HeltyEntity, SwitchEntity):
    """Controls the unit's front LED panel."""

    _attr_translation_key = "led_panel"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: HeltyDataUpdateCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{self._device_id}_led"

    @property
    def is_on(self) -> bool:
        return self.coordinator.data.leds_on

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.client.async_set_led(True)
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.client.async_set_led(False)
        await self.coordinator.async_request_refresh()
