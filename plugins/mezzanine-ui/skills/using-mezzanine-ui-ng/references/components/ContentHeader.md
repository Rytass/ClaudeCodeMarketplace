# ContentHeader

> ⚠️ Internal helper — `MznContentHeader` is projected into `MznSection` (via `[mznContentHeader]`) or composed inside `MznPageHeader` to render a titled header row. You can use it directly when composing a `mznSection`, but avoid using it as a standalone component outside that context.

> **Source**: [GitHub Source](https://github.com/Mezzanine-UI/mezzanine/tree/main/packages/ng/content-header) · Verified 1.0.0-rc.26 (2026-11-22)

Section/page header with title, optional description, and content projection slots for actions and breadcrumbs.

## Import

```ts
import { MznContentHeader } from '@mezzanine-ui/ng/content-header';
import type {
  ContentHeaderSize,
  ContentHeaderTitleComponent,
} from '@mezzanine-ui/ng/content-header';
```

## Selector

`[mznContentHeader]` — component applied to a host element (typically `<header>`).

## Exports

`ContentHeaderTitleComponent` is a type alias exported from the same package:

```ts
type ContentHeaderTitleComponent = 'h1' | 'h2' | 'h3' | 'h4' | 'h5' | 'h6' | 'p';
```

## Inputs

| Input              | Type                          | Default     | Description                                                           |
| ------------------ | ----------------------------- | ----------- | --------------------------------------------------------------------- |
| `title`            | `string` (**required**)       | —           | Header title text                                                     |
| `description`      | `string \| undefined`         | —           | Optional description below the title                                  |
| `size`             | `ContentHeaderSize`           | `'main'`    | `'main' \| 'sub'` — controls text size                               |
| `showBackButton`   | `boolean`                     | `false`     | Auto-renders a back icon button; emits `backClick` when clicked       |
| `backButtonLabel`  | `string`                      | `'Back'`    | Accessible name (`aria-label`) of the auto-rendered back button; translate it together with the rest of the UI copy |
| `titleComponent`   | `ContentHeaderTitleComponent \| undefined` | — | Override the heading HTML tag; defaults to `'h1'` for `main`, `'h2'` for `sub` |

> Inputs declared with signal API (`input()`, `model()`) accept both static and reactive values.

## Outputs

| Output       | Type                      | Description                                                      |
| ------------ | ------------------------- | ---------------------------------------------------------------- |
| `backClick`  | `OutputEmitterRef<void>`  | Emitted when the auto-rendered back button is clicked. Binding this output alone does NOT show the button — set `showBackButton` to `true` as well. |

## Usage

```html
<!-- Inside MznSection -->
<div mznSection>
  <header mznContentHeader title="使用者清單" size="sub"></header>
  <!-- main content -->
</div>

<!-- With description and named action slot -->
<header mznContentHeader title="訂單管理" description="管理所有訂單">
  <div contentHeaderActions>
    <button mznButton variant="base-primary">新增訂單</button>
  </div>
</header>

<!-- Programmatic back button (equivalent to React onBackClick) -->
<header mznContentHeader title="訂單詳情" showBackButton (backClick)="goBack()">
  <div contentHeaderFilter>
    <input mznInput placeholder="搜尋..." />
  </div>
  <div contentHeaderActions>
    <button mznButton variant="base-primary">儲存</button>
  </div>
  <div contentHeaderUtilities>
    <button mznButton iconType="icon-only"><i mznIcon [icon]="DotHorizontalIcon"></i></button>
  </div>
</header>

<!-- Custom header tag -->
<header mznContentHeader title="子區塊" size="sub" titleComponent="h3"></header>
```

### Content projection slots

| Slot attribute              | Description                                    |
| --------------------------- | ---------------------------------------------- |
| `[contentHeaderBackButton]` | Custom back button (only shown when `size='main'` and `showBackButton` is `false`) |
| `[contentHeaderFilter]`     | Filter / search area                           |
| `[contentHeaderActions]`    | Primary action buttons                         |
| `[contentHeaderUtilities]`  | Icon-only utility buttons (right-most)         |

> **不要直接把 `<button mznButton>` 寫成 `mznContentHeader` 的子代** — 必須包在上述具備 slot attribute 的 wrapper（如 `<div contentHeaderActions>`）內。沒有 slot attribute 的 child 會落在 unnamed `ng-content`，視覺上**畫面位置會錯亂、甚至完全不顯示**。

> **Action 區的 button variant**：建議只用 `base-primary` / `base-secondary` / `destructive-secondary`，其他 variant 不在 ContentHeader 視覺規範內，會破壞 figma 排版。Utility slot 必須使用 `iconType="icon-only"` 的 button。
>
> **與 React 的差異（rc.26 原始碼驗證）**：`MznContentHeader` 是純 content projection（`content-header.component.ts` 只有 `<ng-content select>`），**不過濾 variant、不丟棄包裝元件、不強制子按鈕的 `type`／`size`**；`MznPageHeader` 也只是 `<ng-content />`，不強制 `size="main"`。因此 React 的「`type="submit"` 被覆寫」「Button 縮不成 sub」在 Angular 不成立。但 `mznButton` 不設 `type`，在 `<form>` 內預設為 submit，非送出用途請明確寫 `type="button"`。

## Notes

- `title` is `input.required<string>()` — omitting it throws a runtime error.
- `showBackButton` causes the component to render its own icon button. When `[contentHeaderBackButton]` slot content is also projected, the auto-rendered button takes precedence (slot is hidden).
- `MznSection` projects `[mznContentHeader]` into the first slot automatically; no additional wrapping is needed.
- `MznContentHeaderResponsive` (`content-header-responsive.component.ts`) （selector `[mznContentHeaderResponsive]`，`@experimental`；required input `breakpoint: ResponsiveBreakpoint` = `'above1080px' | 'above680px' | 'below1080px' | 'below680px' | 'between680and1080px'`，包住子內容依斷點顯示/隱藏）provides a responsive variant for mobile-adaptive layouts; it is **not** re-exported from the sub-path `index.ts` (only `MznContentHeader`, `ContentHeaderSize`, `ContentHeaderTitleComponent` are public).
