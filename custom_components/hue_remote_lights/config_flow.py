"""Config flow for Hue Remote Lights."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import device_registry as dr, selector

from .const import (
    ACTION_NEXT_SCENE,
    ACTION_OPTIONS,
    ACTION_PREVIOUS_SCENE,
    CONF_BRIGHTNESS_STEP_PCT,
    CONF_BUTTON_ACTIONS,
    CONF_GENERATED_SCENES,
    CONF_HOLD_BUTTON_ACTIONS,
    CONF_REMOTE_DEVICE_ID,
    CONF_TARGET_LIGHTS,
    DEFAULT_BRIGHTNESS_STEP_PCT,
    DEFAULT_BUTTON_ACTIONS,
    DEFAULT_COLOR_TEMP_KELVIN,
    DOMAIN,
    MAX_COLOR_TEMP_KELVIN,
    MAX_GENERATED_SCENES,
    MIN_COLOR_TEMP_KELVIN,
    PRESET_COLOR_MODE_COLOR,
    PRESET_COLOR_MODE_OPTIONS,
    PRESET_COLOR_MODE_WHITE,
)
from .event_mapping import default_button_actions
from .scene_switcher import parse_rgb_color


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configure a Hue remote and its target lights."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Select a Hue remote and target lights."""
        errors: dict[str, str] = {}
        if user_input is not None:
            remote_device_id = user_input[CONF_REMOTE_DEVICE_ID]
            targets = user_input[CONF_TARGET_LIGHTS]
            if not targets:
                errors["base"] = "no_lights"
            else:
                await self.async_set_unique_id(remote_device_id)
                self._abort_if_unique_id_configured()

                device = dr.async_get(self.hass).async_get(remote_device_id)
                model = device.model if device else None
                title = (
                    (device.name_by_user or device.name)
                    if device
                    else "Hue remote"
                )
                return self.async_create_entry(
                    title=title,
                    data={CONF_REMOTE_DEVICE_ID: remote_device_id},
                    options={
                        CONF_TARGET_LIGHTS: targets,
                        CONF_BRIGHTNESS_STEP_PCT: DEFAULT_BRIGHTNESS_STEP_PCT,
                        CONF_BUTTON_ACTIONS: default_button_actions(model),
                    },
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_REMOTE_DEVICE_ID): selector.DeviceSelector(
                    selector.DeviceSelectorConfig(integration="hue")
                ),
                vol.Required(CONF_TARGET_LIGHTS): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="light", multiple=True)
                ),
            }
        )
        return self.async_show_form(
            step_id="user", data_schema=schema, errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> HueRemoteLightsOptionsFlow:
        """Get the options flow for this config entry."""
        return HueRemoteLightsOptionsFlow()


class HueRemoteLightsOptionsFlow(config_entries.OptionsFlow):
    """Adjust target lights, brightness step, and button behavior."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Update the mapping options."""
        if user_input is not None:
            if not user_input[CONF_TARGET_LIGHTS]:
                return self.async_show_form(
                    step_id="init",
                    data_schema=self._get_schema(user_input),
                    errors={"base": "no_lights"},
                )
            updated_options = dict(user_input)
            generated_scenes = []
            preset_names: set[str] = set()
            for scene_number in range(1, MAX_GENERATED_SCENES + 1):
                name = updated_options.pop(
                    f"generated_scene_{scene_number}_name"
                ).strip()
                color = updated_options.pop(
                    f"generated_scene_{scene_number}_color"
                )
                color_mode = updated_options.pop(
                    f"generated_scene_{scene_number}_color_mode"
                )
                color_temp_kelvin = updated_options.pop(
                    f"generated_scene_{scene_number}_color_temp_kelvin"
                )
                brightness = updated_options.pop(
                    f"generated_scene_{scene_number}_brightness"
                )
                if not name:
                    continue
                normalized_name = name.casefold()
                if normalized_name in preset_names:
                    return self.async_show_form(
                        step_id="init",
                        data_schema=self._get_schema(user_input),
                        errors={"base": "duplicate_preset_names"},
                    )
                preset_names.add(normalized_name)
                scene = {
                    "name": name,
                    "color_mode": color_mode,
                    "brightness": brightness,
                }
                if color_mode == PRESET_COLOR_MODE_COLOR:
                    rgb_color = parse_rgb_color(color)
                    if rgb_color is None:
                        return self.async_show_form(
                            step_id="init",
                            data_schema=self._get_schema(user_input),
                            errors={"base": "invalid_color"},
                        )
                    scene["rgb_color"] = rgb_color
                elif color_mode == PRESET_COLOR_MODE_WHITE:
                    scene["color_temp_kelvin"] = color_temp_kelvin
                else:
                    return self.async_show_form(
                        step_id="init",
                        data_schema=self._get_schema(user_input),
                        errors={"base": "invalid_color_mode"},
                    )
                generated_scenes.append(scene)
            updated_options[CONF_GENERATED_SCENES] = generated_scenes
            updated_options[CONF_BUTTON_ACTIONS] = {
                str(button): updated_options.pop(f"button_{button}_action")
                for button in range(1, 5)
            }
            updated_options[CONF_HOLD_BUTTON_ACTIONS] = {
                str(button): updated_options.pop(f"button_{button}_hold_action")
                for button in range(1, 5)
            }
            if not generated_scenes and any(
                action in (ACTION_NEXT_SCENE, ACTION_PREVIOUS_SCENE)
                for action in (
                    *updated_options[CONF_BUTTON_ACTIONS].values(),
                    *updated_options[CONF_HOLD_BUTTON_ACTIONS].values(),
                )
            ):
                return self.async_show_form(
                    step_id="init",
                    data_schema=self._get_schema(user_input),
                    errors={"base": "scenes_required"},
                )
            return self.async_create_entry(title="", data=updated_options)

        return self.async_show_form(step_id="init", data_schema=self._get_schema())

    def _get_schema(self, form_data: dict[str, Any] | None = None) -> vol.Schema:
        """Build the options form with current values as defaults."""
        options = self.config_entry.options
        remote_device_id = self.config_entry.data[CONF_REMOTE_DEVICE_ID]
        device = dr.async_get(self.hass).async_get(remote_device_id)
        defaults = options.get(
            CONF_BUTTON_ACTIONS,
            default_button_actions(device.model if device else None),
        )
        hold_defaults = options.get(CONF_HOLD_BUTTON_ACTIONS, {})
        generated_scenes = options.get(CONF_GENERATED_SCENES, [])

        def form_default(key: str, stored_default: Any) -> Any:
            """Keep submitted values visible when the form reports an error."""
            if form_data is not None and key in form_data:
                return form_data[key]
            return stored_default

        schema: dict[vol.Marker, Any] = {
            vol.Required(
                CONF_TARGET_LIGHTS,
                default=form_default(
                    CONF_TARGET_LIGHTS, options.get(CONF_TARGET_LIGHTS, [])
                ),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="light", multiple=True)
            ),
            vol.Required(
                CONF_BRIGHTNESS_STEP_PCT,
                default=form_default(
                    CONF_BRIGHTNESS_STEP_PCT,
                    options.get(CONF_BRIGHTNESS_STEP_PCT, DEFAULT_BRIGHTNESS_STEP_PCT),
                ),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(min=1, max=100, step=1, mode="box")
            ),
        }
        for scene_number in range(1, MAX_GENERATED_SCENES + 1):
            scene_index = scene_number - 1
            generated = (
                generated_scenes[scene_index]
                if scene_index < len(generated_scenes)
                else {}
            )
            schema[
                vol.Required(
                    f"generated_scene_{scene_number}_name",
                    default=form_default(
                        f"generated_scene_{scene_number}_name",
                        generated.get("name", ""),
                    ),
                )
            ] = selector.TextSelector()
            schema[
                vol.Required(
                    f"generated_scene_{scene_number}_color_mode",
                    default=form_default(
                        f"generated_scene_{scene_number}_color_mode",
                        generated.get("color_mode", PRESET_COLOR_MODE_COLOR),
                    ),
                )
            ] = selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=PRESET_COLOR_MODE_OPTIONS, mode="dropdown"
                )
            )
            schema[
                vol.Required(
                    f"generated_scene_{scene_number}_color",
                    default=form_default(
                        f"generated_scene_{scene_number}_color",
                        generated.get("rgb_color", [255, 255, 255]),
                    ),
                )
            ] = selector.ColorRGBSelector()
            schema[
                vol.Required(
                    f"generated_scene_{scene_number}_color_temp_kelvin",
                    default=form_default(
                        f"generated_scene_{scene_number}_color_temp_kelvin",
                        generated.get(
                            "color_temp_kelvin", DEFAULT_COLOR_TEMP_KELVIN
                        ),
                    ),
                )
            ] = selector.ColorTempSelector(
                selector.ColorTempSelectorConfig(
                    min=MIN_COLOR_TEMP_KELVIN,
                    max=MAX_COLOR_TEMP_KELVIN,
                    unit="kelvin",
                )
            )
            schema[
                vol.Required(
                    f"generated_scene_{scene_number}_brightness",
                    default=form_default(
                        f"generated_scene_{scene_number}_brightness",
                        generated.get("brightness", 100),
                    ),
                )
            ] = selector.NumberSelector(
                selector.NumberSelectorConfig(min=1, max=100, step=1, mode="box")
            )
        for button in range(1, 5):
            key = f"button_{button}_action"
            schema[
                vol.Required(
                    key,
                    default=form_default(
                        key, defaults.get(str(button), "disabled")
                    )
                )
            ] = selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=ACTION_OPTIONS, mode="dropdown"
                )
            )
            hold_key = f"button_{button}_hold_action"
            schema[
                vol.Required(
                    hold_key,
                    default=form_default(
                        hold_key, hold_defaults.get(str(button), "disabled")
                    ),
                )
            ] = selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=ACTION_OPTIONS, mode="dropdown"
                )
            )
        return vol.Schema(schema)
