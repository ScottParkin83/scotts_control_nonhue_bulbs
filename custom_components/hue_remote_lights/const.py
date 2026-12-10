"""Constants for the Hue Remote Lights integration."""

DOMAIN = "hue_remote_lights"
HUE_EVENT = "hue_event"

CONF_REMOTE_DEVICE_ID = "remote_device_id"
CONF_TARGET_LIGHTS = "target_lights"
CONF_BRIGHTNESS_STEP_PCT = "brightness_step_pct"
CONF_BUTTON_ACTIONS = "button_actions"
CONF_HOLD_BUTTON_ACTIONS = "hold_button_actions"
CONF_GENERATED_SCENES = "generated_scenes"

DEFAULT_BRIGHTNESS_STEP_PCT = 10
MAX_GENERATED_SCENES = 5
PRESET_COLOR_MODE_COLOR = "color"
PRESET_COLOR_MODE_WHITE = "white"
PRESET_COLOR_MODE_OPTIONS = [
    {"value": PRESET_COLOR_MODE_COLOR, "label": "Color"},
    {"value": PRESET_COLOR_MODE_WHITE, "label": "White temperature"},
]
MIN_COLOR_TEMP_KELVIN = 2000
MAX_COLOR_TEMP_KELVIN = 6500
DEFAULT_COLOR_TEMP_KELVIN = 4000
DEFAULT_BUTTON_ACTIONS = {
    "1": "turn_on",
    "2": "brightness_up",
    "3": "brightness_down",
    "4": "turn_off",
}

ACTION_DISABLED = "disabled"
ACTION_TURN_ON = "turn_on"
ACTION_TURN_OFF = "turn_off"
ACTION_TOGGLE = "toggle"
ACTION_BRIGHTNESS_UP = "brightness_up"
ACTION_BRIGHTNESS_DOWN = "brightness_down"
ACTION_NEXT_SCENE = "next_scene"
ACTION_PREVIOUS_SCENE = "previous_scene"

ACTION_OPTIONS = [
    {"value": ACTION_DISABLED, "label": "Disabled"},
    {"value": ACTION_TURN_ON, "label": "Turn on"},
    {"value": ACTION_TURN_OFF, "label": "Turn off"},
    {"value": ACTION_TOGGLE, "label": "Toggle lights"},
    {"value": ACTION_BRIGHTNESS_UP, "label": "Brightness up"},
    {"value": ACTION_BRIGHTNESS_DOWN, "label": "Brightness down"},
    {"value": ACTION_NEXT_SCENE, "label": "Next scene"},
    {"value": ACTION_PREVIOUS_SCENE, "label": "Previous scene"},
]
