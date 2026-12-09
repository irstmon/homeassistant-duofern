"""Switch platform for DuoFern switch actors and automation toggle switches.

Two types of switch entities are created:

1. Device Switch entities (main switches, no entity_category):
   Devices: 0x43 Universalaktor (2ch), 0x46 Steckdosenaktor, 0x71 Troll Lichtmodus
   These are the primary on/off control for the device.

2. Automation Toggle switches (entity_category=CONFIG):
   Created for ALL actuators (covers, switches, dimmers).
   Each automation flag from %commands in 30_DUOFERN.pm becomes its own
   Switch entity in the device's "Configuration" section:
     manualMode, timeAutomatic, dawnAutomatic, duskAutomatic, sunAutomatic,
     ventilatingMode, windAutomatic, rainAutomatic, windMode, rainMode,
     reversal, blindsMode, tiltInSunPos, tiltInVentPos, tiltAfterMoveLevel,
     tiltAfterStopDown, sunMode, stairwellFunction, intermediateMode,
     saveIntermediateOnStop, 10minuteAlarm, 2000cycleAlarm, backJump

   manualMode:
     When turned ON — the device suspends ALL its own automations internally.
     No HA involvement needed; the device handles this completely.
     When turned OFF — the device re-enables its previously active automations.
     From 30_DUOFERN.pm %commands:
       manualMode => {on => "080600FD000000000000", off => "080600FE000000000000"}

From 30_DUOFERN.pm:
  %sets = (%setsSwitchActor, %setsPair)      if ^43....(01|02)
  %sets = (%setsBasic, %setsSwitchActor)     if ^(46|71)....
  All on/off automation flags use the FD=on / FE=off byte pattern.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import (
    SwitchDeviceClass,
    SwitchEntity,
    SwitchEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import DuoFernConfigEntry
from .const import ALL_COVER_TYPES, DOMAIN, TROLL_COVER_TYPES
from .coordinator import DuoFernCoordinator, DuoFernDeviceState
from .entity import DuoFernEntity, device_description, device_link

_LOGGER = logging.getLogger(__name__)

# ALL_COVER_TYPES and TROLL_COVER_TYPES are imported from const.py to avoid
# duplication with number.py. Local aliases for readability within this module.
_ALL_COVERS = ALL_COVER_TYPES
_TROLL_TYPES = TROLL_COVER_TYPES
_SWITCH_TYPES = frozenset({0x43, 0x46, 0x71})
_DIMMER_TYPES = frozenset({0x48, 0x4A})
_ALL_ACTUATORS = _ALL_COVERS | _SWITCH_TYPES | _DIMMER_TYPES


# ===========================================================================
# Automation toggle switch descriptions
# ===========================================================================


@dataclass(frozen=True)
class DuoFernAutomationSwitchDescription(SwitchEntityDescription):
    """Describes an on/off automation toggle switch (CONFIG category)."""

    reading_key: str = ""
    automation_name: str = ""
    device_types: frozenset[int] = frozenset()
    # When set, only create this entity for devices whose channel matches.
    # None (default) means "any channel / non-channel device" → no change in
    # behaviour for all existing descriptions that don't set this field.
    # Used exclusively to separate Umweltsensor 0x69 channel "00" (weather
    # station config) from channel "01" (actor automation flags).
    channel_filter: str | None = None


AUTOMATION_SWITCH_DESCRIPTIONS: tuple[DuoFernAutomationSwitchDescription, ...] = (
    DuoFernAutomationSwitchDescription(
        key="manualMode",
        reading_key="manualMode",
        automation_name="manualMode",
        translation_key="manual_mode",
        name="Manual Mode",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:account-cog",
        device_types=_ALL_ACTUATORS | frozenset({0xE1, 0x73}),
    ),
    DuoFernAutomationSwitchDescription(
        key="timeAutomatic",
        reading_key="timeAutomatic",
        automation_name="timeAutomatic",
        translation_key="time_automatic",
        name="Time Automatic",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:clock-check",
        device_types=_ALL_ACTUATORS | frozenset({0xE1, 0x73}),
    ),
    DuoFernAutomationSwitchDescription(
        key="dawnAutomatic",
        reading_key="dawnAutomatic",
        automation_name="dawnAutomatic",
        translation_key="dawn_automatic",
        name="Dawn Automatic",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:weather-sunset-up",
        device_types=_ALL_ACTUATORS - frozenset({0x4E}),
    ),
    DuoFernAutomationSwitchDescription(
        key="duskAutomatic",
        reading_key="duskAutomatic",
        automation_name="duskAutomatic",
        translation_key="dusk_automatic",
        name="Dusk Automatic",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:weather-sunset-down",
        device_types=_ALL_ACTUATORS - frozenset({0x4E}),
    ),
    DuoFernAutomationSwitchDescription(
        key="sunAutomatic",
        reading_key="sunAutomatic",
        automation_name="sunAutomatic",
        translation_key="sun_automatic",
        name="Sun Automatic",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:white-balance-sunny",
        device_types=_ALL_ACTUATORS - frozenset({0x4E}),
    ),
    DuoFernAutomationSwitchDescription(
        key="sunMode",
        reading_key="sunMode",
        automation_name="sunMode",
        translation_key="sun_mode",
        name="Sun Mode",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:sun-thermometer",
        device_types=_ALL_ACTUATORS - frozenset({0x4E}),
    ),
    DuoFernAutomationSwitchDescription(
        key="ventilatingMode",
        reading_key="ventilatingMode",
        automation_name="ventilatingMode",
        translation_key="ventilating_mode",
        name="Ventilating Mode",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:air-filter",
        device_types=_ALL_COVERS - frozenset({0x4E}),
    ),
    DuoFernAutomationSwitchDescription(
        key="windAutomatic",
        reading_key="windAutomatic",
        automation_name="windAutomatic",
        translation_key="wind_automatic",
        name="Wind Automatic",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:weather-windy",
        device_types=_TROLL_TYPES,
    ),
    DuoFernAutomationSwitchDescription(
        key="rainAutomatic",
        reading_key="rainAutomatic",
        automation_name="rainAutomatic",
        translation_key="rain_automatic",
        name="Rain Automatic",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:weather-rainy",
        device_types=_TROLL_TYPES,
    ),
    DuoFernAutomationSwitchDescription(
        key="windMode",
        reading_key="windMode",
        automation_name="windMode",
        translation_key="wind_mode",
        name="Wind Mode",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:weather-windy",
        device_types=_TROLL_TYPES,
    ),
    DuoFernAutomationSwitchDescription(
        key="rainMode",
        reading_key="rainMode",
        automation_name="rainMode",
        translation_key="rain_mode",
        name="Rain Mode",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:weather-rainy",
        device_types=_TROLL_TYPES,
    ),
    DuoFernAutomationSwitchDescription(
        key="reversal",
        reading_key="reversal",
        automation_name="reversal",
        translation_key="reversal",
        name="Reversal",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:swap-vertical",
        device_types=_TROLL_TYPES,
    ),
    DuoFernAutomationSwitchDescription(
        key="blindsMode",
        reading_key="blindsMode",
        automation_name="blindsMode",
        translation_key="blinds_mode",
        name="Blinds Mode",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:blinds",
        device_types=frozenset({0x42, 0x4B, 0x4C, 0x70}),
    ),
    DuoFernAutomationSwitchDescription(
        key="tiltInSunPos",
        reading_key="tiltInSunPos",
        automation_name="tiltInSunPos",
        translation_key="tilt_in_sun_pos",
        name="Tilt In Sun Position",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:blinds",
        device_types=frozenset({0x42, 0x4B, 0x4C, 0x70}),
    ),
    DuoFernAutomationSwitchDescription(
        key="tiltInVentPos",
        reading_key="tiltInVentPos",
        automation_name="tiltInVentPos",
        translation_key="tilt_in_vent_pos",
        name="Tilt In Vent Position",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:blinds",
        device_types=frozenset({0x42, 0x4B, 0x4C, 0x70}),
    ),
    DuoFernAutomationSwitchDescription(
        key="tiltAfterMoveLevel",
        reading_key="tiltAfterMoveLevel",
        automation_name="tiltAfterMoveLevel",
        translation_key="tilt_after_move_level",
        name="Tilt After Move Level",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:blinds",
        device_types=frozenset({0x42, 0x4B, 0x4C, 0x70}),
    ),
    DuoFernAutomationSwitchDescription(
        key="tiltAfterStopDown",
        reading_key="tiltAfterStopDown",
        automation_name="tiltAfterStopDown",
        translation_key="tilt_after_stop_down",
        name="Tilt After Stop Down",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:blinds",
        device_types=frozenset({0x42, 0x4B, 0x4C, 0x70}),
    ),
    DuoFernAutomationSwitchDescription(
        key="modeChange",
        reading_key="modeChange",
        automation_name="modeChange",
        translation_key="mode_change",
        name="Mode Change",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:toggle-switch",
        device_types=frozenset({0x43, 0x46, 0x71, 0x48, 0x4A}),
    ),
    DuoFernAutomationSwitchDescription(
        key="stairwellFunction",
        reading_key="stairwellFunction",
        automation_name="stairwellFunction",
        translation_key="stairwell_function",
        name="Stairwell Function",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:stairs",
        device_types=_SWITCH_TYPES | _DIMMER_TYPES,
    ),
    DuoFernAutomationSwitchDescription(
        key="intermediateMode",
        reading_key="intermediateMode",
        automation_name="intermediateMode",
        translation_key="intermediate_mode",
        name="Intermediate Mode",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:brightness-6",
        device_types=_DIMMER_TYPES,
    ),
    DuoFernAutomationSwitchDescription(
        key="saveIntermediateOnStop",
        reading_key="saveIntermediateOnStop",
        automation_name="saveIntermediateOnStop",
        translation_key="save_intermediate_on_stop",
        name="Save Intermediate On Stop",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:content-save",
        device_types=_DIMMER_TYPES,
    ),
    DuoFernAutomationSwitchDescription(
        key="10minuteAlarm",
        reading_key="10minuteAlarm",
        automation_name="10minuteAlarm",
        translation_key="ten_minute_alarm",
        name="10 Minute Alarm",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:alarm",
        device_types=frozenset({0x4E}),
    ),
    DuoFernAutomationSwitchDescription(
        key="2000cycleAlarm",
        reading_key="2000cycleAlarm",
        automation_name="2000cycleAlarm",
        translation_key="two_thousand_cycle_alarm",
        name="2000 Cycle Alarm",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:counter",
        device_types=frozenset({0x4E}),
    ),
    DuoFernAutomationSwitchDescription(
        key="backJump",
        reading_key="backJump",
        automation_name="backJump",
        translation_key="back_jump",
        name="Back Jump",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:undo",
        device_types=frozenset({0x4E}),
    ),
    # Umweltsensor channel "00" (weather station): config switches
    # These come from the getConfig register decode (reg6/reg7) and must
    # only appear on the "00" sub-channel, never on the "01" actor channel.
    DuoFernAutomationSwitchDescription(
        key="DCF",
        reading_key="DCF",
        automation_name="DCF",
        translation_key="dcf",
        name="DCF Time Sync",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:antenna",
        device_types=frozenset({0x69}),
        channel_filter="00",
    ),
    DuoFernAutomationSwitchDescription(
        key="triggerRain",
        reading_key="triggerRain",
        automation_name="triggerRain",
        translation_key="trigger_rain",
        name="Trigger Rain",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:weather-rainy",
        device_types=frozenset({0x69}),
        channel_filter="00",
    ),
    # Umweltsensor channel "01" (actor): automation flags
    # From 30_DUOFERN.pm %setsUmweltsensor01 — identical semantics to the
    # same flags on Troll covers (same FD/FE command byte pattern).
    DuoFernAutomationSwitchDescription(
        key="windAutomatic",
        reading_key="windAutomatic",
        automation_name="windAutomatic",
        translation_key="wind_automatic",
        name="Wind Automatic",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:weather-windy",
        device_types=frozenset({0x69}),
        channel_filter="01",
    ),
    DuoFernAutomationSwitchDescription(
        key="rainAutomatic",
        reading_key="rainAutomatic",
        automation_name="rainAutomatic",
        translation_key="rain_automatic",
        name="Rain Automatic",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:weather-rainy",
        device_types=frozenset({0x69}),
        channel_filter="01",
    ),
    DuoFernAutomationSwitchDescription(
        key="windMode",
        reading_key="windMode",
        automation_name="windMode",
        translation_key="wind_mode",
        name="Wind Mode",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:weather-windy",
        device_types=frozenset({0x69}),
        channel_filter="01",
    ),
    DuoFernAutomationSwitchDescription(
        key="rainMode",
        reading_key="rainMode",
        automation_name="rainMode",
        translation_key="rain_mode",
        name="Rain Mode",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:weather-rainy",
        device_types=frozenset({0x69}),
        channel_filter="01",
    ),
    DuoFernAutomationSwitchDescription(
        key="reversal",
        reading_key="reversal",
        automation_name="reversal",
        translation_key="reversal",
        name="Reversal",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:swap-vertical",
        device_types=frozenset({0x69}),
        channel_filter="01",
    ),
    # Umweltsensor channel "01" (actor): setsDefaultRollerShutter automation flags.
    # From 30_DUOFERN.pm line 624:
    #   %sets = (%setsDefaultRollerShutter, %setsUmweltsensor01, %setsPair)
    #           if ($hash->{CODE} =~ /^69....01/);
    # The actor sub-channel behaves like a Rohrmotor/Troll cover — the same
    # command frames apply (async_set_automation uses FD/FE byte pattern
    # via %commands in 30_DUOFERN.pm, identical for all format-23a covers).
    DuoFernAutomationSwitchDescription(
        key="manualMode_umwelt01",
        reading_key="manualMode",
        automation_name="manualMode",
        translation_key="manual_mode",
        name="Manual Mode",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:hand-back-right",
        device_types=frozenset({0x69}),
        channel_filter="01",
    ),
    DuoFernAutomationSwitchDescription(
        key="timeAutomatic_umwelt01",
        reading_key="timeAutomatic",
        automation_name="timeAutomatic",
        translation_key="time_automatic",
        name="Time Automatic",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:clock-automatic",
        device_types=frozenset({0x69}),
        channel_filter="01",
    ),
    DuoFernAutomationSwitchDescription(
        key="dawnAutomatic_umwelt01",
        reading_key="dawnAutomatic",
        automation_name="dawnAutomatic",
        translation_key="dawn_automatic",
        name="Dawn Automatic",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:weather-sunset-up",
        device_types=frozenset({0x69}),
        channel_filter="01",
    ),
    DuoFernAutomationSwitchDescription(
        key="duskAutomatic_umwelt01",
        reading_key="duskAutomatic",
        automation_name="duskAutomatic",
        translation_key="dusk_automatic",
        name="Dusk Automatic",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:weather-sunset-down",
        device_types=frozenset({0x69}),
        channel_filter="01",
    ),
    DuoFernAutomationSwitchDescription(
        key="sunAutomatic_umwelt01",
        reading_key="sunAutomatic",
        automation_name="sunAutomatic",
        translation_key="sun_automatic",
        name="Sun Automatic",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:weather-sunny",
        device_types=frozenset({0x69}),
        channel_filter="01",
    ),
    DuoFernAutomationSwitchDescription(
        key="sunMode_umwelt01",
        reading_key="sunMode",
        automation_name="sunMode",
        translation_key="sun_mode",
        name="Sun Mode",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:white-balance-sunny",
        device_types=frozenset({0x69}),
        channel_filter="01",
    ),
    DuoFernAutomationSwitchDescription(
        key="ventilatingMode_umwelt01",
        reading_key="ventilatingMode",
        automation_name="ventilatingMode",
        translation_key="ventilating_mode",
        name="Ventilating Mode",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:air-filter",
        device_types=frozenset({0x69}),
        channel_filter="01",
    ),
    # windowContact for HSA (Heizkörperantrieb)
    DuoFernAutomationSwitchDescription(
        key="windowContact",
        reading_key="windowContact",
        automation_name="windowContact",
        translation_key="window_contact_automatic",
        name="Window Contact Automatic",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:window-open",
        device_types=frozenset({0xE1}),
    ),
    # --- 0x65 (Bewegungsmelder) / 0x74 (Wandtaster 6fach 230V) channel "01" ---
    # Separate, dedicated descriptions rather than adding 0x65/0x74 to the
    # existing broad entries above: those are matched purely by device_type
    # int with channel_filter=None (no restriction), so mixing in a
    # channel-carrying device type there would incorrectly apply to BOTH of
    # its channels. From 30_DUOFERN.pm:
    #   %sets = (%setsSwitchActor, %setsPair) if ($hash->{CODE} =~ /^(65|74)....01/);
    # %setsSwitchActor: getStatus, on, off, dawnAutomatic, duskAutomatic,
    # manualMode, sunAutomatic, timeAutomatic, sunMode, modeChange,
    # stairwellFunction, stairwellTime, dusk, dawn. getStatus/on/off are
    # handled elsewhere (button.py / DuoFernSwitch); dusk/dawn become
    # buttons (see button.py); stairwellTime is a Number, not a Switch
    # (see number.py). The remaining 7 boolean flags are below.
    DuoFernAutomationSwitchDescription(
        key="dawnAutomatic",
        reading_key="dawnAutomatic",
        automation_name="dawnAutomatic",
        translation_key="dawn_automatic",
        name="Dawn Automatic",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:weather-sunset-up",
        device_types=frozenset({0x65, 0x74}),
        channel_filter="01",
    ),
    DuoFernAutomationSwitchDescription(
        key="duskAutomatic",
        reading_key="duskAutomatic",
        automation_name="duskAutomatic",
        translation_key="dusk_automatic",
        name="Dusk Automatic",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:weather-sunset-down",
        device_types=frozenset({0x65, 0x74}),
        channel_filter="01",
    ),
    DuoFernAutomationSwitchDescription(
        key="manualMode",
        reading_key="manualMode",
        automation_name="manualMode",
        translation_key="manual_mode",
        name="Manual Mode",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:account-cog",
        device_types=frozenset({0x65, 0x74}),
        channel_filter="01",
    ),
    DuoFernAutomationSwitchDescription(
        key="sunAutomatic",
        reading_key="sunAutomatic",
        automation_name="sunAutomatic",
        translation_key="sun_automatic",
        name="Sun Automatic",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:white-balance-sunny",
        device_types=frozenset({0x65, 0x74}),
        channel_filter="01",
    ),
    DuoFernAutomationSwitchDescription(
        key="timeAutomatic",
        reading_key="timeAutomatic",
        automation_name="timeAutomatic",
        translation_key="time_automatic",
        name="Time Automatic",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:clock-check",
        device_types=frozenset({0x65, 0x74}),
        channel_filter="01",
    ),
    DuoFernAutomationSwitchDescription(
        key="sunMode",
        reading_key="sunMode",
        automation_name="sunMode",
        translation_key="sun_mode",
        name="Sun Mode",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:sun-thermometer",
        device_types=frozenset({0x65, 0x74}),
        channel_filter="01",
    ),
    DuoFernAutomationSwitchDescription(
        key="modeChange",
        reading_key="modeChange",
        automation_name="modeChange",
        translation_key="mode_change",
        name="Mode Change",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:toggle-switch",
        device_types=frozenset({0x65, 0x74}),
        channel_filter="01",
    ),
    DuoFernAutomationSwitchDescription(
        key="stairwellFunction",
        reading_key="stairwellFunction",
        automation_name="stairwellFunction",
        translation_key="stairwell_function",
        name="Stairwell Function",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:stairs",
        device_types=frozenset({0x65, 0x74}),
        channel_filter="01",
    ),
)

# Readings only shown as attributes — not as separate switch entities
_SKIP_AS_ATTRIBUTE = {"level"}


# ===========================================================================
# async_setup_entry
# ===========================================================================


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DuoFernConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up DuoFern switch and automation-toggle entities."""
    coordinator: DuoFernCoordinator = entry.runtime_data

    entities: list[SwitchEntity] = []

    for hex_code, device_state in coordinator.data.devices.items():
        dev_type = device_state.device_code.device_type
        # Channel-aware device code — needed so is_switch/is_remote can
        # distinguish 0x65/0x74's channel "01" (actor, IS a switch) from
        # channel "00" (sensor events, NOT a switch). For every other
        # device_state.channel is None, so dc is identical to
        # device_state.device_code and behaviour is unchanged.
        dc = (
            device_state.device_code.with_channel(device_state.channel)
            if device_state.channel
            else device_state.device_code
        )

        # 1. Device on/off switches
        if dc.is_switch:
            entities.append(
                DuoFernSwitch(
                    coordinator=coordinator,
                    device_state=device_state,
                    hex_code=hex_code,
                )
            )
            _LOGGER.debug("Adding switch entity for device %s", hex_code)

        # 2. Automation toggle switches (CONFIG) for actuators only
        if not dc.is_remote and not dc.is_env_sensor:
            for desc in AUTOMATION_SWITCH_DESCRIPTIONS:
                if dev_type in desc.device_types:
                    # channel_filter=None → no restriction (all existing descriptions).
                    # channel_filter set → only create for the matching sub-channel.
                    # Used for 0x69 Umweltsensor (channel "00" config vs "01" actor
                    # switches) and for 0x65/0x74 (channel "01" actor only — see
                    # the dedicated descriptions below).
                    if (
                        desc.channel_filter is None
                        or device_state.channel == desc.channel_filter
                    ):
                        entities.append(
                            DuoFernAutomationSwitch(
                                coordinator, device_state, hex_code, desc
                            )
                        )

        # 3. Per-cover option "timer flag for move commands" (Home Assistant
        # only). dc is channel-aware, so the Umweltsensor gets it on its
        # channel "01" actor only.
        if dc.is_cover:
            entities.append(
                DuoFernCoverTimerFlagSwitch(coordinator, device_state, hex_code)
            )

        # 3b. Boost switch for 0xE1 Heizkörperantrieb
        if dev_type == 0xE1:
            entities.append(DuoFernBoostSwitch(coordinator, device_state, hex_code))

        # 4. Structured trigger GUI — Umweltsensor 0x69 channel "00".
        # "Aktiv"/"nutzen" toggles for each trigger group's currently
        # selected Grenzwert. See coordinator.py's "Structured per-Grenzwert
        # GUI" section for the data model these read/write against.
        if dev_type == 0x69 and device_state.channel == "00":
            for desc in GRENZWERT_SWITCH_DESCRIPTIONS:
                entities.append(
                    DuoFernGrenzwertSwitch(coordinator, device_state, hex_code, desc)
                )

    # Register this platform's unique_ids centrally so __init__.py can
    # remove stale entities from previous integration versions.
    coordinator.data.registered_unique_ids.update(
        ("switch", e._attr_unique_id) for e in entities if hasattr(e, "_attr_unique_id")
    )
    if entities:
        async_add_entities(entities)
        _LOGGER.info("Added %d DuoFern switch entities total", len(entities))


