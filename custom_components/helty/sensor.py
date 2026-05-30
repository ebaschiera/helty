"""Sensor platform for the Helty Flow integration."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    CONCENTRATION_PARTS_PER_MILLION,
    PERCENTAGE,
    EntityCategory,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from pyhelty import HeltyData

from .coordinator import HeltyConfigEntry, HeltyDataUpdateCoordinator
from .entity import HeltyEntity

# Read-only platform; the coordinator centralises polling.
PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class HeltySensorEntityDescription(SensorEntityDescription):
    """Describes a Helty sensor."""

    value_fn: Callable[[HeltyData], float | None]


SENSORS: tuple[HeltySensorEntityDescription, ...] = (
    HeltySensorEntityDescription(
        key="indoor_temperature",
        translation_key="indoor_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.indoor_temperature,
    ),
    HeltySensorEntityDescription(
        key="outdoor_temperature",
        translation_key="outdoor_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.outdoor_temperature,
    ),
    HeltySensorEntityDescription(
        key="indoor_humidity",
        translation_key="indoor_humidity",
        device_class=SensorDeviceClass.HUMIDITY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.indoor_humidity,
    ),
)

# Model-dependent sensors. Only created when the unit actually reports the
# value at setup: a unit without the hardware reports 0 (e.g. a FlowPlus has no
# CO2 sensor), so these stay hidden there but appear on capable models.
OPTIONAL_SENSORS: tuple[HeltySensorEntityDescription, ...] = (
    HeltySensorEntityDescription(
        key="carbon_dioxide",
        translation_key="carbon_dioxide",
        device_class=SensorDeviceClass.CO2,
        native_unit_of_measurement=CONCENTRATION_PARTS_PER_MILLION,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.co2,
    ),
    HeltySensorEntityDescription(
        key="filter_remaining",
        translation_key="filter_remaining",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.filter_hours,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HeltyConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Helty sensors."""
    coordinator = entry.runtime_data
    entities = [HeltySensor(coordinator, description) for description in SENSORS]
    entities.extend(
        HeltySensor(coordinator, description)
        for description in OPTIONAL_SENSORS
        if (value := description.value_fn(coordinator.data)) is not None and value > 0
    )
    async_add_entities(entities)


class HeltySensor(HeltyEntity, SensorEntity):
    """A Helty sensor."""

    entity_description: HeltySensorEntityDescription

    def __init__(
        self,
        coordinator: HeltyDataUpdateCoordinator,
        description: HeltySensorEntityDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{self._device_id}_{description.key}"

    @property
    def native_value(self) -> float | None:
        """Return the sensor value."""
        return self.entity_description.value_fn(self.coordinator.data)
