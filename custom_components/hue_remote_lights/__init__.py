"""Control Home Assistant lights with Hue remotes."""

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import Event, HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr

from .const import (
    ACTION_BRIGHTNESS_DOWN,
    ACTION_BRIGHTNESS_UP,
    ACTION_DISABLED,
    ACTION_NEXT_SCENE,
    ACTION_PREVIOUS_SCENE,
    ACTION_TOGGLE,
    ACTION_TURN_OFF,
    ACTION_TURN_ON,
    CONF_BRIGHTNESS_STEP_PCT,
    CONF_BUTTON_ACTIONS,
    CONF_GENERATED_SCENES,
    CONF_HOLD_BUTTON_ACTIONS,
    CONF_REMOTE_DEVICE_ID,
    CONF_TARGET_LIGHTS,
    DEFAULT_BRIGHTNESS_STEP_PCT,
    DOMAIN,
    HUE_EVENT,
)
from .event_mapping import default_button_actions, get_event_action
from .scene_switcher import SceneSwitcher


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up a remote-to-light mapping."""
    remote_device_id = entry.data[CONF_REMOTE_DEVICE_ID]
    device = dr.async_get(hass).async_get(remote_device_id)
    if device is None:
        raise ConfigEntryNotReady(
            f"Hue remote device {remote_device_id} is not in the device registry"
        )

    targets = entry.options.get(CONF_TARGET_LIGHTS, [])
    brightness_step = entry.options.get(
        CONF_BRIGHTNESS_STEP_PCT, DEFAULT_BRIGHTNESS_STEP_PCT
    )
    button_actions = entry.options.get(
        CONF_BUTTON_ACTIONS, default_button_actions(device.model)
    )
    hold_button_actions = entry.options.get(CONF_HOLD_BUTTON_ACTIONS, {})
    scene_switcher = SceneSwitcher(
        hass,
        entry.options.get(CONF_GENERATED_SCENES, []),
        targets,
    )
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = scene_switcher

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    async def handle_hue_event(event: Event[dict[str, Any]]) -> None:
        """Run the configured action when this remote reports a button event."""
        event_data = event.data
        if event_data.get("device_id") != remote_device_id:
            return

        mapped_action = get_event_action(
            event_data, device.model, button_actions, hold_button_actions
        )
        if mapped_action is None:
            return
        action, step_multiplier = mapped_action
        if action == ACTION_DISABLED:
            return

        if action == ACTION_NEXT_SCENE:
            await scene_switcher.async_cycle(1)
            return
        if action == ACTION_PREVIOUS_SCENE:
            await scene_switcher.async_cycle(-1)
            return

        service_data: dict[str, Any] = {"entity_id": targets}
        if action == ACTION_TURN_ON:
            service = "turn_on"
        elif action == ACTION_TURN_OFF:
            service = "turn_off"
        elif action == ACTION_TOGGLE:
            service = "toggle"
        elif action in (ACTION_BRIGHTNESS_UP, ACTION_BRIGHTNESS_DOWN):
            service = "turn_on"
            step = brightness_step * step_multiplier
            service_data["brightness_step_pct"] = (
                step if action == ACTION_BRIGHTNESS_UP else -step
            )
        else:
            return

        await hass.services.async_call(
            "light", service, service_data, blocking=True
        )

    entry.async_on_unload(hass.bus.async_listen(HUE_EVENT, handle_hue_event))
    await hass.config_entries.async_forward_entry_setups(entry, [Platform.SELECT])
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload the remote-to-light mapping."""
    if not await hass.config_entries.async_unload_platforms(entry, [Platform.SELECT]):
        return False
    hass.data[DOMAIN].pop(entry.entry_id, None)
    return True


async def _async_update_listener(
    hass: HomeAssistant, entry: ConfigEntry
) -> None:
    """Reload the entry when its options change."""
    await hass.config_entries.async_reload(entry.entry_id)
