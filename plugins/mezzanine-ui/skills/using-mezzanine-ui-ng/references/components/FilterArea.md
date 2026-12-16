# FilterArea

> **Source**: [GitHub Source](https://github.com/Mezzanine-UI/mezzanine/tree/main/packages/ng/filter-area) · Verified 1.0.0-rc.26 (2026-11-22)

Multi-row filter form container with built-in expand/collapse and submit/reset actions. Composes `MznFilterLine` rows (each containing `MznFilter` field wrappers). By default only the first row is visible; additional rows are revealed with an expand toggle.

## Import

```ts
import {
  MznFilterArea,
  MznFilterLine,
  MznFilter,
} from '@mezzanine-ui/ng/filter-area';

// 型別同樣由 ng sub-path 匯出（re-export 自 @mezzanine-ui/core/filter-area）
import type {
  FilterAreaButtonProps,
  FilterAreaSize,
  FilterAlign,
  FilterAreaActionsAlign,
  FilterAreaRowAlign,
  FilterSpan,
} from '@mezzanine-ui/ng/filter-area';
```

## Selectors

| Selector           | Role                                                          |
| ------------------ | ------------------------------------------------------------- |
| `[mznFilterArea]`  | Container; manages expand/collapse, submit/reset              |
| `[mznFilterLine]`  | Single row of filter fields                                   |
| `[mznFilter]`      | Individual field wrapper with span/alignment controls         |

## MznFilterArea — Inputs

| Input               | Type                     | Default     | Description                                                 |
| ------------------- | ------------------------ | ----------- | ----------------------------------------------------------- |
| `size`              | `FilterAreaSize`         | `'main'`    | Propagated to all child form inputs via DI context          |
| `submitText`        | `string`                 | `'Search'`  | Submit button label                                         |
| `resetText`         | `string`                 | `'Reset'`   | Reset button label                                          |
| `isDirty`           | `boolean`                | `true`      | When `false`, reset button is disabled                      |
| `actionsAlign`      | `FilterAreaActionsAlign` | `'end'`     | `'start' \| 'center' \| 'end'` — button row alignment      |
| `rowAlign`          | `FilterAreaRowAlign`     | `'center'`  | `'start' \| 'center' \| 'end'` — vertical alignment of items within a row |
| `submitButtonType`  | `'button' \| 'submit' \| 'reset'` | `'button'` | HTML button type for submit               |
| `resetButtonType`   | `'button' \| 'submit' \| 'reset'` | `'button'` | HTML button type for reset                |
| `loading`           | `boolean \| undefined`   | `undefined` | 送出按鈕是否顯示 loading；loading 時點擊會被忽略。有設定時優先於 `submitButtonProps.loading` |
| `submitButtonProps` | `FilterAreaButtonProps`  | —           | 送出按鈕的額外設定；`loading` 會被 `loading` input 覆寫      |
| `resetButtonProps`  | `FilterAreaButtonProps`  | —           | 重設按鈕的額外設定；`disabled` 會與 `isDirty` 合併（reset 預設 variant 為 `'base-secondary'`） |

> Inputs declared with signal API (`input()`) accept both static and reactive values.

### FilterAreaButtonProps

`size` 與 `type` 由 FilterArea 控制，因此不開放（React 為完整 `ButtonProps`，Angular 僅為以下子集）。

| 欄位       | Type            | Description  |
| ---------- | --------------- | ------------ |
| `disabled` | `boolean`       | 是否禁用     |
| `loading`  | `boolean`       | 是否載入中   |
| `variant`  | `ButtonVariant` | 按鈕樣式變體 |

## MznFilterArea — Outputs

| Output          | Type                    | Description              |
| --------------- | ----------------------- | ------------------------ |
| `filterSubmit`  | `OutputEmitterRef<void>` | Submit button clicked   |
| `filterReset`   | `OutputEmitterRef<void>` | Reset button clicked    |

## MznFilter — Inputs

| Input      | Type           | Default     | Description                                                          |
| ---------- | -------------- | ----------- | -------------------------------------------------------------------- |
| `span`     | `FilterSpan`   | `2`         | Column span within the 6-column grid row (1–6)                      |
| `grow`     | `boolean`      | `false`     | Allow field to grow and fill remaining space (overrides `span`)      |
| `align`    | `FilterAlign`  | `'stretch'` | Vertical alignment: `'start' \| 'center' \| 'end' \| 'stretch'`        |
| `minWidth` | `string`       | —           | Optional minimum width of the field (e.g. `'200px'`); sets `min-width` inline style |

## ControlValueAccessor

No — `MznFilterArea` is a layout container. Use standard form controls (`formControl`, `ngModel`) on the input elements projected inside `mznFilter`.

## 版面 padding 契約 (重要 — size 決定是否貼邊)

`mznFilterArea` 的 `size` input **預設為 `'main'`**（`filter-area.component.ts`），而 `size="main"` 在 core SCSS 帶有自己的 gutter：

```scss
.mzn-filter-area--main {
  padding-inline: var(--mzn-spacing-padding-horizontal-spacious); // 16px / compact 14px
  padding-top: var(--mzn-spacing-padding-vertical-spacious);      // 16px / compact 12px
}
```

與 `mznPageHeader` 同構（同樣沒有 bottom padding，靠 container `row-gap` 分隔）。因此：

- **`size="main"`（頁面級 filter）** — 必須是 `.page__content` 的**直接子代**，與 `mznPageHeader` 同層，左緣自然對齊標題（灰底頁面 `.page__content` 有水平 padding 時兩者一起內縮）。放進 `mznSection` 或其他帶水平 padding 的 wrapper 會變成 16 + 16 = 32px 的雙層內縮；`.page__content` 層用 `main`。
- **`size="sub"`（Section 內的 filter）** — 沒有任何 padding，由 `mznSection` 的 16px 負責。透過 `mznSection` 的 filter 插槽 傳入時，Section 會**自動**改寫成 `size="sub"`，不需手動指定。
- 手動把 `mznFilterArea` 放進 `mznSection` 的 children（而非 `filterArea` prop）時，**要自己指定 `size="sub"`**，否則會多出 16px。

詳見 SKILL.md → **Page Layout Skeleton (必讀 — 版面 padding 契約)**。

## Usage

```html
<!-- Basic filter area with two rows -->
<div mznFilterArea
  submitText="搜尋"
  resetText="重設"
  [isDirty]="form.dirty"
  (filterSubmit)="onSearch()"
  (filterReset)="onReset()"
>
  <!-- First row (always visible) -->
  <div mznFilterLine>
    <div mznFilter [span]="2">
      <label>關鍵字</label>
      <input mznInput [formControl]="keywordCtrl" />
    </div>
    <div mznFilter [span]="2">
      <label>狀態</label>
      <div mznSelect [formControl]="statusCtrl" [options]="statusOptions"></div>
    </div>
  </div>

  <!-- Second row (hidden by default, revealed on expand) -->
  <div mznFilterLine>
    <div mznFilter [span]="3">
      <label>日期範圍</label>
      <div mznDateRangePicker [formControl]="dateRangeCtrl"></div>
    </div>
  </div>
</div>
```

```ts
import { MznFilterArea, MznFilterLine, MznFilter } from '@mezzanine-ui/ng/filter-area';
import { FormControl, FormGroup } from '@angular/forms';

readonly form = new FormGroup({
  keyword: new FormControl(''),
  status: new FormControl<string | null>(null),
  dateRange: new FormControl(null),
});

get keywordCtrl(): FormControl { return this.form.get('keyword') as FormControl; }
get statusCtrl(): FormControl { return this.form.get('status') as FormControl; }

onSearch(): void {
  const values = this.form.value;
  // perform search with values
}

onReset(): void {
  this.form.reset();
}
```

## MznFilterLine

`MznFilterLine` has no public inputs. It auto-hides non-first rows via the `MZN_FILTER_AREA_CONTEXT` DI token: when the parent `[mznFilterArea]`'s `expanded` state is `false`, any `[mznFilterLine]` that is not the first sibling sets `display: none` on its host. No explicit input is required on `[mznFilterLine]` itself.

## Notes

- `MznFilterArea` injects `size` to child components via `MZN_FILTER_AREA_CONTEXT`. Input components inside `mznFilter` that read this context will automatically resize.
- `FilterSpan` ranges from `1` to `6` (six-column grid). The previous "1–4" documentation was incorrect.
- Multi-row expand/collapse is automatic: when more than one `[mznFilterLine]` is projected, a chevron toggle button appears. The first row is always visible.
- `isDirty=false` disables the reset button — useful when the form is in its default state.
- `actionsAlign='end'` right-aligns the submit/reset group; `'start'` left-aligns it, `'center'` centres it. The actions are always on the last rendered row next to the filter fields.
