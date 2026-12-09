"""Optimistic moving state of covers, skip option and cover status poll.

Frames are real recordings from 2026-12-09 (RolloTron Comfort 0x61 after
dusk, Rohrmotor 0x49 after dusk), device and system codes replaced. Frames
marked "derived" change single bits of a real frame (bit positions checked
with the decoder).
"""

from __future__ import annotations

import asyncio

import pytest
from homeassistant.core import HomeAssistant

from custom_components.duofern.const import CONF_SKIP_COVER_AT_TARGET
from custom_components.duofern.coordinator import _cover_move_expected

from .common import (
    SYSTEM_CODE,
    FakeStick,
    entity_id,
    fake_stick,
    feed,
    make_entry,
    setup_entry,
    stick_ack,
    unload_entry,
)

ROLLOTRON = "61A1B2"
ROHRMOTOR = "49A1B2"

# RolloTron 0x61, real: closed (100), sunPosition 23, sunMode off
ROLLOTRON_CLOSED = f"0FFF0F210D084D0000004D64160001{ROLLOTRON}{SYSTEM_CODE}01"
# derived: sunMode on, position 77 = exactly at sunPosition 23 (HA direction)
ROLLOTRON_AT_SUN = f"0FFF0F210D084D000000CD4D160001{ROLLOTRON}{SYSTEM_CODE}01"
# derived: open (0), manualMode on
ROLLOTRON_OPEN_MANUAL = f"0FFF0F218D084D0000004D00160001{ROLLOTRON}{SYSTEM_CODE}01"
# derived: closed (100), dawnAutomatic off
ROLLOTRON_CLOSED_NO_DAWN = f"0FFF0F210D004D0000004D64160001{ROLLOTRON}{SYSTEM_CODE}01"

# Rohrmotor 0x49, real: end of a dusk movement, closed (100)
ROHRMOTOR_CLOSED = f"0FFF0F246000A20759590064140004{ROHRMOTOR}{SYSTEM_CODE}01"
# Rohrmotor 0x49, real: answer to a status request during the movement
ROHRMOTOR_MOVING_17 = f"0FFF0F246000A20759590011140004{ROHRMOTOR}{SYSTEM_CODE}01"

UP, DOWN, DUSK, DAWN = "0701", "0703", "070901FF", "071301FF"
STATUS_REQUEST = "0DFF0F40"


def _cmd(frame: str) -> str:
    """Command part of a sent cover frame (after 0D + channel byte)."""
    return frame[4:]


async def _setup(hass: HomeAssistant, skip: bool = False):
    entry = make_entry(hass, [ROLLOTRON, ROHRMOTOR])
    if skip:
        hass.config_entries.async_update_entry(
            entry, options={CONF_SKIP_COVER_AT_TARGET: True}
        )
    coordinator = await setup_entry(hass, entry)
    return entry, coordinator, FakeStick.instances[0]


async def _call(hass, service: str, code: str) -> None:
    await hass.services.async_call(
        "cover",
        service,
        {"entity_id": entity_id(hass, "cover", f"duofern_{code}")},
        blocking=True,
    )


async def _press(hass, code: str, kind: str) -> None:
    await hass.services.async_call(
        "button",
        "press",
        {"entity_id": entity_id(hass, "button", f"duofern_{code}_{kind}")},
        blocking=True,
    )


def _cover_state(hass, code: str) -> str:
    return hass.states.get(entity_id(hass, "cover", f"duofern_{code}")).state


# ---------------------------------------------------------------------------
# _cover_move_expected: rules
# ---------------------------------------------------------------------------

BASE = {
    "position": 50,
    "dawnAutomatic": "on",
    "duskAutomatic": "on",
    "manualMode": "off",
    "sunMode": "off",
    "sunPosition": 23,
}


