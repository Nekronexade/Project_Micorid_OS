# Micorid Horizon design system

Horizon is a Micorid-owned design language combining Material 3 Expressive-inspired component behavior with macOS desktop ergonomics. It is not Google's official Material 3 implementation and does not copy Apple's proprietary assets.

## System layers

- **KDE Plasma / KWin:** desktop panels, global menu, task dock, window management, notifications and system shell.
- **KDE color schemes:** shared dark and light semantic colors.
- **Qt applications:** common stylesheet, rounded controls, selected states, cards, progress bars, sliders and typography.
- **GTK 3 / GTK 4:** compatibility CSS for applications that honor user GTK styles.
- **SDDM:** matching login surface.
- **Icons:** Breeze remains the fallback icon theme until the original Micorid icon family is completed.

## Visual principles

- Surfaces: deep plum-black dark mode and warm lavender-white light mode.
- Primary: lavender; secondary accents: coral and aurora teal.
- Controls: rounded, clearly selected, keyboard-focus visible and high contrast.
- Motion: short, purposeful transitions; disable or reduce effects in low-RAM mode.
- Desktop ergonomics: top global menu, centered bottom task dock, familiar traffic-light window controls as a future window-decoration task, and snap/quarter tiling as a KWin task.
- Avoid permanent stacked blur. Prefer opaque surfaces and subtle shadows on integrated graphics.

## Important compatibility note

GTK CSS is an application-level compatibility layer, not a guarantee that every GTK/libadwaita app will adopt every rule. Libadwaita apps may intentionally ignore parts of user CSS. Plasma's own QML controls are not transformed by Qt application stylesheets. A dedicated, version-matched Plasma Style and Aurorae decoration package still needs implementation and visual testing.

## Accessibility

Keep focus indicators visible, do not communicate state by color alone, preserve readable contrast, and retain keyboard navigation. Rounded controls must not reduce hit targets.
