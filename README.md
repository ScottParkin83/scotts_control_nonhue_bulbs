# Hue Remote Lights

A Home Assistant custom integration that lets Philips Hue remotes and switches
control any `light` entities in Home Assistant, including non-Hue bulbs.

It uses the `hue_event` events produced by Home Assistant's official Philips Hue
integration. Pair the remote to the Hue Bridge and add that bridge to Home
Assistant first. This integration does not make non-Hue bulbs appear in the Hue
app or directly on the Hue Bridge.

## Install

Copy `custom_components/hue_remote_lights` into the `custom_components`
directory of your Home Assistant configuration, then restart Home Assistant.
Add **Hue Remote Lights** from **Settings → Devices & services → Add
integration**.

Choose a Hue remote or switch and one or more Home Assistant light entities.
The four button controls default to:

1. Turn on
2. Brightness up
3. Brightness down
4. Turn off

Hue Smart Buttons and Hue Wall Switch Modules default to toggle behavior for
their available controls. Use the integration's **Configure** option to change
the target lights, brightness step, or create up to five named
color-or-white-temperature and brightness presets. Choose a color or white
temperature for each preset, and leave a preset name blank to skip it. Presets
apply the selected color temperature or color and brightness to the target
lights; color is supported by color-capable bulbs. Configure each button's
press and hold actions
independently; a hold action runs on long press, and brightness hold actions
continue while the button is repeated. Toggle lights is available as either
action. Unused controls can be disabled. When presets are configured, the
integration adds a **Scenes** select entity for choosing one from the
dashboard. Assign **Next scene** or **Previous scene** to a remote button to
cycle through the presets; cycling wraps around the list. Existing Home
Assistant scene entities are not used by this integration.

Hue Dimmer Switch, Smart Button, Wall Switch Module, Tap Switch, Friends of Hue
Switch, and Hue Tap Dial events are handled. Hue Tap Dial rotation adjusts
brightness. The integration filters events to the selected remote; unrelated
Hue devices cannot trigger its mapping.

The Hue Bridge limits remote events to approximately one event per second, as
documented by the official Hue integration.
