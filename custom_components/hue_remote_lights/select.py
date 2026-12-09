"""Scene selector entity for Hue Remote Lights."""

from collections.abc import Callable

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_REMOTE_DEVICE_ID, DOMAIN
from .scene_switcher import SceneSwitcher


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the scene selector when scenes have been configured."""
    scene_switcher: SceneSwitcher = hass.data[DOMAIN][entry.entry_id]
    if not scene_switcher.options:
        return

    async_add_entities(
        [HueSceneSelect(scene_switcher, entry.data[CONF_REMOTE_DEVICE_ID])]
    )


class HueSceneSelect(SelectEntity):
    """Select and activate one of the configured scenes."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:palette"
    _attr_translation_key = "scenes"

    def __init__(self, scene_switcher: SceneSwitcher, remote_device_id: str) -> None:
        """Initialize the scene selector."""
        self._scene_switcher = scene_switcher
        self._attr_unique_id = f"{remote_device_id}_scenes"
        self._attr_name = "Scenes"
        self._scene_switcher.set_state_writer(self._write_state)

    @property
    def options(self) -> list[str]:
        """Return the configured scenes."""
        return self._scene_switcher.options

    @property
    def current_option(self) -> str | None:
        """Return the currently selected scene."""
        return self._scene_switcher.current_option

    async def async_select_option(self, option: str) -> None:
        """Activate the selected scene."""
        await self._scene_switcher.async_select(option)

    def _write_state(self) -> None:
        """Update the select entity after a remote changes the scene."""
        self.async_write_ha_state()
