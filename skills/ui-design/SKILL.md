---
name: ui-design
description: "Design defaults and accessibility requirements for user interfaces. Use when building or changing a screen, component, form, layout, or styling."
---

# UI design

## Defaults

Choose something else when the product, brand, or request needs it.

- **The project's design system first.** Check for shared components, tokens,
  themes, or style guides. If they exist, they override these defaults. If not,
  follow the Human Interface Guidelines on Apple platforms and Material 3 on
  Android.
- **The user's task first.** Make its content and main action most prominent.
  Most screens need one primary action. Remove elements that don't help the user
  understand, trust, or act.
- **Every state.** Design the loading, empty, error, disabled, and success states
  with the layout.
- **Lists and tables over cards.** Use a list to scan items, a table to compare
  fields, and cards when each item needs its own preview or controls, or to
  frame a tool. Keep tools compact.
- **Tokens for spacing, type, color, radius, and motion.** Avoid one-off values.
- **Margins, padding, and gaps in multiples of 8.** Use 4 inside dense components.
- **`rem` for type and spacing in CSS.** By default, `0.5rem` is 8px. Use `px` for
  borders and outlines.
- **One interface typeface and one monospace.** Add a serif for long reading.
  Use system fonts if the product has none.
- **HTML and CSS over JavaScript.** Use features such as `popover` where
  supported browsers have them.

## Accessibility

Meet WCAG 2.2 AA. Easy points to miss:

- **Native elements over ARIA widgets.** Use `<button>`, `<a href>`, and
  `<dialog>` with `showModal()`. Use `role="menu"` only for a command menu with
  arrow-key support, not site navigation.
- **Visible text as the accessible name.** Use `aria-label` only on controls
  without it. Don't use `title` as a tooltip.
- **`outline` for focus rings.** Make it at least 2px, with 3:1 contrast against
  adjacent colors. Forced-colors mode removes a `box-shadow` ring.
- **Form errors.** Link each message to its field with `aria-describedby`. Set
  `aria-invalid` only after validation. A placeholder isn't a label.
- **Live regions.** Put the empty region in the initial HTML. Use
  `role="status"` for updates, `role="alert"` only for blocking errors. Don't
  announce a change an ARIA state already reports.
- **Reduced motion.** Remove parallax and large movement. Keep short fades.
- **Dragging and sign-in.** Offer a single-click alternative to each drag. Let
  users paste passwords; don't add puzzles.
