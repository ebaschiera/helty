"""Tests for the Helty Flow entity platforms."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest
from homeassistant.components.fan import (
    ATTR_PERCENTAGE,
    ATTR_PRESET_MODE,
    SERVICE_SET_PERCENTAGE,
    SERVICE_SET_PRESET_MODE,
)
from homeassistant.components.fan import (
    DOMAIN as FAN_DOMAIN,
)
from homeassistant.const import (
    ATTR_ENTITY_ID,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_ON,
    Platform,
)
from homeassistant.core import HomeAssistant
from pyhelty import FanMode
from pytest_homeassistant_custom_component.common import MockConfigEntry

from .conftest import make_data

FAN_ENTITY = "fan.vmc_soggiorn"
SWITCH_ENTITY = "switch.vmc_soggiorn_led_panel"
BUTTON_ENTITY = "button.vmc_soggiorn_reset_filter"


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_sensors(
    hass: HomeAssistant, mock_client: AsyncMock, mock_config_entry: MockConfigEntry
) -> None:
    await _setup(hass, mock_config_entry)
    assert hass.states.get("sensor.vmc_soggiorn_indoor_temperature").state == "28.1"
    assert hass.states.get("sensor.vmc_soggiorn_outdoor_temperature").state == "31.2"
    assert hass.states.get("sensor.vmc_soggiorn_indoor_humidity").state == "42.2"


async def test_optional_sensors_absent_when_zero(
    hass: HomeAssistant, mock_client: AsyncMock, mock_config_entry: MockConfigEntry
) -> None:
    # Default data is FlowPlus-like: co2 and filter_hours are 0 -> no entities.
    await _setup(hass, mock_config_entry)
    assert hass.states.get("sensor.vmc_soggiorn_co2") is None
    assert hass.states.get("sensor.vmc_soggiorn_filter_remaining") is None


async def test_optional_sensors_present_when_reported(
    hass: HomeAssistant, mock_client: AsyncMock, mock_config_entry: MockConfigEntry
) -> None:
    mock_client.async_get_data.return_value = make_data(co2=812, filter_hours=4300)
    await _setup(hass, mock_config_entry)
    assert hass.states.get("sensor.vmc_soggiorn_co2").state == "812"
    assert hass.states.get("sensor.vmc_soggiorn_filter_remaining").state == "4300"


async def test_fan_state_speed(
    hass: HomeAssistant, mock_client: AsyncMock, mock_config_entry: MockConfigEntry
) -> None:
    await _setup(hass, mock_config_entry)
    state = hass.states.get(FAN_ENTITY)
    assert state.state == STATE_ON
    assert state.attributes[ATTR_PERCENTAGE] == 25  # LOW = 1/4
    assert state.attributes[ATTR_PRESET_MODE] is None


async def test_fan_state_preset(
    hass: HomeAssistant, mock_client: AsyncMock, mock_config_entry: MockConfigEntry
) -> None:
    mock_client.async_get_data.return_value = make_data(fan_mode=FanMode.NIGHT)
    await _setup(hass, mock_config_entry)
    state = hass.states.get(FAN_ENTITY)
    assert state.attributes[ATTR_PRESET_MODE] == "night"
    assert state.attributes[ATTR_PERCENTAGE] is None


async def test_fan_set_preset(
    hass: HomeAssistant, mock_client: AsyncMock, mock_config_entry: MockConfigEntry
) -> None:
    await _setup(hass, mock_config_entry)
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_SET_PRESET_MODE,
        {ATTR_ENTITY_ID: FAN_ENTITY, ATTR_PRESET_MODE: "boost"},
        blocking=True,
    )
    mock_client.async_set_fan_mode.assert_awaited_with(FanMode.BOOST)


@pytest.mark.parametrize(
    ("percentage", "expected"),
    [(25, FanMode.LOW), (50, FanMode.MEDIUM), (75, FanMode.HIGH), (100, FanMode.MAX)],
)
async def test_fan_set_percentage(
    hass: HomeAssistant,
    mock_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
    percentage: int,
    expected: FanMode,
) -> None:
    await _setup(hass, mock_config_entry)
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_SET_PERCENTAGE,
        {ATTR_ENTITY_ID: FAN_ENTITY, ATTR_PERCENTAGE: percentage},
        blocking=True,
    )
    mock_client.async_set_fan_mode.assert_awaited_with(expected)


async def test_fan_turn_off_and_on(
    hass: HomeAssistant, mock_client: AsyncMock, mock_config_entry: MockConfigEntry
) -> None:
    await _setup(hass, mock_config_entry)
    await hass.services.async_call(
        FAN_DOMAIN, SERVICE_TURN_OFF, {ATTR_ENTITY_ID: FAN_ENTITY}, blocking=True
    )
    mock_client.async_set_fan_mode.assert_awaited_with(FanMode.OFF)

    await hass.services.async_call(
        FAN_DOMAIN, SERVICE_TURN_ON, {ATTR_ENTITY_ID: FAN_ENTITY}, blocking=True
    )
    mock_client.async_set_fan_mode.assert_awaited_with(FanMode.LOW)


async def test_fan_turn_on_with_percentage(
    hass: HomeAssistant, mock_client: AsyncMock, mock_config_entry: MockConfigEntry
) -> None:
    await _setup(hass, mock_config_entry)
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: FAN_ENTITY, ATTR_PERCENTAGE: 100},
        blocking=True,
    )
    mock_client.async_set_fan_mode.assert_awaited_with(FanMode.MAX)


async def test_fan_turn_on_with_preset(
    hass: HomeAssistant, mock_client: AsyncMock, mock_config_entry: MockConfigEntry
) -> None:
    await _setup(hass, mock_config_entry)
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: FAN_ENTITY, ATTR_PRESET_MODE: "free_cooling"},
        blocking=True,
    )
    mock_client.async_set_fan_mode.assert_awaited_with(FanMode.FREE_COOLING)


async def test_fan_set_percentage_zero_turns_off(
    hass: HomeAssistant, mock_client: AsyncMock, mock_config_entry: MockConfigEntry
) -> None:
    await _setup(hass, mock_config_entry)
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_SET_PERCENTAGE,
        {ATTR_ENTITY_ID: FAN_ENTITY, ATTR_PERCENTAGE: 0},
        blocking=True,
    )
    mock_client.async_set_fan_mode.assert_awaited_with(FanMode.OFF)


async def test_switch(
    hass: HomeAssistant, mock_client: AsyncMock, mock_config_entry: MockConfigEntry
) -> None:
    await _setup(hass, mock_config_entry)
    assert hass.states.get(SWITCH_ENTITY).state == STATE_ON

    await hass.services.async_call(
        Platform.SWITCH, SERVICE_TURN_OFF, {ATTR_ENTITY_ID: SWITCH_ENTITY}, blocking=True
    )
    mock_client.async_set_led.assert_awaited_with(False)

    await hass.services.async_call(
        Platform.SWITCH, SERVICE_TURN_ON, {ATTR_ENTITY_ID: SWITCH_ENTITY}, blocking=True
    )
    mock_client.async_set_led.assert_awaited_with(True)


async def test_button(
    hass: HomeAssistant, mock_client: AsyncMock, mock_config_entry: MockConfigEntry
) -> None:
    await _setup(hass, mock_config_entry)
    await hass.services.async_call(
        Platform.BUTTON,
        "press",
        {ATTR_ENTITY_ID: BUTTON_ENTITY},
        blocking=True,
    )
    mock_client.async_reset_filter.assert_awaited_once()
