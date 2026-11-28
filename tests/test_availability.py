"""Availability: Heizkörperantrieb timeout and logging of outages.

The Heizkörperantrieb (0xE1) does not answer status requests. It is marked
unavailable when no status frame arrived for HSA_TIMEOUT_FACTOR sending
intervals. Every outage (missing ACK, no status after startup, timeout) is
logged once at info level, and once when the device is back.
"""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import timedelta

from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import async_fire_time_changed, mock_restore_cache

from custom_components.duofern.const import (
    DOMAIN,
    HSA_TIMEOUT_FACTOR,
    HSA_TIMEOUT_FALLBACK_INTERVAL,
)

from .common import (
    entity_id,
    fake_stick,
    feed,
    make_entry,
    setup_entry,
    stick_ack,
    unload_entry,
)

CODE = "E14A0F"
# Real frame of E14A0F, sendingInterval 2 min (byte 8 = 0x80)
D = "0FFF0F29D40917008042642A04140AE14A0F6F5C7E01"
SWITCH = "46044B"
SWITCH_STATUS = "0FFF0F22000000010708008030001746044B6F5C7E01"
LOGGER = "custom_components.duofern.coordinator"


def _with_interval(frame: str, minutes: int) -> str:
    """Status frame with another sendingInterval (word at bytes 7-8, bits 6-11)."""
    raw = bytearray.fromhex(frame)
    word = (raw[7] << 8) | raw[8]
    word = (word & ~(0x3F << 6)) | (minutes << 6)
    raw[7], raw[8] = word >> 8, word & 0xFF
    return raw.hex().upper()


async def _wait_until(condition, timeout: float = 10.0) -> None:
    """Wait for a condition instead of sleeping a fixed time (slow CI runners)."""
    deadline = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < deadline, "condition not reached in time"
        await asyncio.sleep(0.02)


def _advance(hass: HomeAssistant, minutes: float) -> None:
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=minutes))


def _hsa_state(hass: HomeAssistant) -> str:
    return hass.states.get(entity_id(hass, "climate", f"duofern_{CODE}")).state


def _messages(caplog) -> list[str]:
    return [
        r.getMessage()
        for r in caplog.records
        if r.name == LOGGER
        and r.levelno == logging.INFO
        and r.getMessage().startswith("DuoFern device ")
    ]


async def test_hsa_unavailable_after_three_intervals(
    hass: HomeAssistant, hass_storage: dict, caplog
) -> None:
    caplog.set_level(logging.INFO, logger=LOGGER)
    async with fake_stick():
        entry = make_entry(hass, [CODE])
        key = f"{DOMAIN}.{entry.entry_id}.missing_status"
        coordinator = await setup_entry(hass, entry)
        device = coordinator.data.devices[CODE]

        feed(coordinator, D)  # interval 2 min -> timeout 6 min
        await hass.async_block_till_done()
        _advance(hass, 5.9)
        await hass.async_block_till_done()
        assert device.available

        # a frame restarts the timer
        feed(coordinator, D)
        _advance(hass, 5.9)
        await hass.async_block_till_done()
        assert device.available

        _advance(hass, 2 * HSA_TIMEOUT_FACTOR + 0.1)
        await hass.async_block_till_done()
        assert not device.available
        assert _hsa_state(hass) == "unavailable"
        last_seen = entity_id(hass, "sensor", f"duofern_{CODE}_last_seen")
        assert hass.states.get(last_seen).state != "unavailable"
        assert _messages(caplog) == [
            f"DuoFern device {CODE} is unavailable (no status frame for 6 min)"
        ]
        await _wait_until(lambda: key in hass_storage)  # delayed save
        assert hass_storage[key]["data"] == {"devices": [CODE]}
        # no second message and no new timer while unavailable
        assert device.hsa_timeout_unsub is None
        _advance(hass, 60)
        await hass.async_block_till_done()
        assert len(_messages(caplog)) == 1

        # next frame: available again, logged once, removed from the file
        feed(coordinator, D)
        await hass.async_block_till_done()
        assert device.available
        assert _hsa_state(hass) != "unavailable"
        assert _messages(caplog)[-1] == f"DuoFern device {CODE} is available again"
        assert len(_messages(caplog)) == 2
        await _wait_until(lambda: hass_storage[key]["data"] == {"devices": []})

        await unload_entry(hass, entry)
        assert device.hsa_timeout_unsub is None


async def test_hsa_timeout_uses_the_larger_interval_of_a_pending_change(
    hass: HomeAssistant,
) -> None:
    async with fake_stick():
        entry = make_entry(hass, [CODE])
        coordinator = await setup_entry(hass, entry)
        device = coordinator.data.devices[CODE]
        number = entity_id(hass, "number", f"duofern_{CODE}_sendingInterval")

        # longer interval queued: the device still sends every 2 min, but the
        # timeout already follows the new 10 min
        await hass.services.async_call(
            "number", "set_value", {"entity_id": number, "value": 10}, blocking=True
        )
        feed(coordinator, _with_interval(D, 2))
        await hass.async_block_till_done()
        _advance(hass, 29.9)
        await hass.async_block_till_done()
        assert device.available
        _advance(hass, 30.1)
        await hass.async_block_till_done()
        assert not device.available

        # shorter interval queued: the device still sends every 10 min
        feed(coordinator, _with_interval(D, 10))
        await hass.services.async_call(
            "number", "set_value", {"entity_id": number, "value": 3}, blocking=True
        )
        feed(coordinator, _with_interval(D, 10))
        await hass.async_block_till_done()
        _advance(hass, 29.9)
        await hass.async_block_till_done()
        assert device.available
        await unload_entry(hass, entry)


