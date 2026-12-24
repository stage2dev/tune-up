---
name: {{project_name}}
description: {{one_line_visual_identity}}
colors:
  primary: "{{hex}}"
  secondary: "{{hex}}"
  surface: "{{hex}}"
  text: "{{hex}}"
  error: "{{hex}}"
  muted: "{{hex}}"  # optional, like border, success and warning
  border: "{{hex}}"
  success: "{{hex}}"
  warning: "{{hex}}"
colors_dark:  # optional group; delete it for a light-only design
  primary: "{{hex}}"
  secondary: "{{hex}}"
  surface: "{{hex}}"
  text: "{{hex}}"
  error: "{{hex}}"
  muted: "{{hex}}"
  border: "{{hex}}"
  success: "{{hex}}"
  warning: "{{hex}}"
typography:
  body:
    fontFamily: "{{font}}"
    fontSize: "{{size}}"
    fontWeight: {{weight}}
    lineHeight: "{{line_height}}"
  heading:
    fontFamily: "{{font}}"
    fontSize: "{{size}}"
    fontWeight: {{weight}}
  section:  # optional: section title size
    fontSize: "{{size}}"
  small:  # optional: small text size
    fontSize: "{{size}}"
shadow:  # optional
  md: "{{shadow}}"
rounded:
  md: "{{radius}}"
spacing:
  sm: "{{space}}"
  md: "{{space}}"
  lg: "{{space}}"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.surface}"
    rounded: "{rounded.md}"
---

# {{project_name}} - {{names.design}}

## Screens
| Screen | Main task | Shows first | Main action | Loading / error / empty | Leads to |
|---|---|---|---|---|---|
| {{screen}} | {{task}} | {{first}} | {{action}} | {{states}} | {{next}} |

Key screen: {{key_screen}}

## Chosen draft
- Choice: {{draft_file}}
- Why: {{reason}}
- Who chose: {{who}}

## Overview
{{brand_and_style}}

## Colors
{{how_each_color_is_used}}

`muted`, `border`, `success` and `warning` are optional: without them the prototype mixes them from the five required colors.

Dark theme: `colors_dark` uses the same names and needs primary, secondary, surface, text and error. Without the group the design is light only.

## Typography
{{type_rules}}

## Layout and spacing
{{grid_and_rhythm}}

## Elevation and depth
{{shadows_layers}}

Shadow token: `shadow.md` (optional; without it cards get a faint shadow mixed from the text color).

## Shapes
{{corners_borders}}

## Components
{{component_notes}}

## Do and don't
- Do: {{rule}}
- Don't: {{rule}}

## Voice and tone
| Do | Don't |
|---|---|
| {{example}} | {{counter_example}} |

## Key flows
- {{persona}} at {{moment}}: {{steps}}

## Optional checker
- Use it (yes/no): {{yes_no}}
- Date: {{date}}