# ===========================================================================
# Device Switch Entity (on/off control)
# ===========================================================================


class DuoFernSwitch(DuoFernEntity, SwitchEntity):
    """A DuoFern switch actor channel as a HA SwitchEntity.

    For the Universalaktor (0x43), hex_code is the 8-char channel code.
    For single-channel devices, hex_code is the 6-char device code.

    From 30_DUOFERN.pm %setsSwitchActor:
      on => "0E03tt00000000000000"
      off => "0E02tt00000000000000"
    """

    _attr_name = None

    def __init__(
        self,
        coordinator: DuoFernCoordinator,
        device_state: DuoFernDeviceState,
        hex_code: str,
    ) -> None:
        super().__init__(coordinator)
        self._hex_code = hex_code
        # Channel-carrying device_code — needed so _set_level (optimistic
        # UI update after a command) can resolve the correct state entry
        # via full_hex. Without this, self._device_code stays channel-less
        # (device_state.device_code never carries one) and full_hex would
        # equal hex, i.e. no fix at all for channelized switches (0x43's
        # channels, and since 2026-08-05 also 0x65/0x74's channel "01").
        # TX (build_switch_command) only reads .raw, so this is harmless
        # for channel-less switch types (0x46/0x71) and for TX generally.
        self._device_code = (
            device_state.device_code.with_channel(device_state.channel)
            if device_state.channel
            else device_state.device_code
        )
        self._channel = device_state.channel
        self._attr_unique_id = f"{DOMAIN}_{hex_code}"
        self._channel_int = int(self._channel, 16) if self._channel else 1

        if self._device_code.device_type in (0x43, 0x46):
            self._attr_device_class = SwitchDeviceClass.OUTLET
        else:
            self._attr_device_class = SwitchDeviceClass.SWITCH

    @property
    def _device_state(self) -> DuoFernDeviceState | None:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.devices.get(self._hex_code)

    @property
    def available(self) -> bool:
        state = self._device_state
        return (
            state is not None
            and state.available
            and self.coordinator.last_update_success
        )

    @property
    def is_on(self) -> bool | None:
        state = self._device_state
        if state is None or state.status.level is None:
            return None
        return state.status.level > 0

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        state = self._device_state
        if state is None:
            return {}
        attrs: dict[str, Any] = {
            k: v
            for k, v in state.status.readings.items()
            if k not in _SKIP_AS_ATTRIBUTE
        }
        if state.status.version:
            attrs["firmware_version"] = state.status.version
        if state.battery_state is not None:
            attrs["battery_state"] = state.battery_state
        if state.battery_percent is not None:
            attrs["battery_level"] = state.battery_percent
        return attrs

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_switch_on(
            self._device_code, channel=self._channel_int
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_switch_off(
            self._device_code, channel=self._channel_int
        )

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info, including firmware version when available."""
        data = self.coordinator.data
        state = data.devices.get(self._hex_code) if data else None
        return device_description(
            self.coordinator,
            self._device_code,
            self._hex_code,
            sw_version=state.status.version if state else None,
        )

    @callback
    def _handle_coordinator_update(self) -> None:
        state = self._device_state
        if state:
            self._sync_device_firmware(self._hex_code, state.status.version)
        self.async_write_ha_state()


# ===========================================================================
# Automation Toggle Switch Entity (CONFIG category)
# ===========================================================================


class DuoFernAutomationSwitch(DuoFernEntity, SwitchEntity, RestoreEntity):
    """A DuoFern automation flag as an on/off SwitchEntity (CONFIG category).

    Appears in the device card's "Configuration" section — separate from
    the main controls. The current state is read from device status readings.

    For most switches, the device reports its state in every status frame.
    windowContact was historically an exception (0xE1 did not include it in
    status frames), but since StatusId 188 was added in const.py, windowContact
    IS now read from the Format-29 frame (chan 01, position 4, bits 5-5).
    RestoreEntity is still used as a fallback for the gap between restart
    and the first live frame.

    NOTE on modeChange / reversal:
    These two switches only have a toggle command in the known protocol —
    async_turn_on and async_turn_off both send the same payload (070C...).
    The displayed is_on state is correct (read from status readings), but
    pressing 'Off' when already Off will toggle the device to On.
    TODO: Capture OTA frames from the original Rademacher app to verify
    whether separate on/off commands exist for these flags.

    manualMode semantics (from 30_DUOFERN.pm):
      When manualMode=on is sent to the device, the device ITSELF suspends
      all its automations internally. HA does not need to track or re-enable
      them. When manualMode=off is sent, the device re-enables its known
      previously-active automations automatically.

      From 30_DUOFERN.pm %commands:
        manualMode => {on => "080600FD000000000000", off => "080600FE000000000000"}
    """

    entity_description: DuoFernAutomationSwitchDescription

    def __init__(
        self,
        coordinator: DuoFernCoordinator,
        device_state: DuoFernDeviceState,
        hex_code: str,
        description: DuoFernAutomationSwitchDescription,
    ) -> None:
        super().__init__(coordinator)
        self._hex_code = hex_code
        # Universalaktor (0x43): the command frame has to carry this entity's
        # channel (FHEM: cc = chanNo), so the coordinator gets the channel-
        # carrying code. Every other device keeps the plain 6-digit code.
        self._device_code = (
            device_state.device_code.with_channel(device_state.channel)
            if device_state.device_code.device_type == 0x43 and device_state.channel
            else device_state.device_code
        )
        self.entity_description = description
        self._attr_unique_id = f"{DOMAIN}_{hex_code}_{description.key}_auto"
        self._attr_device_info = device_link(hex_code)
        # Fallback for readings that never come from the device (windowContact)
        self._restored_is_on: bool | None = None

    async def async_added_to_hass(self) -> None:
        """Restore last known state for readings not reported by device.

        windowContact is never included in the 0xE1 status frame, so without
        restore the switch would always start as 'unknown' (lightning bolt).
        """
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is not None and last_state.state in ("on", "off"):
            self._restored_is_on = last_state.state == "on"

    @property
    def _device_state(self) -> DuoFernDeviceState | None:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.devices.get(self._hex_code)

    @property
    def available(self) -> bool:
        state = self._device_state
        return state is not None and state.available

    @property
    def is_on(self) -> bool | None:
        """Return True if the automation flag is active ('on').

        From 30_DUOFERN.pm: automation readings stored as 'on'/'off' strings
        after the onOff mapping in parse_status().
        """
        state = self._device_state
        if state is None:
            return self._restored_is_on
        val = state.status.readings.get(self.entity_description.reading_key)
        if val is None:
            # Reading not in status frame (e.g. windowContact on 0xE1) —
            # fall back to restored value, or False if never set.
            return self._restored_is_on if self._restored_is_on is not None else False
        live = str(val).lower() in ("on", "1", "true")
        # Keep restored value in sync for next restart
        self._restored_is_on = live
        return live

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable this automation flag (send FD command to device).

        windowContact and modeChange use dedicated coordinator methods.
        DCF and triggerRain on the Umweltsensor are register-based (wCmds in
        30_DUOFERN.pm) — they update the local config register and are pushed
        to the device via the writeConfig button, NOT via a direct command.
        All other automations use the standard FD/FE byte pattern.
        """
        name = self.entity_description.automation_name
        if name == "windowContact":
            await self.coordinator.async_set_window_contact(self._device_code, True)
        elif name == "modeChange":
            await self.coordinator.async_set_mode_change(self._device_code)
        elif name == "DCF":
            await self.coordinator.async_set_umweltsensor_dcf(self._device_code, "on")
        elif name == "triggerRain":
            await self.coordinator.async_set_umweltsensor_trigger_rain(
                self._device_code, "on"
            )
        else:
            await self.coordinator.async_set_automation(self._device_code, name, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable this automation flag (send FE command to device).

        windowContact and modeChange use dedicated coordinator methods.
        DCF and triggerRain on the Umweltsensor are register-based — see
        async_turn_on for details.
        """
        name = self.entity_description.automation_name
        if name == "windowContact":
            await self.coordinator.async_set_window_contact(self._device_code, False)
        elif name == "modeChange":
            await self.coordinator.async_set_mode_change(self._device_code)  # toggle
        elif name == "DCF":
            await self.coordinator.async_set_umweltsensor_dcf(self._device_code, "off")
        elif name == "triggerRain":
            await self.coordinator.async_set_umweltsensor_trigger_rain(
                self._device_code, "off"
            )
        else:
            await self.coordinator.async_set_automation(self._device_code, name, False)

    @callback
    def _handle_coordinator_update(self) -> None:
        state = self._device_state
        if state:
            self._sync_device_firmware(self._hex_code, state.status.version)
        self.async_write_ha_state()


# ===========================================================================
# Cover option — timer flag for move commands
# ===========================================================================


class DuoFernCoverTimerFlagSwitch(DuoFernEntity, SwitchEntity, RestoreEntity):
    """Per-cover option: send up/down/position with the timer flag.

    From 30_DUOFERN.pm: "set <dev> up|down|position <n> timer" sends tt = 01
    instead of 00 in "0701tt...", "0703tt..." and "0707ttnn...". FHEM forum
    (topic 40076, reply #946, 2020-08-13) reports that the device then uses
    its locally set speed. Confirmed on a RolloTron Comfort Master with
    firmware 1.6 (full speed without the flag); other devices and firmware
    versions are untested.

    The option is stored in Home Assistant only (RestoreEntity), nothing is
    sent to the device when it is switched. With the option on the flag is
    always sent; with timeAutomatic off (e.g. manual mode) the device ignores
    the command (DuoFernCoordinator._cover_timer).
    """

    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = "cover_timer_flag"
    _attr_icon = "mdi:timer-cog-outline"

    def __init__(
        self,
        coordinator: DuoFernCoordinator,
        device_state: DuoFernDeviceState,
        hex_code: str,
    ) -> None:
        super().__init__(coordinator)
        self._hex_code = hex_code
        self._attr_unique_id = f"{DOMAIN}_{hex_code}_cover_timer_flag"
        self._attr_device_info = device_link(hex_code)
        self._attr_is_on = False

    async def async_added_to_hass(self) -> None:
        """Restore the option and hand it to the coordinator."""
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is not None and last_state.state == "on":
            self._attr_is_on = True
        self.coordinator.set_cover_timer_flag(self._hex_code, self._attr_is_on)

    async def async_will_remove_from_hass(self) -> None:
        """Disabled or removed entity: the option no longer applies."""
        self.coordinator.set_cover_timer_flag(self._hex_code, False)
        await super().async_will_remove_from_hass()

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable the timer flag for this cover."""
        self._attr_is_on = True
        self.coordinator.set_cover_timer_flag(self._hex_code, True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable the timer flag for this cover."""
        self._attr_is_on = False
        self.coordinator.set_cover_timer_flag(self._hex_code, False)
        self.async_write_ha_state()


# ===========================================================================
# Boost Switch — 0xE1 Heizkörperantrieb
# ===========================================================================


class DuoFernBoostSwitch(DuoFernEntity, SwitchEntity):
    """Boost on/off for Heizkörperantrieb (0xE1) — identical in principle to
    manualMode / timeAutomatic: queued via _schedule_hsa_update("boostActive"),
    sent on the next device check-in, optimistic UI update via readings.

    boostActive is stored in readings["boostActive"] ("on"/"off") and mirrored
    to ParsedStatus.boost_active by parse_status(). Reading it back from
    readings keeps this entity consistent with all other HSA switches.
    """

    _attr_translation_key = "boost"
    _attr_icon = "mdi:radiator"

    def __init__(
        self,
        coordinator: DuoFernCoordinator,
        device_state: DuoFernDeviceState,
        hex_code: str,
    ) -> None:
        super().__init__(coordinator)
        self._hex_code = hex_code
        self._device_code = device_state.device_code
        self._attr_unique_id = f"{DOMAIN}_{hex_code}_boost"
        self._attr_device_info = device_link(hex_code)

    @property
    def _device_state(self) -> DuoFernDeviceState | None:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.devices.get(self._hex_code)

    @property
    def available(self) -> bool:
        state = self._device_state
        return state is not None and state.available

    @property
    def is_on(self) -> bool | None:
        state = self._device_state
        if state is None:
            return None
        return state.status.readings.get("boostActive") == "on"

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_boost(self._device_code, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_boost(self._device_code, False)

    @callback
    def _handle_coordinator_update(self) -> None:
        self.async_write_ha_state()


# ---------------------------------------------------------------------------
# Structured trigger GUI — Umweltsensor 0x69 channel "00"
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class DuoFernGrenzwertSwitchDescription:
    """Describes one 'Aktiv'/'nutzen' toggle for the currently selected
    Grenzwert of a trigger group.

    get_method: coordinator method name, called as get_method(device_code, slot),
      returns a tuple whose element at enabled_index is the on/off bool.
    set_method: coordinator method name, called as
      set_method(device_code, slot, enabled: bool).
    """

    key: str
    translation_key: str
    name: str
    icon: str
    group: str
    get_method: str
    set_method: str
    enabled_index: int = 0


GRENZWERT_SWITCH_DESCRIPTIONS: tuple[DuoFernGrenzwertSwitchDescription, ...] = (
    DuoFernGrenzwertSwitchDescription(
        key="wind_grenzwert_aktiv",
        translation_key="wind_grenzwert_aktiv",
        name="Wind Trigger Active",
        icon="mdi:weather-windy",
        group="wind",
        get_method="get_trigger_wind_slot",
        set_method="async_set_trigger_wind_slot_enabled",
    ),
    DuoFernGrenzwertSwitchDescription(
        key="temperature_grenzwert_aktiv",
        translation_key="temperature_grenzwert_aktiv",
        name="Temperature Trigger Active",
        icon="mdi:thermometer-alert",
        group="temperature",
        get_method="get_trigger_temperature_slot",
        set_method="async_set_trigger_temperature_slot_enabled",
    ),
    DuoFernGrenzwertSwitchDescription(
        key="dawn_grenzwert_aktiv",
        translation_key="dawn_grenzwert_aktiv",
        name="Dawn Trigger Active",
        icon="mdi:weather-sunset-up",
        group="dawn",
        get_method="get_trigger_dawn_slot",
        set_method="async_set_trigger_dawn_slot_enabled",
    ),
    DuoFernGrenzwertSwitchDescription(
        key="dusk_grenzwert_aktiv",
        translation_key="dusk_grenzwert_aktiv",
        name="Dusk Trigger Active",
        icon="mdi:weather-sunset-down",
        group="dusk",
        get_method="get_trigger_dusk_slot",
        set_method="async_set_trigger_dusk_slot_enabled",
    ),
    DuoFernGrenzwertSwitchDescription(
        key="sun_grenzwert_aktiv",
        translation_key="sun_grenzwert_aktiv",
        name="Sun Trigger Active",
        icon="mdi:white-balance-sunny",
        group="sun",
        get_method="get_trigger_sun_slot",
        set_method="async_set_trigger_sun_slot_enabled",
    ),
    DuoFernGrenzwertSwitchDescription(
        key="sun_temperatur_verknuepfen",
        translation_key="sun_temperatur_verknuepfen",
        name="Sun Link Temperature",
        icon="mdi:thermometer",
        group="sun",
        get_method="get_trigger_sun_slot",
        set_method="async_set_trigger_sun_slot_temp_enabled",
        enabled_index=4,  # (enabled, klux, sun_min, shadow_min, temp_enabled, temp)
    ),
    DuoFernGrenzwertSwitchDescription(
        key="sun_direction_nutzen",
        translation_key="sun_direction_nutzen",
        name="Use Sun Direction",
        icon="mdi:sun-compass",
        group="sun",
        get_method="get_trigger_sun_direction_slot",
        set_method="async_set_trigger_sun_direction_slot_enabled",
    ),
    DuoFernGrenzwertSwitchDescription(
        key="sun_height_nutzen",
        translation_key="sun_height_nutzen",
        name="Use Sun Height",
        icon="mdi:angle-acute",
        group="sun",
        get_method="get_trigger_sun_height_slot",
        set_method="async_set_trigger_sun_height_slot_enabled",
    ),
)


class DuoFernGrenzwertSwitch(DuoFernEntity, SwitchEntity):
    """Generic 'Aktiv'/'nutzen' toggle for whichever Grenzwert is currently
    selected in its trigger group (see DuoFernGrenzwertSelector in select.py).
    """

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self,
        coordinator: DuoFernCoordinator,
        device_state: DuoFernDeviceState,
        hex_code: str,
        description: DuoFernGrenzwertSwitchDescription,
    ) -> None:
        super().__init__(coordinator)
        self._hex_code = hex_code
        self._device_code = device_state.device_code
        self._desc = description
        self._attr_unique_id = f"{DOMAIN}_{hex_code}_{description.key}"
        # Deliberately NO explicit _attr_name — see DuoFernActiveGrenzwerteSensor
        # in sensor.py for why (setting both translation_key and name blocks
        # the translation lookup entirely). description.name is unused now,
        # kept on the dataclass only as documentation of the English default.
        self._attr_translation_key = description.translation_key
        self._attr_icon = description.icon
        self._attr_device_info = device_link(hex_code)

    @property
    def _device_state(self) -> DuoFernDeviceState | None:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.devices.get(self._hex_code)

    @property
    def _slot(self) -> int:
        state = self._device_state
        return state.selected_grenzwert.get(self._desc.group, 1) if state else 1

    @property
    def available(self) -> bool:
        state = self._device_state
        return state is not None and self.coordinator.last_update_success

    @property
    def is_on(self) -> bool:
        get_fn = getattr(self.coordinator, self._desc.get_method)
        result = get_fn(self._device_code, self._slot)
        return bool(result[self._desc.enabled_index])

    async def async_turn_on(self, **kwargs: Any) -> None:
        set_fn = getattr(self.coordinator, self._desc.set_method)
        await set_fn(self._device_code, self._slot, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        set_fn = getattr(self.coordinator, self._desc.set_method)
        await set_fn(self._device_code, self._slot, False)

    @callback
    def _handle_coordinator_update(self) -> None:
        self.async_write_ha_state()