@pytest.mark.parametrize(
    ("changes", "cmd", "expected"),
    [
        # FHEM: up / down only when not already in the end position
        ({"position": 50}, "up", (True, False)),
        ({"position": 0}, "up", (False, True)),
        ({"position": 50}, "down", (True, False)),
        ({"position": 100}, "down", (False, True)),
        # FHEM: dawn / dusk also need dawnAutomatic / duskAutomatic
        ({"position": 100}, "dawn", (True, False)),
        ({"position": 0}, "dawn", (False, True)),
        ({"position": 100, "dawnAutomatic": "off"}, "dawn", (False, False)),
        ({"position": 0}, "dusk", (True, False)),
        ({"position": 100}, "dusk", (False, True)),
        ({"position": 0, "duskAutomatic": "off"}, "dusk", (False, False)),
        # FHEM default "on" for a missing dawn/duskAutomatic reading
        ({"position": 100, "dawnAutomatic": None}, "dawn", (True, False)),
        # manual mode: dawn/dusk do not move, up/down do
        ({"position": 100, "manualMode": "on"}, "dawn", (False, False)),
        ({"position": 0, "manualMode": "on"}, "dusk", (False, False)),
        ({"position": 100, "manualMode": "on"}, "up", (True, False)),
        # sun mode: dawn at the sun position does not move (77 = 100 - 23)
        ({"position": 77, "sunMode": "on"}, "dawn", (False, True)),
        ({"position": 100, "sunMode": "on"}, "dawn", (True, False)),
        ({"position": 77, "sunMode": "off"}, "dawn", (True, False)),
        # sun mode: dusk at the sun position moves on to closed
        ({"position": 77, "sunMode": "on"}, "dusk", (True, False)),
        # sun mode does not change plain up
        ({"position": 77, "sunMode": "on"}, "up", (True, False)),
        # unknown position: never moving, never at target (FHEM position -1)
        ({"position": None}, "up", (False, False)),
        ({"position": None}, "dusk", (False, False)),
        ({"position": 77, "sunMode": "on", "sunPosition": None}, "dawn", (True, False)),
    ],
)
def test_cover_move_expected(changes, cmd, expected) -> None:
    readings = {**BASE, **changes}
    readings = {k: v for k, v in readings.items() if v is not None}
    assert _cover_move_expected(readings, cmd) == expected


def test_real_frames_decode_as_expected() -> None:
    """The derived frames carry the readings the tests rely on."""
    from custom_components.duofern.protocol import DuoFernDecoder

    def r(frame):
        return DuoFernDecoder.parse_status(bytearray.fromhex(frame)).readings

    assert r(ROLLOTRON_CLOSED)["position"] == 100
    assert r(ROLLOTRON_CLOSED)["sunPosition"] == 23
    at_sun = r(ROLLOTRON_AT_SUN)
    assert (at_sun["position"], at_sun["sunMode"], at_sun["sunPosition"]) == (
        77,
        "on",
        23,
    )
    manual = r(ROLLOTRON_OPEN_MANUAL)
    assert (manual["position"], manual["manualMode"]) == (0, "on")
    assert r(ROLLOTRON_CLOSED_NO_DAWN)["dawnAutomatic"] == "off"
    assert r(ROHRMOTOR_CLOSED)["position"] == 100
    assert r(ROHRMOTOR_MOVING_17)["position"] == 17
    assert r(ROHRMOTOR_MOVING_17)["moving"] == "stop"


# ---------------------------------------------------------------------------
# Through Home Assistant: moving state, commands sent, skip option
# ---------------------------------------------------------------------------


async def test_close_closed_cover_sends_but_does_not_show_closing(
    hass: HomeAssistant,
) -> None:
    """The case of 2026-12-08: close sent to a closed cover stayed 'closing'."""
    async with fake_stick():
        entry, coordinator, stick = await _setup(hass)
        feed(coordinator, ROLLOTRON_CLOSED)
        await hass.async_block_till_done()

        await _call(hass, "close_cover", ROLLOTRON)
        assert _cmd(stick.sent[-1]).startswith(DOWN)
        assert _cover_state(hass, ROLLOTRON) == "closed"

        await _press(hass, ROLLOTRON, "dusk")
        assert _cmd(stick.sent[-1]).startswith(DUSK)
        assert _cover_state(hass, ROLLOTRON) == "closed"

        await _call(hass, "open_cover", ROLLOTRON)
        assert _cmd(stick.sent[-1]).startswith(UP)
        assert _cover_state(hass, ROLLOTRON) == "opening"
        await unload_entry(hass, entry)


async def test_open_open_cover_does_not_show_opening(hass: HomeAssistant) -> None:
    """The Siri case of 2026-12-09: open sent to an open cover."""
    async with fake_stick():
        entry, coordinator, stick = await _setup(hass)
        feed(coordinator, ROLLOTRON_OPEN_MANUAL)
        await hass.async_block_till_done()

        await _call(hass, "open_cover", ROLLOTRON)
        await _press(hass, ROLLOTRON, "dawn")
        assert _cover_state(hass, ROLLOTRON) == "open"
        # manual mode: dusk is sent, but the cover does not move
        await _press(hass, ROLLOTRON, "dusk")
        assert _cmd(stick.sent[-1]).startswith(DUSK)
        assert _cover_state(hass, ROLLOTRON) == "open"
        await unload_entry(hass, entry)


