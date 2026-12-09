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
the target lights, brightness step, up to five existing Home Assistant scenes,
or create up to five named color-and-brightness presets. Leave a preset name
blank to skip it. Presets apply the selected color and brightness to the target
lights; color is supported by color-capable bulbs. Unused controls can be
disabled. When scenes or presets are configured, the integration adds a
**Scenes** select entity that activates one from the dashboard. Assign **Next
scene** or **Previous scene** to a remote button to cycle through existing
scenes and presets; cycling wraps around the list.

Hue Dimmer Switch, Smart Button, Wall Switch Module, Tap Switch, Friends of Hue
Switch, and Hue Tap Dial events are handled. Hue Tap Dial rotation adjusts
brightness. The integration filters events to the selected remote; unrelated
Hue devices cannot trigger its mapping.

The Hue Bridge limits remote events to approximately one event per second, as
documented by the official Hue integration.
