"""Scene selection and cycling for Hue Remote Lights."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from .const import (
    MAX_COLOR_TEMP_KELVIN,
    MIN_COLOR_TEMP_KELVIN,
    PRESET_COLOR_MODE_COLOR,
    PRESET_COLOR_MODE_WHITE,
)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


class SceneSwitcher:
    """Activate and cycle through the configured color presets."""

    def __init__(
        self,
        hass: HomeAssistant,
        generated_scenes: list[dict[str, Any]],
        target_lights: list[str],
    ) -> None:
        """Initialize the configured color presets."""
        self.hass = hass
        self._generated_options: dict[str, dict[str, Any]] = {}
        self.target_lights = target_lights
        self.current_option: str | None = None
        self._write_state: Callable[[], None] | None = None

        for scene in generated_scenes:
            option = scene["name"]
            self._generated_options[option] = scene

    @property
    def options(self) -> list[str]:
        """Return the names of the configured presets."""
        return list(self._generated_options)

    def set_state_writer(self, write_state: Callable[[], None]) -> None:
        """Register the select entity state refresh callback."""
        self._write_state = write_state

    async def async_select(self, option: str) -> None:
        """Apply a configured preset to the target lights."""
        scene = self._generated_options[option]
        service_data: dict[str, Any] = {
            "entity_id": self.target_lights,
            "brightness_pct": scene["brightness"],
        }
        color_mode = scene.get("color_mode", PRESET_COLOR_MODE_COLOR)
        if color_mode == PRESET_COLOR_MODE_COLOR:
            rgb_color = parse_rgb_color(scene["rgb_color"])
            if rgb_color is None:
                raise ValueError(f"Invalid color configured for {option}")
            service_data["rgb_color"] = rgb_color
        elif color_mode == PRESET_COLOR_MODE_WHITE:
            color_temp_kelvin = scene["color_temp_kelvin"]
            if (
                not isinstance(color_temp_kelvin, (int, float))
                or isinstance(color_temp_kelvin, bool)
                or not MIN_COLOR_TEMP_KELVIN
                <= color_temp_kelvin
                <= MAX_COLOR_TEMP_KELVIN
            ):
                raise ValueError(
                    f"Invalid white temperature configured for {option}"
                )
            service_data["color_temp_kelvin"] = color_temp_kelvin
        else:
            raise ValueError(f"Invalid color mode configured for {option}")
        await self.hass.services.async_call(
            "light",
            "turn_on",
            service_data,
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