async def test_dawn_at_sun_position_with_sun_mode(hass: HomeAssistant) -> None:
    """Dawn with sun mode on at the sun position: no movement (2026-12-09)."""
    async with fake_stick():
        entry, coordinator, stick = await _setup(hass)
        feed(coordinator, ROLLOTRON_AT_SUN)
        await hass.async_block_till_done()
        state_before = _cover_state(hass, ROLLOTRON)

        await _press(hass, ROLLOTRON, "dawn")
        assert _cmd(stick.sent[-1]).startswith(DAWN)
        assert _cover_state(hass, ROLLOTRON) == state_before

        await _press(hass, ROLLOTRON, "dusk")
        assert _cover_state(hass, ROLLOTRON) == "closing"
        await unload_entry(hass, entry)


async def test_dawn_with_dawn_automatic_off(hass: HomeAssistant) -> None:
    async with fake_stick():
        entry, coordinator, stick = await _setup(hass)
        feed(coordinator, ROLLOTRON_CLOSED_NO_DAWN)
        await hass.async_block_till_done()

        await _press(hass, ROLLOTRON, "dawn")
        assert _cmd(stick.sent[-1]).startswith(DAWN)
        assert _cover_state(hass, ROLLOTRON) == "closed"
        await unload_entry(hass, entry)


async def test_unknown_position_sends_without_moving(hass: HomeAssistant) -> None:
    """No status yet: the command is sent, no moving state (FHEM position -1)."""
    async with fake_stick():
        entry, coordinator, stick = await _setup(hass, skip=True)
        sent_before = len(stick.sent)
        await _call(hass, "close_cover", ROHRMOTOR)
        assert len(stick.sent) == sent_before + 1
        assert _cmd(stick.sent[-1]).startswith(DOWN)
        assert coordinator.data.devices[ROHRMOTOR].status.moving == "stop"
        await unload_entry(hass, entry)


async def test_skip_option_does_not_send_at_target(hass: HomeAssistant) -> None:
    async with fake_stick():
        entry, coordinator, stick = await _setup(hass, skip=True)
        feed(coordinator, ROHRMOTOR_CLOSED)
        feed(coordinator, ROLLOTRON_AT_SUN)
        await hass.async_block_till_done()
        sent_before = len(stick.sent)

        await _call(hass, "close_cover", ROHRMOTOR)
        await _press(hass, ROHRMOTOR, "dusk")
        await _press(hass, ROLLOTRON, "dawn")  # at sun position, sun mode on
        assert len(stick.sent) == sent_before
        assert _cover_state(hass, ROHRMOTOR) == "closed"

        # not at the target: sent as before
        await _call(hass, "open_cover", ROHRMOTOR)
        await _press(hass, ROLLOTRON, "dusk")
        assert [_cmd(f)[:8] for f in stick.sent[sent_before:]] == [
            UP + "0000",
            DUSK,
        ]
        assert _cover_state(hass, ROHRMOTOR) == "opening"
        await unload_entry(hass, entry)


async def test_skip_option_keeps_flag_based_commands(hass: HomeAssistant) -> None:
    """dawnAutomatic off / manual mode are not 'at target': still sent."""
    async with fake_stick():
        entry, coordinator, stick = await _setup(hass, skip=True)
        feed(coordinator, ROLLOTRON_CLOSED_NO_DAWN)
        await hass.async_block_till_done()
        sent_before = len(stick.sent)
        await _press(hass, ROLLOTRON, "dawn")
        assert len(stick.sent) == sent_before + 1
        await unload_entry(hass, entry)


async def test_dusk_on_switch_actor_unchanged(hass: HomeAssistant) -> None:
    """Dusk on a switch actor (no cover): sent, behaviour as before."""
    async with fake_stick():
        entry = make_entry(hass, ["46A1B2"])
        hass.config_entries.async_update_entry(
            entry, options={CONF_SKIP_COVER_AT_TARGET: True}
        )
        coordinator = await setup_entry(hass, entry)
        stick = FakeStick.instances[0]
        await _press(hass, "46A1B2", "dusk")
        assert _cmd(stick.sent[-1]).startswith(DUSK)
        assert coordinator.data.devices["46A1B2"].status.moving == "down"
        await unload_entry(hass, entry)


# ---------------------------------------------------------------------------
# Cover status poll after a command ACK
# ---------------------------------------------------------------------------


async def test_cover_polled_after_ack_until_status(hass: HomeAssistant) -> None:
    """CC without an end-of-movement frame: the cover is polled; a status ends it."""
    async with fake_stick(cover_status_timeout=0.05):
        entry, coordinator, stick = await _setup(hass)
        feed(coordinator, ROHRMOTOR_CLOSED)
        await hass.async_block_till_done()

        await _call(hass, "open_cover", ROHRMOTOR)
        assert _cover_state(hass, ROHRMOTOR) == "opening"
        sent_before = len(stick.sent)
        feed(coordinator, stick_ack("810003CC", ROHRMOTOR))
        await asyncio.sleep(0.08)
        polls = [f for f in stick.sent[sent_before:] if f.startswith(STATUS_REQUEST)]
        assert polls and polls[0].endswith(f"{ROHRMOTOR}01")

        # The cover answers: loop ends, state follows the frame.
        feed(coordinator, ROHRMOTOR_CLOSED)
        await hass.async_block_till_done()
        count = len(stick.sent)
        await asyncio.sleep(0.15)
        assert len(stick.sent) == count
        assert _cover_state(hass, ROHRMOTOR) == "closed"
        await unload_entry(hass, entry)


