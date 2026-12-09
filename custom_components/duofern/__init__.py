"""The Rademacher DuoFern integration.

Custom integration for controlling Rademacher DuoFern roller shutters
via the DuoFern USB stick. Uses a clean protocol re-implementation based
on the FHEM Perl modules (10_DUOFERNSTICK.pm, 30_DUOFERN.pm).

Architecture:
  config_flow.py  → User setup (serial port, system code, device codes)
  __init__.py     → Integration setup, creates coordinator and stick device
  coordinator.py  → DataUpdateCoordinator (push-based), owns the stick,
                     manages pairing/unpairing, dispatches all incoming frames
  stick.py        → Async serial I/O, init handshake, send queue
  protocol.py     → Pure protocol encoder/decoder (no HA dependencies)
  const.py        → All protocol constants, device tables, status mappings
                     transcribed 1:1 from 30_DUOFERN.pm
  cover.py        → CoverEntity for roller shutters (RolloTron, Rohrmotor,
                     Troll, SX5) — all cover formats 21/23/23a/24/24a
  button.py       → ButtonEntity for stick control: start pairing,
                     start unpairing, request status of all devices
  diagnostics.py  → HA diagnostics panel ("Download diagnostics") with
                     full device snapshot (codes, types, readings, versions)
  switch.py       → SwitchEntity for Universalaktor (2-channel), Steckdosenaktor,
                     Troll light mode — all readings as extra_state_attributes
  light.py        → LightEntity for Dimmaktor / Dimmer 9476 with brightness
  climate.py      → ClimateEntity for Raumthermostat and Heizkörperantrieb
  binary_sensor.py→ BinarySensorEntity for motion detector, smoke detector,
                     window/door contact — state via duofern_event bus
  sensor.py       → SensorEntity for Umweltsensor weather readings
                     (brightness, temperature, wind, sunDirection, sunHeight)
  switch.py (2)   → Also creates DuoFernAutomationSwitch (CONFIG) for every
                     on/off automation flag per device (manualMode,
                     timeAutomatic, dawnAutomatic, sunAutomatic, etc.)
  number.py       → NumberEntity (slider) for numeric config values
                     (sunPosition, ventilatingPosition, slatPosition,
                     runningTime, stairwellTime, intermediateValue, etc.)
  select.py       → SelectEntity for multi-option settings
                     (motorDeadTime, windDirection, automaticClosing,
                     openSpeed, actTempLimit)
"""

from __future__ import annotations

import logging

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import ConfigEntryNotReady, ServiceValidationError
from homeassistant.helpers.typing import ConfigType
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .const import CONF_DEVICE_CODE, CONF_PAIRED_DEVICES, CONF_SERIAL_PORT, DOMAIN
from .coordinator import DuoFernCoordinator, missing_status_store
from .entity import device_description
from .protocol import DuoFernId

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.COVER,
    Platform.BUTTON,
    Platform.SWITCH,
    Platform.LIGHT,
    Platform.CLIMATE,
    Platform.BINARY_SENSOR,
    Platform.SENSOR,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.EVENT,
    Platform.TEXT,
]

SERVICE_PAIR_BY_CODE = "pair_device_by_code"
PAIR_BY_CODE_SCHEMA = vol.Schema({vol.Required("device_code"): cv.string})

# Type alias for runtime data stored on the config entry
type DuoFernConfigEntry = ConfigEntry[DuoFernCoordinator]


