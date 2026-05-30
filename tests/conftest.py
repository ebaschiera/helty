"""Fixtures for the Helty Flow integration tests."""

from __future__ import annotations

from collections.abc import Generator
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.const import CONF_HOST, CONF_PORT
from pyhelty import FanMode, HeltyData
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.helty.const import DOMAIN

DEVICE_NAME = "VMC_soggiorn"
HOST = "192.168.20.232"
PORT = 5001


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Enable loading of the custom integration in every test."""


def make_data(
    fan_mode: FanMode = FanMode.LOW,
    leds_on: bool = True,
    co2: int | None = 0,
    filter_hours: int | None = 0,
    light_level: int | None = 0,
) -> HeltyData:
    """Build a representative HeltyData snapshot (FlowPlus-like by default)."""
    return HeltyData(
        name=DEVICE_NAME,
        fan_mode=fan_mode,
        leds_on=leds_on,
        indoor_temperature=28.1,
        outdoor_temperature=31.2,
        indoor_humidity=42.2,
        co2=co2,
        filter_hours=filter_hours,
        light_level=light_level,
        raw_sensors=tuple([281, 312, 422] + [0] * 12),
        raw_status=tuple([int(fan_mode), 10 if leds_on else 0] + [0] * 13),
    )


@pytest.fixture
def mock_client() -> Generator[AsyncMock]:
    """Patch HeltyClient at both import sites with a shared AsyncMock."""
    client = AsyncMock()
    client.async_get_name.return_value = DEVICE_NAME
    client.async_get_data.return_value = make_data()
    with (
        patch(
            "custom_components.helty.HeltyClient", return_value=client
        ),
        patch(
            "custom_components.helty.config_flow.HeltyClient", return_value=client
        ),
    ):
        yield client


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """A configured Helty entry, unique_id = device name."""
    return MockConfigEntry(
        domain=DOMAIN,
        title=DEVICE_NAME,
        unique_id=DEVICE_NAME,
        data={CONF_HOST: HOST, CONF_PORT: PORT},
    )
