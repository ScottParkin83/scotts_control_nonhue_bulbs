"""Tests for converting Hue remote events to configured actions."""

import asyncio
import importlib
import sys
import types
import unittest
from pathlib import Path
from typing import Any

# Load the pure event-mapping modules without importing Home Assistant.
integration_path = (
    Path(__file__).parent.parent / "custom_components" / "hue_remote_lights"
)
package_name = "custom_components.hue_remote_lights"
package = types.ModuleType(package_name)
package.__path__ = [str(integration_path)]
sys.modules[package_name] = package

const = importlib.import_module(f"{package_name}.const")
event_mapping = importlib.import_module(f"{package_name}.event_mapping")
scene_switcher_module = importlib.import_module(
    f"{package_name}.scene_switcher"
)


class EventMappingTests(unittest.TestCase):
    """Test event formats emitted by Hue bridge generations."""

    def test_four_button_remote_actions(self) -> None:
        """V2 button events map control IDs to configured actions."""
        self.assertEqual(
            event_mapping.get_event_action(
                {"type": "initial_press", "subtype": 2},
                "Hue Dimmer Switch",
                const.DEFAULT_BUTTON_ACTIONS,
            ),
            ("brightness_up", 1),
        )
        self.assertEqual(
            event_mapping.get_event_action(
                {"type": "initial_press", "subtype": 4},
                "Hue Dimmer Switch",
                const.DEFAULT_BUTTON_ACTIONS,
            ),
            ("turn_off", 1),
        )

    def test_held_brightness_button_repeats_but_power_does_not(self) -> None:
        """Repeats adjust brightness without toggling or powering lights again."""
        self.assertEqual(
            event_mapping.get_event_action(
                {"type": "repeat", "subtype": 3},
                "Hue Dimmer Switch",
                const.DEFAULT_BUTTON_ACTIONS,
            ),
            ("brightness_down", 1),
        )
        self.assertIsNone(
            event_mapping.get_event_action(
                {"type": "repeat", "subtype": 4},
                "Hue Dimmer Switch",
                const.DEFAULT_BUTTON_ACTIONS,
            )
        )
        self.assertIsNone(
            event_mapping.get_event_action(
                {"type": "short_release", "subtype": 1},
                "Hue Dimmer Switch",
                const.DEFAULT_BUTTON_ACTIONS,
            )
        )

    def test_configured_hold_action_runs_on_long_press_and_repeats(self) -> None:
        """Hold actions run on long press and repeat only for brightness."""
        press_actions = {"1": "toggle"}
        hold_actions = {"1": "brightness_down"}
        self.assertEqual(
            event_mapping.get_event_action(
                {"type": "initial_press", "subtype": 1},
                "Hue Dimmer Switch",
                press_actions,
                hold_actions,
            ),
            ("toggle", 1),
        )
        self.assertEqual(
            event_mapping.get_event_action(
                {"type": "long_press", "subtype": 1},
                "Hue Dimmer Switch",
                press_actions,
                hold_actions,
            ),
            ("brightness_down", 1),
        )
        self.assertEqual(
            event_mapping.get_event_action(
                {"type": "repeat", "subtype": 1},
                "Hue Dimmer Switch",
                press_actions,
                hold_actions,
            ),
            ("brightness_down", 1),
        )
        self.assertIsNone(
            event_mapping.get_event_action(
                {"type": "long_release", "subtype": 1},
                "Hue Dimmer Switch",
                press_actions,
                hold_actions,
            )
        )

    def test_legacy_long_release_uses_configured_hold_action(self) -> None:
        """Older Hue bridges report hold behavior as a long-release event code."""
        self.assertEqual(
            event_mapping.get_event_action(
                {"event": 1003},
                "Hue Dimmer Switch",
                {"1": "turn_on"},
                {"1": "turn_off"},
            ),
            ("turn_off", 1),
        )
        self.assertIsNone(
            event_mapping.get_event_action(
                {"event": 1003},
                "Hue Dimmer Switch",
                {"1": "turn_on"},
                {"1": "disabled"},
            )
        )

    def test_v1_dimmer_and_two_button_switch_events(self) -> None:
        """Legacy bridge event codes retain the same control mapping."""
        self.assertEqual(
            event_mapping.get_event_action(
                {"event": 3003},
                "Hue Dimmer Switch",
                const.DEFAULT_BUTTON_ACTIONS,
            ),
            ("brightness_down", 1),
        )
        wall_switch_actions = event_mapping.default_button_actions(
            "Hue wall switch module"
        )
        self.assertEqual(
            event_mapping.get_event_action(
                {"event": 2002},
                "Hue wall switch module",
                wall_switch_actions,
            ),
            ("toggle", 1),
        )
        self.assertEqual(
            event_mapping.get_event_action(
                {"event": 17},
                "Hue tap switch",
                const.DEFAULT_BUTTON_ACTIONS,
            ),
            ("brightness_down", 1),
        )
        self.assertEqual(
            event_mapping.get_event_action(
                {"event": 22},
                "Friends of Hue Switch",
                const.DEFAULT_BUTTON_ACTIONS,
            ),
            ("turn_off", 1),
        )

    def test_tap_dial_rotation_adjusts_brightness_by_reported_steps(self) -> None:
        """Rotary events use their direction and reported number of steps."""
        self.assertEqual(
            event_mapping.get_event_action(
                {
                    "type": "repeat",
                    "subtype": "clock_wise",
                    "steps": 3,
                },
                "Hue Tap Dial",
                const.DEFAULT_BUTTON_ACTIONS,
            ),
            ("brightness_up", 3),
        )
        self.assertEqual(
            event_mapping.get_event_action(
                {
                    "type": "start",
                    "subtype": "counter_clock_wise",
                    "steps": 2,
                },
                "Hue Tap Dial",
                const.DEFAULT_BUTTON_ACTIONS,
            ),
            ("brightness_down", 2),
        )

    def test_invalid_or_unconfigured_events_are_ignored(self) -> None:
        """Malformed events and disabled controls cannot produce actions."""
        self.assertIsNone(
            event_mapping.get_event_action(
                {"type": "initial_press", "subtype": "not-a-button"},
                "Hue Dimmer Switch",
                const.DEFAULT_BUTTON_ACTIONS,
            )
        )
        self.assertIsNone(
            event_mapping.get_event_action(
                {"event": 7777},
                "Unknown switch",
                const.DEFAULT_BUTTON_ACTIONS,
            )
        )
        self.assertIsNone(
            event_mapping.get_event_action(
                {"type": "initial_press", "subtype": 2},
                "Hue Dimmer Switch",
                {"2": "disabled"},
            )
        )

    def test_scene_actions_are_triggered_by_presses_not_repeats(self) -> None:
        """Scene selection should advance once per press, not while held."""
        actions = {"1": "next_scene"}
        self.assertEqual(
            event_mapping.get_event_action(
                {"type": "initial_press", "subtype": 1},
                "Hue Dimmer Switch",
                actions,
            ),
            ("next_scene", 1),
        )
        self.assertIsNone(
            event_mapping.get_event_action(
                {"type": "repeat", "subtype": 1},
                "Hue Dimmer Switch",
                actions,
            )
        )

    def test_scene_switcher_cycles_and_wraps(self) -> None:
        """The selector cycles through named presets and wraps around."""
        class FakeServices:
            def __init__(self) -> None:
                self.calls: list[tuple[str, str, dict[str, Any]]] = []

            async def async_call(
                self,
                domain: str,
                service: str,
                data: dict[str, Any],
                blocking: bool,
            ) -> None:
                self.calls.append((domain, service, data))

        class FakeHass:
            def __init__(self) -> None:
                self.services = FakeServices()
                self.states = types.SimpleNamespace(get=lambda _entity_id: None)

        hass = FakeHass()
        scenes = scene_switcher_module.SceneSwitcher(
            hass,
            [
                {"name": name, "rgb_color": [255, 255, 255], "brightness": 100}
                for name in ("Morning", "Evening", "Night")
            ],
            ["light.room"],
        )
        asyncio.run(scenes.async_cycle(1))
        self.assertEqual(scenes.current_option, "Morning")
        asyncio.run(scenes.async_cycle(1))
        self.assertEqual(scenes.current_option, "Evening")
        asyncio.run(scenes.async_cycle(1))
        self.assertEqual(scenes.current_option, "Night")
        asyncio.run(scenes.async_cycle(1))
        self.assertEqual(scenes.current_option, "Morning")
        asyncio.run(scenes.async_cycle(-1))
        self.assertEqual(scenes.current_option, "Night")
        self.assertEqual(len(hass.services.calls), 5)
        self.assertEqual(
            hass.services.calls[0],
            (
                "light",
                "turn_on",
                {
                    "entity_id": ["light.room"],
                    "brightness_pct": 100,
                    "rgb_color": [255, 255, 255],
                },
            ),
        )

    def test_generated_preset_applies_rgb_color_and_brightness(self) -> None:
        """Generated scene presets apply their configured light settings."""

        class FakeServices:
            def __init__(self) -> None:
                self.calls: list[tuple[str, str, dict[str, Any]]] = []

            async def async_call(
                self,
                domain: str,
                service: str,
                data: dict[str, Any],
                blocking: bool,
            ) -> None:
                self.calls.append((domain, service, data))

        class FakeHass:
            def __init__(self) -> None:
                self.services = FakeServices()
                self.states = types.SimpleNamespace(get=lambda _entity_id: None)

        hass = FakeHass()
        scenes = scene_switcher_module.SceneSwitcher(
            hass,
            [
                {
                    "name": "Sunset",
                    "rgb_color": [255, 96, 0],
                    "brightness": 65,
                }
            ],
            ["light.kitchen", "light.lamp"],
        )
        option = "Sunset"
        asyncio.run(scenes.async_select(option))
        self.assertEqual(
            hass.services.calls,
            [
                (
                    "light",
                    "turn_on",
                    {
                        "entity_id": ["light.kitchen", "light.lamp"],
                        "brightness_pct": 65,
                        "rgb_color": [255, 96, 0],
                    },
                )
            ],
        )
        self.assertEqual(scenes.current_option, option)

    def test_generated_preset_applies_white_temperature_and_brightness(self) -> None:
        """White presets use kelvin instead of an RGB color."""

        class FakeServices:
            def __init__(self) -> None:
                self.calls: list[tuple[str, str, dict[str, Any]]] = []

            async def async_call(
                self,
                domain: str,
                service: str,
                data: dict[str, Any],
                blocking: bool,
            ) -> None:
                self.calls.append((domain, service, data))

        class FakeHass:
            def __init__(self) -> None:
                self.services = FakeServices()
                self.states = types.SimpleNamespace(get=lambda _entity_id: None)

        hass = FakeHass()
        scenes = scene_switcher_module.SceneSwitcher(
            hass,
            [
                {
                    "name": "Warm white",
                    "color_mode": const.PRESET_COLOR_MODE_WHITE,
                    "color_temp_kelvin": 2700.0,
                    "brightness": 65,
                }
            ],
            ["light.kitchen"],
        )
        asyncio.run(scenes.async_select("Warm white"))
        self.assertEqual(
            hass.services.calls,
            [
                (
                    "light",
                    "turn_on",
                    {
                        "entity_id": ["light.kitchen"],
                        "brightness_pct": 65,
                        "color_temp_kelvin": 2700.0,
                    },
                )
            ],
        )

    def test_empty_scene_list_does_not_call_scene_service(self) -> None:
        """Scene button actions safely do nothing until scenes are configured."""

        class FakeHass:
            def __init__(self) -> None:
                self.services = types.SimpleNamespace(async_call=self._async_call)
                self.calls = 0
                self.states = types.SimpleNamespace(get=lambda _entity_id: None)

            async def _async_call(self, *_args: object, **_kwargs: object) -> None:
                self.calls += 1

        hass = FakeHass()
        scenes = scene_switcher_module.SceneSwitcher(hass, [], [])
        asyncio.run(scenes.async_cycle(1))
        self.assertEqual(hass.calls, 0)


if __name__ == "__main__":
    unittest.main()