async def async_migrate_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Migrate old config entries to new format.

    Version 1 -> 2: Add paired_devices key to entry.data (empty list default).
    """
    _LOGGER.debug(
        "Migrating DuoFern config entry from version %s", config_entry.version
    )

    if config_entry.version == 1:
        new_data = {**config_entry.data, CONF_PAIRED_DEVICES: []}
        hass.config_entries.async_update_entry(config_entry, data=new_data, version=2)
        _LOGGER.info("Migrated DuoFern config entry to version 2")

    if config_entry.version > 2:
        _LOGGER.error(
            "Cannot migrate DuoFern config entry from version %s — "
            "downgrade the integration to the version that created it",
            config_entry.version,
        )
        return False

    return True


# The integration is set up through the UI only.
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the actions of the integration.

    Actions are registered here and not in async_setup_entry, so they exist
    whenever the integration is loaded, independent of the state of the
    config entry. A call without a loaded entry gets a clear error instead
    of "action not found".
    """

    async def _handle_pair_by_code(call: ServiceCall) -> dict:
        """Handle the pair_device_by_code action."""
        # Look the coordinator up at call time: after a reload of the config
        # entry (e.g. right after a device was paired) there is a new one.
        loaded = hass.config_entries.async_loaded_entries(DOMAIN)
        if not loaded:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="not_loaded",
            )
        device_code = str(call.data["device_code"]).upper().strip()
        # Raises HomeAssistantError (pair_aa / pair_bb / pair_timeout /
        # pair_no_input) on failure and returns None on success.
        await loaded[0].runtime_data.async_pair_device_by_code(device_code)
        # The device is known by its 6-digit code, also when it was paired
        # with a 10-digit code.
        return {"device_code": device_code[:6], "result": "paired"}

    hass.services.async_register(
        DOMAIN,
        SERVICE_PAIR_BY_CODE,
        _handle_pair_by_code,
        schema=PAIR_BY_CODE_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: DuoFernConfigEntry) -> bool:
    """Set up DuoFern from a config entry.

    Called by HA when the user completes the config flow or on HA startup
    if already configured.
    """
    port: str = entry.data[CONF_SERIAL_PORT]
    system_code_hex: str = entry.data[CONF_DEVICE_CODE]

    system_code = DuoFernId.from_hex(system_code_hex)

    # Collect paired device codes from config entry data
    paired_device_hexes: list[str] = entry.data.get(CONF_PAIRED_DEVICES, [])
    paired_devices = [DuoFernId.from_hex(h) for h in paired_device_hexes]

    _LOGGER.info(
        "Setting up DuoFern integration: port=%s, system_code=%s, devices=%d",
        port,
        system_code.hex,
        len(paired_devices),
    )

    # Create and connect the coordinator
    coordinator = DuoFernCoordinator(
        hass=hass,
        config_entry=entry,
        serial_port=port,
        system_code=system_code,
        paired_devices=paired_devices,
    )

    # Devices that did not answer the last startup status poll start as
    # unavailable. Must happen before the stick is connected: the replies to
    # the init broadcast make such a device available again.
    await coordinator.async_load_missing_status()

    try:
        await coordinator.async_connect()
    except Exception as err:
        # The serial port may already be open when the init handshake fails.
        # Close it again, otherwise every setup retry of this config entry
        # leaves one more open connection to the port behind.
        try:
            await coordinator.async_disconnect()
        except Exception:  # noqa: BLE001 - never mask the original error
            _LOGGER.debug("Cleanup after failed connect raised", exc_info=True)
        raise ConfigEntryNotReady(f"Cannot connect to DuoFern stick: {err}") from err

    # Store the coordinator as runtime data on the config entry
    entry.runtime_data = coordinator

    # Register callback so the coordinator can notify us when a brand-new
    # device is paired via the stick's pairing button.  We then persist its
    # hex code into the config entry's paired_devices list and reload the
    # integration so HA creates all the correct entities for the new device.
    def _on_new_device_paired(device_code: object) -> None:
        """Persist a newly paired device and reload the integration."""
        if not isinstance(device_code, DuoFernId):
            return
        current: list[str] = list(entry.data.get(CONF_PAIRED_DEVICES, []))
        # Deduplicate by base 6-char hex — only store the short 6-char code.
        existing_bases = {c[:6] for c in current}
        if device_code.hex in existing_bases:
            _LOGGER.debug(
                "Device %s already in paired list — skipping update",
                device_code.hex,
            )
            return
        current.append(device_code.hex)
        _LOGGER.info(
            "Persisting new paired device %s into config entry (%d total)",
            device_code.hex,
            len(current),
        )
        # The update listener registered below (_async_update_listener)
        # reloads the entry on this data change, so HA creates the entities
        # for the new device. No second, explicit reload here.
        hass.config_entries.async_update_entry(
            entry, data={**entry.data, CONF_PAIRED_DEVICES: current}
        )

    coordinator.register_on_new_device_paired(_on_new_device_paired)

    # Register the USB stick as a device BEFORE platforms are set up.
    # This is required so that child devices can reference it via via_device
    # without triggering a "non existing via_device" warning.
    registry = dr.async_get(hass)
    stick_device = registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, system_code.hex)},
        manufacturer="Rademacher",
        model="DuoFern USB-Stick",
        name=f"DuoFern Stick ({system_code.hex})",
    )
    # Store the stick's own device-registry id so entity platforms can link
    # to it via via_device_id instead of the deprecated via_device=(DOMAIN, hex)
    # identifier pair. We created the device ourselves above, so per HA's
    # migration guidance we read .id straight off the returned DeviceEntry
    # instead of doing a second registry lookup.
    coordinator.stick_device_id = stick_device.id

    # Register every paired device before the entity platforms are set up.
    # Most entities only refer to their device (device_link); if such an
    # entity is registered before the main entity of the device has
    # described it, Home Assistant has no device name yet and derives the
    # entity id from the config entry title instead. The platforms load
    # concurrently, so the order is not fixed.
    for hex_code, device_state in coordinator.data.devices.items():
        registry.async_get_or_create_from_info(
            config_entry_id=entry.entry_id,
            device_info=device_description(
                coordinator, device_state.device_code, hex_code
            ),
        )

    # Listen for config entry updates (e.g., device list changes via options flow)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    # Forward setup to platforms (cover)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Clean up any devices/entities that were removed from the config
    await _async_cleanup_stale_devices(hass, entry)

    # Devices that did not answer the status broadcast of the stick init are
    # asked directly after 30 s and once more after 60 s (FHEM behaviour, see
    # DuoFernCoordinator.async_start_startup_status_poll). The task is
    # cancelled in coordinator.async_disconnect().
    coordinator.async_start_startup_status_poll()

    # Heizkörperantrieb (0xE1): first timeout timer. The sending interval
    # number entities have already started theirs with the restored value
    # (number.py); this covers devices without one.
    for device_state in coordinator.data.devices.values():
        coordinator.async_start_hsa_timeout_after_restart(
            device_state.device_code, None
        )

    return True