async def test_hsa_first_timeout_uses_the_restored_interval(
    hass: HomeAssistant,
) -> None:
    async with fake_stick():
        entry = make_entry(hass, [CODE])
        er.async_get(hass).async_get_or_create(
            "number",
            DOMAIN,
            f"duofern_{CODE}_sendingInterval",
            suggested_object_id="hsa_interval",
            config_entry=entry,
        )
        mock_restore_cache(hass, [State("number.hsa_interval", "5")])
        coordinator = await setup_entry(hass, entry)
        device = coordinator.data.devices[CODE]
        assert device.hsa_timeout_unsub is not None
        _advance(hass, 14.9)
        await hass.async_block_till_done()
        assert device.available
        _advance(hass, 15.1)
        await hass.async_block_till_done()
        assert not device.available
        await unload_entry(hass, entry)


async def test_hsa_first_timeout_without_restored_interval(
    hass: HomeAssistant,
) -> None:
    async with fake_stick():
        entry = make_entry(hass, [CODE])
        registry = er.async_get(hass)
        registry.async_get_or_create(
            "number",
            DOMAIN,
            f"duofern_{CODE}_sendingInterval",
            config_entry=entry,
            disabled_by=er.RegistryEntryDisabler.USER,
        )
        coordinator = await setup_entry(hass, entry)
        device = coordinator.data.devices[CODE]
        assert device.hsa_timeout_unsub is not None
        fallback = HSA_TIMEOUT_FALLBACK_INTERVAL * HSA_TIMEOUT_FACTOR
        _advance(hass, fallback - 0.1)
        await hass.async_block_till_done()
        assert device.available
        _advance(hass, fallback + 0.1)
        await hass.async_block_till_done()
        assert not device.available
        await unload_entry(hass, entry)


async def test_hsa_unavailable_before_restart_starts_unavailable(
    hass: HomeAssistant, hass_storage: dict, caplog
) -> None:
    """The stored HSA survives the end of the startup poll (other types only)."""
    caplog.set_level(logging.INFO, logger=LOGGER)
    async with fake_stick(startup_status_timeout=0.05):
        entry = make_entry(hass, [CODE, "42D4BC", SWITCH])
        key = f"{DOMAIN}.{entry.entry_id}.missing_status"
        hass_storage[key] = {
            "version": 1,
            "key": key,
            "data": {"devices": [CODE, SWITCH]},
        }
        coordinator = await setup_entry(hass, entry)
        device = coordinator.data.devices[CODE]
        assert not device.available
        assert device.hsa_timeout_unsub is None  # no timer while unavailable
        assert _hsa_state(hass) == "unavailable"
        assert (
            f"DuoFern device {CODE} is unavailable (no status since before the restart)"
            in _messages(caplog)
        )

        # startup poll: 46044B answers, 42D4BC stays silent
        feed(coordinator, SWITCH_STATUS)
        await _wait_until(lambda: not coordinator.data.devices["42D4BC"].available)
        await _wait_until(lambda: coordinator._startup_status_task.done())
        await _wait_until(
            lambda: hass_storage[key]["data"] == {"devices": ["42D4BC", CODE]}
        )

        # HSA reports: available, timer runs, removed from the file
        feed(coordinator, D)
        await hass.async_block_till_done()
        assert device.available
        assert device.hsa_timeout_unsub is not None
        await _wait_until(lambda: hass_storage[key]["data"] == {"devices": ["42D4BC"]})
        await unload_entry(hass, entry)


async def test_missing_ack_is_logged_once_per_outage(
    hass: HomeAssistant, caplog
) -> None:
    caplog.set_level(logging.INFO, logger=LOGGER)
    async with fake_stick():
        entry = make_entry(hass, [SWITCH])
        coordinator = await setup_entry(hass, entry)
        aa = stick_ack("810108AA", SWITCH)
        feed(coordinator, aa)
        feed(coordinator, aa)
        await hass.async_block_till_done()
        assert not coordinator.data.devices[SWITCH].available
        assert _messages(caplog) == [
            f"DuoFern device {SWITCH} is unavailable (missing ACK)"
        ]
        assert not [
            r
            for r in caplog.records
            if r.name == LOGGER and r.levelno >= logging.WARNING
        ]
        feed(coordinator, SWITCH_STATUS)
        feed(coordinator, SWITCH_STATUS)
        await hass.async_block_till_done()
        assert coordinator.data.devices[SWITCH].available
        assert _messages(caplog)[1:] == [f"DuoFern device {SWITCH} is available again"]
        await unload_entry(hass, entry)