async def test_cover_poll_not_needed_when_end_frame_arrives(
    hass: HomeAssistant,
) -> None:
    """End-of-movement frame before the interval: no poll is sent."""
    async with fake_stick(cover_status_timeout=0.1):
        entry, coordinator, stick = await _setup(hass)
        feed(coordinator, ROLLOTRON_OPEN_MANUAL)
        await hass.async_block_till_done()
        await _call(hass, "close_cover", ROLLOTRON)
        sent_before = len(stick.sent)
        feed(coordinator, stick_ack("810003CC", ROLLOTRON))
        feed(coordinator, ROLLOTRON_CLOSED)
        await asyncio.sleep(0.25)
        assert not [
            f for f in stick.sent[sent_before:] if f.startswith(STATUS_REQUEST)
        ]
        assert _cover_state(hass, ROLLOTRON) == "closed"
        await unload_entry(hass, entry)


async def test_cover_poll_uses_cover_interval_not_status_timeout(
    hass: HomeAssistant,
) -> None:
    """Covers wait COVER_STATUS_TIMEOUT, not the 30 s STATUS_TIMEOUT."""
    async with fake_stick(status_timeout=0.02, cover_status_timeout=36000):
        entry, coordinator, stick = await _setup(hass)
        feed(coordinator, ROHRMOTOR_CLOSED)
        await hass.async_block_till_done()
        await _call(hass, "open_cover", ROHRMOTOR)
        sent_before = len(stick.sent)
        feed(coordinator, stick_ack("810003CC", ROHRMOTOR))
        await asyncio.sleep(0.1)
        assert not [
            f for f in stick.sent[sent_before:] if f.startswith(STATUS_REQUEST)
        ]
        await unload_entry(hass, entry)


# ---------------------------------------------------------------------------
# BB on a cover
# ---------------------------------------------------------------------------


async def test_bb_while_moving_uses_cover_interval(hass: HomeAssistant) -> None:
    """BB after a movement command: poll with the cover interval, not 30 s."""
    async with fake_stick(status_timeout=0.02, cover_status_timeout=0.3):
        entry, coordinator, stick = await _setup(hass)
        feed(coordinator, ROHRMOTOR_CLOSED)
        await hass.async_block_till_done()
        await _call(hass, "open_cover", ROHRMOTOR)
        assert _cover_state(hass, ROHRMOTOR) == "opening"
        sent_before = len(stick.sent)
        feed(coordinator, stick_ack("810100BB", ROHRMOTOR))
        await asyncio.sleep(0.15)
        assert not [
            f for f in stick.sent[sent_before:] if f.startswith(STATUS_REQUEST)
        ]
        await asyncio.sleep(0.3)
        assert [f for f in stick.sent[sent_before:] if f.startswith(STATUS_REQUEST)]
        await unload_entry(hass, entry)


async def test_bb_without_movement_keeps_status_timeout(hass: HomeAssistant) -> None:
    """BB while the cover is not moving: polled after STATUS_TIMEOUT as before."""
    async with fake_stick(status_timeout=0.05, cover_status_timeout=36000):
        entry, coordinator, stick = await _setup(hass)
        feed(coordinator, ROHRMOTOR_CLOSED)
        await hass.async_block_till_done()
        await _call(hass, "close_cover", ROHRMOTOR)  # already closed: no moving
        sent_before = len(stick.sent)
        feed(coordinator, stick_ack("810100BB", ROHRMOTOR))
        await asyncio.sleep(0.15)
        assert [f for f in stick.sent[sent_before:] if f.startswith(STATUS_REQUEST)]
        await unload_entry(hass, entry)


async def test_bb_on_switch_actor_keeps_status_timeout(hass: HomeAssistant) -> None:
    """A switch actor with the old moving state from dusk is not a cover."""
    async with fake_stick(status_timeout=0.05, cover_status_timeout=36000):
        entry = make_entry(hass, ["46A1B2"])
        coordinator = await setup_entry(hass, entry)
        stick = FakeStick.instances[0]
        await _press(hass, "46A1B2", "dusk")
        sent_before = len(stick.sent)
        feed(coordinator, stick_ack("810100BB", "46A1B2"))
        await asyncio.sleep(0.15)
        assert [f for f in stick.sent[sent_before:] if f.startswith(STATUS_REQUEST)]
        await unload_entry(hass, entry)
