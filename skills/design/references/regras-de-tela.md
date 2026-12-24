# Screen rules

Source: impeccable `plugin/skills/impeccable/reference/craft-floor.md`, commit a6ee310, Apache-2.0.
Modified by tune-up: removed its binary's commands, loader talk, build-time advice and the system font ban; reworded; added product screen rules.
Licence text and notice: ../THIRD_PARTY.md

Criticise the photos (390 and 1440, light and dark) and the HTML/CSS. The project's design doc wins over any rule here, except one marked (ban).

## Product screen

- **One main action:** one button clearly leads; several equal primaries mean no primary.
- **Order:** what matters most is seen first (position, size, weight), not the decoration.
- **Contrast:** body and placeholder text >= 4.5:1; large text and controls >= 3:1. On colored surfaces tint secondary text from that hue or the foreground, never gray.
- **Status:** never by colour alone; add a word, icon or shape.
- **Targets:** >= 44 px at 390; 24 x 24 px is the floor.
- **Fit at 390:** no cut or overlapping text, no sideways scroll.
- **States:** loading, error and empty exist; hover, disabled and a visible keyboard focus too. Controls work.
- **Themes:** light and dark both readable, including borders, icons, inputs and focus.
- **Data:** realistic names, values and dates, never "First item" or lorem ipsum.
- **1440:** no large dead area; the layout uses the width, it is not a stretched or lost phone column.
- **Coverage:** everything the brief asks for is present and found within seconds.

## Craft

- **Spacing:** tight inside a group, generous between groups; more space above a heading than below it.
- **Type:** body measure 65-75ch, display max 6rem, letter spacing not below -0.04em, balanced headings, clear size and weight steps. A system font stack is fine.
- **Depth:** shadows have an offset and a soft blur; a zero-offset colored halo is decoration.
- **Motion:** one intentional moment, not identical fades on every section; ease-out, content visible by default.
- **Browser surfaces:** selection, caret, scrollbars, focus ring, underline offset and tabular numbers follow the palette.
- **Copy:** the product's own language; a control names its action; an error names the problem and the way out. Do not invent facts or claims.

## Refuse

Category defaults: the brief can justify one; if nobody chose it, rewrite the element.

- Page built as a grid of same-size icon + heading + text cards. Nested cards are always wrong.
- Hero metric template: big number, small label, supporting stats, accent.
- Kicker or eyebrow above a heading (ban): delete the label.
- Section numbers (01 / 02 / 03) when the order carries no information.
- A modal for a task that needs neither interruption nor protected focus.
- Gradient text; use weight or size.
- Glass or blur as decoration.
- A bar down one side of a rounded box (border, inset shadow or pseudo-element); use a full border, tint, or leading icon or label.
- Hard offset shadows (`box-shadow: 4px 4px 0`) outside a truly neobrutalist design.
- Sparklines, progress rings or empty rounded rectangles standing in for content.
- Monospace as a "technical" costume, not for code, data or measurement.
- Unicode glyphs or emoji as icons; use one icon set or SVG with a consistent stroke.
- Geometric masks faking an organic photo cut-out.
- Symbols tied to militarism, supremacy or hate movements as ornament (ban).
