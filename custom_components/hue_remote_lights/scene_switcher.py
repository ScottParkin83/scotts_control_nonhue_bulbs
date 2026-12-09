"""Scene selection and cycling for Hue Remote Lights."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


class SceneSwitcher:
    """Activate and cycle through the configured Home Assistant scenes."""

    def __init__(
        self,
        hass: HomeAssistant,
        scene_ids: list[str],
        generated_scenes: list[dict[str, Any]],
        target_lights: list[str],
    ) -> None:
        """Initialize the configured scene list."""
        self.hass = hass
        self._scene_options: dict[str, str] = {}
        self._generated_options: dict[str, dict[str, Any]] = {}
        self.target_lights = target_lights
        self.current_option: str | None = None
        self._write_state: Callable[[], None] | None = None

        for scene_id in scene_ids:
            state = hass.states.get(scene_id)
            name = state.attributes.get("friendly_name") if state else None
            option = f"{name or scene_id} ({scene_id})"
            self._scene_options[option] = scene_id

        for scene in generated_scenes:
            option = f"{scene['name']} (generated)"
            self._generated_options[option] = scene

    @property
    def options(self) -> list[str]:
        """Return the names of the configured scenes."""
        return [*self._scene_options, *self._generated_options]

    def set_state_writer(self, write_state: Callable[[], None]) -> None:
        """Register the select entity state refresh callback."""
        self._write_state = write_state

    async def async_select(self, option: str) -> None:
        """Activate a configured scene."""
        if option in self._scene_options:
            await self.hass.services.async_call(
                "scene",
                "turn_on",
                {"entity_id": self._scene_options[option]},
                blocking=True,
            )
        else:
            scene = self._generated_options[option]
            rgb_color = parse_rgb_color(scene["rgb_color"])
            if rgb_color is None:
                raise ValueError(f"Invalid color configured for {option}")
            await self.hass.services.async_call(
                "light",
                "turn_on",
                {
                    "entity_id": self.target_lights,
                    "brightness_pct": scene["brightness"],
                    "rgb_color": rgb_color,
                },
                blocking=True,
            )
        self.current_option = option
        if self._write_state is not None:
            self._write_state()

    async def async_cycle(self, direction: int) -> None:
        """Activate the next or previous scene, wrapping around the list."""
        options = self.options
        if not options:
            return

        try:
            current_index = options.index(self.current_option)
        except ValueError:
            current_index = -1 if direction > 0 else 0

        next_index = (current_index + direction) % len(options)
        await self.async_select(options[next_index])


def parse_rgb_color(color: Any) -> list[int] | None:
    """Convert a color picker value into an RGB list."""
    if (
        isinstance(color, (list, tuple))
        and len(color) == 3
        and all(
            isinstance(component, int)
            and not isinstance(component, bool)
            and 0 <= component <= 255
            for component in color
        )
    ):
        return list(color)
    if isinstance(color, str) and len(color) == 7 and color.startswith("#"):
        try:
            return [int(color[index : index + 2], 16) for index in (1, 3, 5)]
        except ValueError:
            return None
    return None
