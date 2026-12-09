"""Per-cover option "timer flag for move commands".

From 30_DUOFERN.pm: "set <dev> up|down|position <n> timer" sends tt = 01
instead of 00 in "0701tt...", "0703tt..." and "0707ttnn...". The option is
stored in Home Assistant only and used while the cover reports
timeAutomatic "on".

ROLLOTRON_CLOSED is a real frame from 2026-12-09 (codes replaced),
ROLLOTRON_CLOSED_NO_TIME is derived from it (byte 4 bit 0 = timeAutomatic,
checked with the decoder).
"""

from __future__ import annotations

from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import mock_restore_cache

from custom_components.duofern.const import DOMAIN

from .common import (
    SYSTEM_CODE,
    FakeStick,
    entity_id,
    fake_stick,
    feed,
    make_entry,
    setup_entry,
    unload_entry,
)

ROLLOTRON = "61A1B2"
SWITCH_ACTOR = "46A1B2"
UMWELTSENSOR = "69A1B2"

# RolloTron 0x61, real: closed (100), timeAutomatic on
ROLLOTRON_CLOSED = f"0FFF0F210D084D0000004D64160001{ROLLOTRON}{SYSTEM_CODE}01"
# derived: same, timeAutomatic off
ROLLOTRON_CLOSED_NO_TIME = f"0FFF0F210C084D0000004D64160001{ROLLOTRON}{SYSTEM_CODE}01"


def _cmd(frame: str) -> str:
    """Command part of a sent cover frame (after 0D + channel byte)."""
    return frame[4:]


def _flag_entity(hass: HomeAssistant, code: str) -> str:
    return entity_id(hass, "switch", f"{DOMAIN}_{code}_cover_timer_flag")


async def _setup(hass: HomeAssistant, devices: list[str]):
    entry = make_entry(hass, devices)
    coordinator = await setup_entry(hass, entry)
    return entry, coordinator, FakeStick.instances[0]


async def _switch(hass: HomeAssistant, code: str, service: str) -> None:
    await hass.services.async_call(
        "switch", service, {"entity_id": _flag_entity(hass, code)}, blocking=True
    )


async def _cover(hass: HomeAssistant, service: str, **data) -> None:
    await hass.services.async_call(
        "cover",
        service,
        {"entity_id": entity_id(hass, "cover", f"{DOMAIN}_{ROLLOTRON}"), **data},
        blocking=True,
    )


async def _press(hass: HomeAssistant, kind: str) -> None:
    await hass.services.async_call(
        "button",
        "press",
        {"entity_id": entity_id(hass, "button", f"{DOMAIN}_{ROLLOTRON}_{kind}")},
        blocking=True,
    )


async def _sent_commands(hass: HomeAssistant, stick: FakeStick) -> list[str]:
    """Send open, close, position 50 (HA), dusk and dawn, return the commands."""
    before = len(stick.sent)
    await _cover(hass, "open_cover")
    await _cover(hass, "close_cover")
    await _cover(hass, "set_cover_position", position=50)
    await _press(hass, "dusk")
    await _press(hass, "dawn")
    return [_cmd(f)[:12] for f in stick.sent[before:]]


WITHOUT_FLAG = [
    "070100000000",
    "070300000000",
    "070700320000",
    "070901FF0000",
    "071301FF0000",
]
WITH_FLAG = [
    "070101000000",
    "070301000000",
    "070701320000",
    "070901FF0000",
    "071301FF0000",
]


async def test_switch_only_for_covers(hass: HomeAssistant) -> None:
    """Every cover gets the option, the Umweltsensor on its actor channel only."""
    async with fake_stick():
        entry, _, _ = await _setup(hass, [ROLLOTRON, SWITCH_ACTOR, UMWELTSENSOR])
        registry = er.async_get(hass)
        found = {
            e.unique_id
            for e in er.async_entries_for_config_entry(registry, entry.entry_id)
            if e.unique_id.endswith("_cover_timer_flag")
        }
        assert found == {
            f"{DOMAIN}_{ROLLOTRON}_cover_timer_flag",
            f"{DOMAIN}_{UMWELTSENSOR}01_cover_timer_flag",
        }
        reg = registry.async_get(_flag_entity(hass, ROLLOTRON))
        assert reg.entity_category == "config"
        assert hass.states.get(_flag_entity(hass, ROLLOTRON)).state == "off"
        await unload_entry(hass, entry)


