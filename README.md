# Automation Light

[![Validate](https://github.com/aurimasniekis/hass-automation-light/actions/workflows/validate.yml/badge.svg)](https://github.com/aurimasniekis/hass-automation-light/actions/workflows/validate.yml)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A Home Assistant integration that puts an **"auto" light in front of a real light**. Your
automations control the auto light, and Automation Light makes sure the real light actually ends
up in that state. It re-sends commands when the real light drifts or misses one, and records
how long changes take.

On top of that you get:

- **Modes**: `auto`, `manual`, `on` and `off`, so you can pause automations or force the light.
- **State presets**: named looks (for example `day` and `night`), each with its own transition time
  and an apply button.
- **Diagnostics**: how long changes take, how many retries they needed, and error counters.

> **Requires [Fake Light](https://github.com/aurimasniekis/hass-fake-light).** Install it first;
> Home Assistant will refuse to load Automation Light without it.

## Installation

### HACS (recommended)

1. In HACS, open the menu (⋮) → **Custom repositories**.
2. Add `https://github.com/aurimasniekis/hass-fake-light` with type **Integration**, and install
   **Fake Light**.
3. Add `https://github.com/aurimasniekis/hass-automation-light` with type **Integration**, and
   install **Automation Light**.
4. Restart Home Assistant.

### Manual

Copy `custom_components/automation_light` and Fake Light's `custom_components/fake_light` into
your Home Assistant `config/custom_components/` folder and restart Home Assistant.

## Setup

**Settings → Devices & services → Add integration → Automation Light**.

1. Enter a **name** and pick the **real light** to control.
2. Configure states and checks:

| Option                          | Default        | Description                                                                                                 |
| ------------------------------- | -------------- | ----------------------------------------------------------------------------------------------------------- |
| States                          | none           | Names of state presets to create, for example `day`, `night`.                                               |
| Synced attributes               | color settings | Attributes copied from the real light into the presets.                                                     |
| Force check                     | off            | Also check the real light on a fixed interval, not only when it changes.                                    |
| Force check interval            | 5 s            | Interval for force checks.                                                                                  |
| Retry error limit               | 5              | A change that needs this many retries is counted as an error.                                               |
| Request duration error limit    | 3000 ms        | A change that takes this long is counted as an error.                                                       |
| Allowed difference              | 0              | How far numeric values (brightness, color temperature, RGB) may differ before a correction is sent.         |

All options can be changed later with **Configure** on the integration entry.

## Entities

For a real light `light.kitchen` with a preset named `night`:

| Entity                                                   | Description                                                                |
| -------------------------------------------------------- | -------------------------------------------------------------------------- |
| `light.kitchen_auto`                                     | The auto light. Point your automations at this one.                        |
| `select.kitchen_auto_mode`                               | Mode: `auto`, `manual`, `on`, `off`.                                       |
| `switch.<name>_force_check`                              | Turns interval checks on or off.                                           |
| `light.kitchen_auto_state_night`                         | The `night` preset. Adjust it like any light; it does not change anything by itself. |
| `number.kitchen_state_night`                             | Transition time for applying the `night` preset.                           |
| `button.kitchen_state_night_apply`                       | Applies the `night` preset.                                                |
| `sensor.kitchen_state_change_duration`                   | How long the last change took to reach the real light (ms).                |
| `sensor.kitchen_state_change_retries`                    | How many retries the last change needed.                                   |
| `sensor.kitchen_state_change_retries_error_count`        | Changes that hit the retry error limit.                                    |
| `sensor.kitchen_state_change_duration_error_count`       | Changes that hit the duration error limit.                                 |

## Modes

| Mode     | What happens                                                                                                                    |
| -------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `auto`   | Changes to the auto light are sent to the real light. If the real light ends up different, the change is sent again.           |
| `manual` | The real light is left alone. The auto light still accepts changes but does not send them.                                    |
| `on`     | The real light is kept on at full brightness.                                                                                   |
| `off`    | The real light is kept off.                                                                                                     |

In `auto`, `on` and `off` mode, changes made directly to the real light (an app or another
automation) are corrected back. Switch to `manual` to control the real light directly; switching
back to `auto` applies the auto light's state again.

## Services

### `automation_light.apply_state`

Applies a state preset to the auto light (and so to the real light in `auto` mode).

```yaml
action: automation_light.apply_state
target:
  entity_id: light.kitchen_auto
data:
  name: night
  apply_transition: true  # use number.kitchen_state_night as transition
```

### `automation_light.change_mode`

```yaml
action: automation_light.change_mode
target:
  entity_id: select.kitchen_auto_mode
data:
  mode: MANUAL  # AUTO, MANUAL, ON or OFF
```

You can also use the regular `select.select_option` action.

### `automation_light.update_settings`

Changes the settings without opening the options dialog. Only the fields you pass are changed. The
entry is reloaded afterwards. Presets missing from `states` are removed.

```yaml
action: automation_light.update_settings
target:
  entity_id: light.kitchen_auto
data:
  states: [day, night]
  allowed_difference: 2
```

### `automation_light.register_multiple`

Creates several Automation Lights at once and returns the result for each one. Any option from the
setup table can be passed per entry.

```yaml
action: automation_light.register_multiple
data:
  entries:
    - name: Kitchen
      entity: light.kitchen
      states: [day, night]
    - name: Hallway
      entity: light.hallway
      force_check: true
response_variable: result
```

## Events and logbook

| Event                           | Data                                                     |
| ------------------------------- | -------------------------------------------------------- |
| `automation_light.mode_changed` | `entity_id`, `name`, `mode_name`                         |
| `automation_light.state_changed`| `entity_id`, `name`, `state_name`, `apply_transition`    |

Both events are also shown in the logbook.

## Moving from a manual install

HACS installs into the same `custom_components/automation_light` folder, so existing entries,
entities and automations keep working. Install Fake Light through HACS too, since both are needed.

## Debug logging

```yaml
logger:
  logs:
    custom_components.automation_light: debug
    custom_components.fake_light: debug
```

## Development

Tests need Fake Light next to this integration:

```sh
git clone https://github.com/aurimasniekis/hass-fake-light ../hass-fake-light
ln -s ../../hass-fake-light/custom_components/fake_light custom_components/fake_light
pip install -r requirements_test.txt
python -m pytest
```

## License

[MIT](LICENSE)
