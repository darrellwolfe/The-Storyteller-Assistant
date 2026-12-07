# Storyteller theme

The desktop application uses the native PySide6 theme in
`storyteller/ui/themes.py`. The accompanying
[`storyteller-theme.css`](./storyteller-theme.css) and root
[`tailwind.config.js`](../tailwind.config.js) provide the same design tokens and
component examples for future web views or prototypes; they do not add a web
frontend to the application.

## Modes and tokens

Dark is the default on first launch and the first theme in the app selector.
Saved theme preferences are respected; Light is available as an alternate,
and Sepia remains available for existing users. CSS defaults to dark; set
`data-theme="light"` or `data-theme="sepia"` on the root element to switch
modes. With Tailwind, add or remove the `dark` class as appropriate for `dark:`
utilities.

| Token | Dark | Light |
| --- | --- | --- |
| Brand navy | `#1E2A44` | `#1E2A44` |
| Antique gold | `#D4A24C` | `#D4A24C` |
| Background | `#121826` | `#FAF7F0` |
| Surface | `#1A2233` | `#FFFFFF` |
| Elevated surface | `#243047` | `#F2EDE0` |
| Primary text | `#F5F1E8` | `#1E2A44` |
| Secondary text | `#B9C0CC` | `#4B5563` |
| Muted text | `#7E8795` | `#6B7280` |
| Border | `#324056` | `#D8DDE6` |
| Primary button | Navy / `#F5F1E8` text | Navy / white text |
| Accent button | Gold / `#121826` text | Gold / navy text |

Headings use a Georgia/Cambria literary serif; interface text uses Inter with
Segoe UI and Arial fallbacks; the main writing editor uses a readable serif.
Controls use 8px corners, panels 10px, and the web component examples use
subtle shadows. Focus indicators use gold, with a darker accessible gold in
Light mode. Selection uses translucent gold.

## Contrast

Ratios below use the WCAG relative-luminance formula. Text values are measured
against the stated surface; normal text needs at least 4.5:1 for WCAG AA.

| Mode and pairing | Ratio | Criterion |
| --- | ---: | --- |
| Dark primary text on background | 15.73:1 | AA text |
| Dark secondary text on background | 9.69:1 | AA text |
| Dark muted text on background | 4.89:1 | AA text |
| Dark secondary text on elevated surface | 7.22:1 | AA text |
| Dark primary button text | 12.67:1 | AA text |
| Dark accent button text | 7.66:1 | AA text |
| Light primary text on background | 13.35:1 | AA text |
| Light secondary text on background | 7.06:1 | AA text |
| Light muted text on background | 4.52:1 | AA text |
| Light secondary text on elevated surface | 6.47:1 | AA text |
| Light primary button text | 14.29:1 | AA text |
| Light accent button text | 6.17:1 | AA text |
| Dark gold focus on elevated surface | 5.71:1 | 3:1 non-text |
| Light accessible-gold focus on elevated surface | 4.87:1 | 3:1 non-text |
| Dark control border on surface / elevated surface | 3.80:1 / 3.16:1 | 3:1 non-text |
| Light control border on surface / elevated surface | 3.66:1 / 3.13:1 | 3:1 non-text |
| Dark success text (`#70C98A`) on tinted status surface | 5.38:1 | AA text |
| Dark warning text (`#E3B75E`) on tinted status surface | 5.53:1 | AA text |
| Dark error text (`#E59999`) on tinted status surface | 5.16:1 | AA text |
| Light success text (`#216B43`) on tinted status surface | 4.71:1 | AA text |
| Light warning text (`#805600`) on tinted status surface | 4.90:1 | AA text |
| Light error text (`#A33333`) on tinted status surface | 4.87:1 | AA text |

The requested muted colors do not meet AA on every elevated surface: dark
`#7E8795` is 3.64:1 on `#243047`, and light `#6B7280` is 4.14:1 on `#F2EDE0`.
Use the secondary-text token for copy on elevated panels. Some raw semantic
colors also fail as text: dark error `#C75C5C` is 4.32:1 on the dark background,
light success `#2E8B57` is 3.97:1, and light warning `#C78B1E` is 2.75:1 on the
light background. Light error `#B94A48` is 4.34:1 on the elevated surface.
The raw semantic colors are retained for tinted fills; status text and icons
use mode-specific accessible variants.

## Component examples

The CSS file contains complete rules for these example classes:

```html
<button class="ts-button">Save draft</button>
<button class="ts-button ts-button--accent">Create project</button>

<section class="ts-card">
  <h2>Chapter notes</h2>
  <p class="ts-card__meta">Updated moments ago</p>
</section>

<label>
  Scene title
  <input class="ts-input" placeholder="The crossing">
</label>

<article class="ts-editor-panel">
  Write and revise your own story here.
</article>
```

In the desktop UI, the Theme selector applies the same Dark, Light, and Sepia
palette to controls, selection, focus borders, tabs, buttons, and the writing
editor. Qt stylesheets do not provide CSS box shadows, so the native theme uses
elevated surfaces and borders instead.