async def test_default_off_sends_without_flag(hass: HomeAssistant) -> None:
    async with fake_stick():
        entry, coordinator, stick = await _setup(hass, [ROLLOTRON])
        feed(coordinator, ROLLOTRON_CLOSED)
        await hass.async_block_till_done()
        assert await _sent_commands(hass, stick) == WITHOUT_FLAG
        await unload_entry(hass, entry)


async def test_option_on_sends_flag_for_up_down_position(hass: HomeAssistant) -> None:
    """up/down/position get tt = 01, dusk/dawn are unchanged (01 built in)."""
    async with fake_stick():
        entry, coordinator, stick = await _setup(hass, [ROLLOTRON])
        feed(coordinator, ROLLOTRON_CLOSED)
        await hass.async_block_till_done()
        await _switch(hass, ROLLOTRON, "turn_on")
        assert hass.states.get(_flag_entity(hass, ROLLOTRON)).state == "on"
        assert await _sent_commands(hass, stick) == WITH_FLAG

        await _switch(hass, ROLLOTRON, "turn_off")
        assert await _sent_commands(hass, stick) == WITHOUT_FLAG
        await unload_entry(hass, entry)


async def test_option_on_without_time_automatic_sends_without_flag(
    hass: HomeAssistant,
) -> None:
    """timeAutomatic off: no flag, so the cover still moves."""
    async with fake_stick():
        entry, coordinator, stick = await _setup(hass, [ROLLOTRON])
        feed(coordinator, ROLLOTRON_CLOSED_NO_TIME)
        await hass.async_block_till_done()
        await _switch(hass, ROLLOTRON, "turn_on")
        assert await _sent_commands(hass, stick) == WITHOUT_FLAG

        # timeAutomatic switched on at the device: the next commands use it
        feed(coordinator, ROLLOTRON_CLOSED)
        await hass.async_block_till_done()
        assert await _sent_commands(hass, stick) == WITH_FLAG
        await unload_entry(hass, entry)


async def test_option_on_with_unknown_time_automatic(hass: HomeAssistant) -> None:
    """No status frame yet: timeAutomatic unknown, no flag."""
    async with fake_stick():
        entry, _, stick = await _setup(hass, [ROLLOTRON])
        await _switch(hass, ROLLOTRON, "turn_on")
        before = len(stick.sent)
        await _cover(hass, "close_cover")
        assert _cmd(stick.sent[before])[:6] == "070300"
        await unload_entry(hass, entry)


async def test_option_restored_after_restart(hass: HomeAssistant) -> None:
    async with fake_stick():
        mock_restore_cache(
            hass, [State(f"switch.duofern_{ROLLOTRON.lower()}_timer_flag", "on")]
        )
        # The restore cache is keyed by entity id: register it first.
        er.async_get(hass).async_get_or_create(
            "switch",
            DOMAIN,
            f"{DOMAIN}_{ROLLOTRON}_cover_timer_flag",
            suggested_object_id=f"duofern_{ROLLOTRON.lower()}_timer_flag",
        )
        entry, coordinator, stick = await _setup(hass, [ROLLOTRON])
        assert hass.states.get(_flag_entity(hass, ROLLOTRON)).state == "on"
        feed(coordinator, ROLLOTRON_CLOSED)
        await hass.async_block_till_done()
        before = len(stick.sent)
        await _cover(hass, "close_cover")
        assert _cmd(stick.sent[before])[:6] == "070301"
        await unload_entry(hass, entry)


async def test_disabled_switch_does_not_apply(hass: HomeAssistant) -> None:
    """Disabling the entity removes it, the option no longer applies."""
    async with fake_stick():
        entry, coordinator, _ = await _setup(hass, [ROLLOTRON])
        await _switch(hass, ROLLOTRON, "turn_on")
        assert coordinator.data.devices[ROLLOTRON].cover_timer_flag is True
        er.async_get(hass).async_update_entity(
            _flag_entity(hass, ROLLOTRON),
            disabled_by=er.RegistryEntryDisabler.USER,
        )
        await hass.async_block_till_done()
        assert coordinator.data.devices[ROLLOTRON].cover_timer_flag is False
        await unload_entry(hass, entry)
