"""Translate Hue integration events into light actions."""

from collections.abc import Mapping
from typing import Any

from .const import (
    ACTION_BRIGHTNESS_DOWN,
    ACTION_BRIGHTNESS_UP,
    ACTION_DISABLED,
    ACTION_TOGGLE,
    ACTION_TURN_OFF,
    ACTION_TURN_ON,
    DEFAULT_BUTTON_ACTIONS,
)

_LEGACY_EVENTS = {
    "hue dimmer switch": {
        1002: 1,
        1003: 1,
        2002: 2,
        2003: 2,
        3002: 3,
        3003: 3,
        4002: 4,
        4003: 4,
    },
    "hue smart button": {1002: 1, 1003: 1},
    "hue wall switch module": {1002: 1, 2002: 2},
    "hue tap switch": {34: 1, 16: 2, 17: 3, 18: 4},
    "friends of hue switch": {
        20: 1,
        16: 1,
        21: 2,
        17: 2,
        23: 3,
        19: 3,
        22: 4,
        18: 4,
    },
}

_LEGACY_HOLD_EVENTS = {
    "hue dimmer switch": {1003, 2003, 3003, 4003},
    "hue smart button": {1003},
    "friends of hue switch": {16, 17, 18, 19},
}


def default_button_actions(model: str | None) -> dict[str, str]:
    """Return useful defaults for the remote model."""
    normalized_model = (model or "").casefold()
    if "smart button" in normalized_model:
        return {
            "1": ACTION_TOGGLE,
            "2": ACTION_DISABLED,
            "3": ACTION_DISABLED,
            "4": ACTION_DISABLED,
        }
    if "wall switch module" in normalized_model:
        return {
            "1": ACTION_TOGGLE,
            "2": ACTION_TOGGLE,
            "3": ACTION_DISABLED,
            "4": ACTION_DISABLED,
        }
    return DEFAULT_BUTTON_ACTIONS.copy()


def get_event_action(
    event_data: Mapping[str, Any],
    model: str | None,
    button_actions: Mapping[str, str],
    hold_button_actions: Mapping[str, str] | None = None,
) -> tuple[str, int] | None:
    """Return the configured action and step multiplier for a Hue event."""
    event_type = event_data.get("type")
    subtype = event_data.get("subtype")
    hold_button_actions = hold_button_actions or {}

    if isinstance(event_type, str) and isinstance(subtype, str):
        direction = subtype.casefold().replace("-", "_")
        if event_type in ("start", "repeat"):
            if direction in ("clock_wise", "clockwise"):
                return ACTION_BRIGHTNESS_UP, _rotation_steps(event_data.get("steps"))
            if direction in ("counter_clock_wise", "counterclockwise"):
                return ACTION_BRIGHTNESS_DOWN, _rotation_steps(
                    event_data.get("steps")
                )

    legacy_event = _legacy_button(event_data, model)
    if legacy_event is not None:
        button, is_legacy_hold = legacy_event
    elif isinstance(subtype, (int, str)) and not isinstance(
        subtype, bool
    ):
        try:
            button = int(subtype)
        except ValueError:
            return None
        is_legacy_hold = False
    else:
        return None

    button_id = str(button)
    hold_action = hold_button_actions.get(button_id, ACTION_DISABLED)

    if is_legacy_hold:
        # Older bridges report long-release codes instead of button event types.
        action = (
            hold_action
            if button_id in hold_button_actions
            else button_actions.get(button_id, ACTION_DISABLED)
        )
        return None if action == ACTION_DISABLED else (action, 1)

    if event_type == "long_press":
        return None if hold_action == ACTION_DISABLED else (hold_action, 1)
    if event_type == "long_release":
        return None

    if event_type is not None and event_type not in ("initial_press", "repeat"):
        return None

    action = button_actions.get(button_id, ACTION_DISABLED)
    if event_type == "repeat" and hold_action != ACTION_DISABLED:
        action = hold_action
    if action == ACTION_DISABLED:
        return None
    if event_type == "repeat" and action not in (
        ACTION_BRIGHTNESS_UP,
        ACTION_BRIGHTNESS_DOWN,
    ):
        return None
    return action, 1


def _legacy_button(
    event_data: Mapping[str, Any], model: str | None
) -> tuple[int, bool] | None:
    """Map a V1 bridge event code to its button and long-release status."""
    event = event_data.get("event")
    if not isinstance(event, int) or isinstance(event, bool):
        return None

    normalized_model = (model or "").casefold()
    for model_name, event_map in _LEGACY_EVENTS.items():
        if model_name in normalized_model:
            if (button := event_map.get(event)) is None:
                return None
            return button, event in _LEGACY_HOLD_EVENTS.get(model_name, set())

    if event in (1002, 1003, 2002, 2003, 3002, 3003, 4002, 4003):
        return event // 1000, event % 1000 == 3
    return None


def _rotation_steps(steps: Any) -> int:
    """Return a positive number of brightness steps for a rotary event."""
    if isinstance(steps, int) and not isinstance(steps, bool):
        return max(1, abs(steps))
    return 1