async def async_unload_entry(hass: HomeAssistant, entry: DuoFernConfigEntry) -> bool:
    """Unload a DuoFern config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if unload_ok:
        coordinator: DuoFernCoordinator = entry.runtime_data
        await coordinator.async_disconnect()

    return unload_ok


async def async_remove_entry(hass: HomeAssistant, entry: DuoFernConfigEntry) -> None:
    """Delete the stored list of silent devices when the entry is removed."""
    await missing_status_store(hass, entry.entry_id).async_remove()


async def _async_cleanup_stale_devices(
    hass: HomeAssistant, entry: DuoFernConfigEntry
) -> None:
    """Remove stale devices and entities from the HA registry.

    Called once after all platforms have finished their setup, so every entity
    that the current code wants to create is already registered before we start
    removing things.

    Two kinds of staleness are handled here:

    1. **Stale devices** — a device code was removed from the DuoFern pairing
       list (e.g. the user un-paired a roller shutter).  The device entry and
       all its child entities are deleted from the registry.

    2. **Stale entities on still-paired devices** — the integration was updated
       and a particular entity type is no longer created for a given device type
       (e.g. the "Remote Pair" / "Remote Unpair" buttons were removed for the
       0xE1 Heizkörperantrieb, or an obstacle-detection binary sensor was
       dropped because we verified the device doesn't report it).  These orphan
       entities linger in the registry after an update until explicitly removed.

    Strategy for (2): after all platforms ran their async_setup_entry the HA
    entity registry already contains every *current* entity.  We collect the
    unique_ids that belong to this config entry, compare them against all
    registry entries for the entry, and delete the difference.  HA will
    recreate any entity that should exist on the next startup automatically.
    """
    coordinator: DuoFernCoordinator = entry.runtime_data
    device_reg = dr.async_get(hass)
    entity_reg = er.async_get(hass)

    # ── 1. Build the set of device identifier strings that are still paired ──
    paired_hexes: set[str] = {hex_code for hex_code in coordinator.data.devices}
    # Always keep the USB stick itself
    paired_hexes.add(coordinator.system_code.hex)

    # ── 2. The set of (domain, unique_id) pairs that the current integration
    #       code actually created this run — populated by each platform via
    #       coordinator.data.registered_unique_ids.update(...) before calling
    #       async_add_entities. This is the ground truth: anything NOT in
    #       this set is stale. Must be (domain, unique_id) tuples, NOT bare
    #       unique_id strings — unique_id is only unique WITHIN a domain, so
    #       comparing bare strings would incorrectly treat an orphaned entity
    #       in one domain (e.g. a removed number.xxx_foo) as "still valid"
    #       whenever some OTHER domain's entity happens to reuse the same
    #       unique_id string (e.g. a new select.xxx_foo) — exactly what
    #       happened when sun_direction_angle was migrated from Number to
    #       Select while keeping the same unique_id.
    #
    #       As of 2026-08-02 all 11 platforms (binary_sensor, event, number,
    #       select, sensor, switch, text, button, climate, cover, light)
    #       contribute (domain, unique_id) tuples — the migration described
    #       above is complete, every entry in the set below should be a
    #       tuple. The dual-format handling (current_tuple_ids /
    #       current_bare_ids split) is kept anyway as a defensive safety net
    #       — a future platform file that's edited without this comment in
    #       view could easily reintroduce a bare-string contribution, and
    #       this way that would degrade gracefully (same as it did for the
    #       4 platforms during the original migration) instead of causing
    #       mass entity deletion on the next reload. ─────────────────────
    current_unique_ids: set[tuple[str, str] | str] = (
        coordinator.data.registered_unique_ids
    )
    current_tuple_ids: set[tuple[str, str]] = {
        x for x in current_unique_ids if isinstance(x, tuple)
    }
    current_bare_ids: set[str] = {x for x in current_unique_ids if isinstance(x, str)}

    # Safety guard: if no unique_ids were registered at all, one or more
    # platforms failed to load (e.g. button.py raised during async_setup_entry).
    # In that case skip stale-entity cleanup entirely to avoid incorrectly
    # deleting entities that simply weren't registered this run due to the error.
    # The missing entities will re-appear on the next successful startup.
    if not current_unique_ids:
        _LOGGER.warning(
            "DuoFern: no unique_ids were registered during platform setup — "
            "skipping stale entity cleanup to avoid accidental entity deletion. "
            "Check integration logs for platform load errors."
        )
        return

    # ── 3. Remove stale devices (and their child entities) ──────────────────
    for device_entry in dr.async_entries_for_config_entry(device_reg, entry.entry_id):
        device_idents = {
            ident[1] for ident in device_entry.identifiers if ident[0] == DOMAIN
        }
        if device_idents and not device_idents.intersection(paired_hexes):
            # Device no longer paired — remove all its entities first, then
            # the device itself so the registry stays consistent.
            for entity_entry in er.async_entries_for_device(
                entity_reg, device_entry.id, include_disabled_entities=True
            ):
                entity_reg.async_remove(entity_entry.entity_id)
                _LOGGER.debug(
                    "Removed entity '%s' — parent device '%s' is no longer paired",
                    entity_entry.entity_id,
                    device_entry.name,
                )
            device_reg.async_remove_device(device_entry.id)
            _LOGGER.info(
                "Removed device '%s' — no longer in paired devices list",
                device_entry.name,
            )

    # ── 4. Remove stale entities on still-paired devices ────────────────────
    # After step 3 the registry only contains entities for devices that are
    # still paired. Any entity whose (domain, unique_id) is NOT in
    # current_tuple_ids AND whose bare unique_id is NOT in current_bare_ids
    # (legacy fallback, see note above) was created by an older version of
    # the integration and should be removed.
    #
    # Per-platform safety guard: a platform whose async_setup_entry raised
    # contributes nothing to registered_unique_ids, while the other platforms
    # do - so the "nothing registered at all" guard above does not catch it.
    # Without this check every entity of that one platform would be deleted
    # from the registry (losing renames, areas and disabled flags) just
    # because of a load error. Entities of a domain that registered nothing
    # this run are therefore left alone.
    # The guard needs to know the domain of every registered id, so it is
    # only active while all ids are (domain, unique_id) tuples. With legacy
    # bare-string ids in the set the previous behaviour applies unchanged.
    domains_registered: set[str] = {domain for domain, _uid in current_tuple_ids}
    domain_guard_active = not current_bare_ids
    skipped_domains: set[str] = set()
    for reg_entry in er.async_entries_for_config_entry(entity_reg, entry.entry_id):
        is_current = (
            reg_entry.domain,
            reg_entry.unique_id,
        ) in current_tuple_ids or reg_entry.unique_id in current_bare_ids
        if (
            not is_current
            and domain_guard_active
            and reg_entry.domain not in domains_registered
        ):
            if reg_entry.domain not in skipped_domains:
                skipped_domains.add(reg_entry.domain)
                _LOGGER.warning(
                    "DuoFern: platform '%s' registered no entities during this "
                    "setup run - keeping its existing registry entries. If "
                    "this platform failed to load, check the log for the error.",
                    reg_entry.domain,
                )
            continue
        if not is_current:
            entity_reg.async_remove(reg_entry.entity_id)
            _LOGGER.warning(
                "Removed stale entity '%s' (domain '%s', unique_id '%s' is no "
                "longer created by the current integration version — this is "
                "expected after an integration update that removed, renamed, "
                "or moved an entity to a different domain)",
                reg_entry.entity_id,
                reg_entry.domain,
                reg_entry.unique_id,
            )


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Handle config entry updates (reload integration)."""
    await hass.config_entries.async_reload(entry.entry_id)
