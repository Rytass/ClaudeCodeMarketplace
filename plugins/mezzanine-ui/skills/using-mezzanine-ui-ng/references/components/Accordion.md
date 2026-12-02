# Accordion

> **Source**: [GitHub Source](https://github.com/Mezzanine-UI/mezzanine/tree/main/packages/ng/accordion) · Verified 1.0.0-rc.26 (2026-11-22)

Collapsible content block with animated expand/collapse. Supports controlled (`expanded`) and uncontrolled (`defaultExpanded`) modes. Sub-components communicate via injection tokens: `MZN_ACCORDION_CONTROL` (accordion internals), `MZN_ACCORDION_GROUP` (provided by `MznAccordionGroup`, which manages mutual exclusion), and `MZN_BUTTON_GROUP` (provided by `MznAccordionActions` for its button row). All three are internal wiring — consumers never provide them.

## Import

```ts
import {
  MznAccordion,
  MznAccordionTitle,
  MznAccordionContent,
  MznAccordionActions,
  MznAccordionGroup,
} from '@mezzanine-ui/ng/accordion';
```

## Selectors

| Selector                   | Role                                               |
| -------------------------- | -------------------------------------------------- |
| `[mznAccordion]`           | Root accordion host (directive-style component)    |
| `[mznAccordionTitle]`      | Clickable title row with chevron icon              |
| `[mznAccordionContent]`    | Content region; mounted/unmounted by parent        |
| `[mznAccordionActions]`    | Button group projected into `[actions]` slot       |
| `[mznAccordionGroup]`      | Container that coordinates multiple accordions     |

## MznAccordion — Inputs

| Input             | Type                  | Default     | Description                                              |
| ----------------- | --------------------- | ----------- | -------------------------------------------------------- |
| `defaultExpanded` | `boolean`             | `false`     | Initial expanded state (uncontrolled; read once on init) |
| `disabled`        | `boolean`             | `false`     | Disables toggle interaction                              |
| `expanded`        | `boolean \| undefined` | `undefined` | Controlled expanded state                                |
| `size`            | `'main' \| 'sub'`    | `'main'`    | Visual size; overridden by parent `mznAccordionGroup`    |
| `title`           | `string`              | —           | Shorthand for rendering a title without custom markup    |

> Inputs declared with signal API (`input()`, `model()`) accept both static and reactive values.

## MznAccordion — Outputs

| Output           | Type                     | Description                            |
| ---------------- | ------------------------ | -------------------------------------- |
| `expandedChange` | `OutputEmitterRef<boolean>` | Fires when the accordion is toggled    |

## MznAccordionGroup — Inputs

| Input       | Type              | Default  | Description                                          |
| ----------- | ----------------- | -------- | ---------------------------------------------------- |
| `size`      | `'main' \| 'sub'` | `'main'` | Propagated down to every `MznAccordion` child        |
| `exclusive` | `boolean`         | `false`  | When `true`, at most one accordion is open at a time |

## MznAccordionActions — Inputs

| Input         | Type                     | Default            | Description                    |
| ------------- | ------------------------ | ------------------ | ------------------------------ |
| `variant`     | `ButtonVariant`          | `'base-primary'`   | Default variant for child buttons |
| `size`        | `ButtonSize`             | `'main'`           | Default size for child buttons |
| `disabled`    | `boolean`                | `false`            | Propagated disabled state      |
| `fullWidth`   | `boolean`                | `false`            | Stretch to full width          |
| `orientation` | `ButtonGroupOrientation` | `'horizontal'`     | Row or column layout           |

## ControlValueAccessor

No — Accordion is a display/interaction component with no form binding.

## Usage

```html
<!-- Basic uncontrolled -->
<div mznAccordion>
  <div mznAccordionTitle id="faq-1">常見問題</div>
  <div mznAccordionContent>
    <p>這裡是詳細說明。</p>
  </div>
</div>

<!-- Controlled -->
<div mznAccordion [expanded]="isOpen" (expandedChange)="isOpen = $event">
  <div mznAccordionTitle>設定</div>
  <div mznAccordionContent>內容</div>
</div>

<!-- With actions in title -->
<div mznAccordion>
  <div mznAccordionTitle>
    進階設定
    <div actions mznAccordionActions>
      <button mznButton variant="base-secondary" size="sub">編輯</button>
    </div>
  </div>
  <div mznAccordionContent>內容</div>
</div>

<!-- Exclusive group -->
<div mznAccordionGroup [exclusive]="true" size="sub">
  <div mznAccordion title="問題一"><div mznAccordionContent>答案一</div></div>
  <div mznAccordion title="問題二"><div mznAccordionContent>答案二</div></div>
</div>
```

## Notes

- The animation uses a two-phase state machine (`pre-enter → entering → entered → pre-exit → exiting → exited`) driven by double `requestAnimationFrame` to reliably trigger CSS height transitions — identical in behaviour to the React `react-transition-group` implementation.
- `MznAccordionTitle` reads its host `id` attribute at `ngOnInit` to wire ARIA attributes (`aria-controls`, `aria-labelledby`) between title and content. Always supply a stable `id` when accessibility is required.
- `MznAccordionGroup` with `exclusive=true` collapses sibling accordions by calling their `onToggle(false)` method via `contentChildren` — this means only `MznAccordion` descendant components participate, not generic attribute hosts.
- **內容寬度固定上限 560px**：`mznAccordionContent` 的 `max-width` 為 `--mzn-spacing-size-container-broad`（560px，`core/src/accordion/_accordion-styles.scss`），`size`（`main`／`sub`）只影響標題，不影響內容寬度。內容超過 560px 會被截在左側。需要更寬的內容改用 `mznSection`，或在包住 Accordion 的 wrapper 上覆寫該 token（該 token 也被其他元件使用，不要設在全域）。
