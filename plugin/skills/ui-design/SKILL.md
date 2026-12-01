---
name: ui-design
description: "House rules for user-facing UI: task-first hierarchy, design system choice, tokens, UI states, and a WCAG 2.2 AA floor for semantics, focus, and forms. Use when building or changing a screen, component, form, layout, or styling."
---

# UI design

## Iron law

Start from the user's task and its hierarchy, remove any element the task
doesn't need, and treat WCAG 2.2 AA as the floor.

## Rules

1. A screen has one visually dominant primary action and an information
   order that survives a squint test. Remove elements that don't improve
   comprehension, trust, or action. Use a card only to group repeated peer
   items or to frame a tool surface. Design loading, empty, error, disabled,
   and success states with the layout.
2. Define the user task, states, and flow before choosing a framework. Use
   the product's design system, else the HIG on Apple platforms, Material 3
   on Android, and Carbon for web tools.
3. A small token system covers spacing, type, color, radius, and motion. No
   one-off values in committed CSS; extend the tokens. Only a browser or
   platform quirk gets a local value, with a comment saying why.
6. Native HTML before ARIA. Every interactive element has a name, role,
   value, state, and keyboard behavior. Focus is visible: at least a 2px
   outline at 3:1 contrast against both adjacent surfaces, with a Forced
   Colors fallback. Tab order follows DOM order, with no positive
   `tabindex`. Restore focus when a modal or overlay closes.
7. Forms have explicit labels, grouped controls, errors tied to their
   fields, and no placeholder-only instructions. Dragging has a
   single-pointer alternative. Authentication never depends on a cognitive
   test.
8. Automated checks catch only part of the problem. Test meaningful UI
   changes by keyboard, and custom controls, dialogs, menus, tabs, forms,
   and live updates with a screen reader. Report what remains untested.

## Workflow

1. Name the user's task, its primary action, and the states it passes
   through.
2. Lay out the hierarchy with every state from Rule 1, using the design
   system and tokens.
3. Build with native elements first; read `references/accessibility.md`
   before any widget it lists.
4. Walk the flow by keyboard, then with a screen reader for custom
   controls, and report what you could not test.

## Done when

- The screen has one primary action and all five states.
- Every control works by keyboard with visible focus.
- Committed CSS uses tokens, apart from commented platform quirks.

## References

- `references/accessibility.md`: read before writing modals, live regions,
  menus, tooltips, composite widgets, required or error fields, icon-only
  controls, SVG icons, focus rings, or reduced-motion and forced-colors CSS.
- `references/canon.md`: read when choosing a font, type scale, spacing, or
  density default, or before building a tool, dashboard, admin, or CRUD
  screen.
