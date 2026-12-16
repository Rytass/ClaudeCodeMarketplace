# PageHeader

> **Source**: [GitHub Source](https://github.com/Mezzanine-UI/mezzanine/tree/main/packages/ng/page-header) · Verified 1.0.0-rc.26 (2026-11-22)
>
> **Storybook**: https://storybook-ng.mezzanine-ui.org/?path=/docs/layout-page-header--docs

頁面標頭容器，組合 `MznBreadcrumb` 與 `MznContentHeader` 的包裝元件。`MznPageHeader` 本身是一個極簡的 shell component，不接受任何 inputs，僅提供語意化 `role="banner"`、`class="mzn-page-header"` 以及 `<ng-content>` 插槽供子元件填入。

## Import

```ts
import { MznPageHeader } from '@mezzanine-ui/ng/page-header';
// 通常配合以下元件一起使用：
import { MznBreadcrumb } from '@mezzanine-ui/ng/breadcrumb';
import { MznContentHeader } from '@mezzanine-ui/ng/content-header'; // 若有使用
```

## Selector

`[mznPageHeader]` — attribute-selector component（無 exportAs），建議 host element 為 `<header>`：`<header mznPageHeader>`

## Inputs

`MznPageHeader` 無任何 inputs。

## Outputs

`MznPageHeader` 無任何 outputs。

## Usage

```html
<!-- 組合 Breadcrumb + ContentHeader -->
<header mznPageHeader>
  <nav
    mznBreadcrumb
    [items]="breadcrumbItems()"
    aria-label="Breadcrumb"
  ></nav>
  <header mznContentHeader
    title="商品管理"
    description="管理系統中的所有商品資料"
  >
    <div contentHeaderActions>
      <button mznButton variant="base-primary" (click)="createProduct()">
        新增商品
      </button>
    </div>
  </header>
</header>

<!-- 頁腳通常配合 MznPageFooter 一起使用 -->
<div class="page">
  <!-- .page__content 同時包住 PageHeader 與 Section，水平 padding 只在這裡決定 -->
  <div class="page__content">
    <header mznPageHeader>
      <nav mznBreadcrumb [items]="breadcrumb()"></nav>
    </header>

    <div mznSection>
      <!-- 頁面主體 -->
    </div>
  </div>

  <!-- PageFooter 在 .page__content 之外，border-top 才會滿版 -->
  <div mznPageFooter type="standard" supportingActionName="取消">
    <div actions>
      <button mznButton variant="base-primary" (click)="save()">儲存</button>
    </div>
  </div>
</div>
```

```ts
import { Component, signal } from '@angular/core';
import { MznPageHeader } from '@mezzanine-ui/ng/page-header';
import { MznPageFooter } from '@mezzanine-ui/ng/page-footer';
import { MznSection } from '@mezzanine-ui/ng/section';
import { MznBreadcrumb } from '@mezzanine-ui/ng/breadcrumb';
import { MznButton } from '@mezzanine-ui/ng/button';
import type { BreadcrumbItemData } from '@mezzanine-ui/ng/breadcrumb';

@Component({
  selector: 'app-product-edit',
  imports: [MznPageHeader, MznPageFooter, MznSection, MznBreadcrumb, MznButton],
  template: `
    <div class="page">
      <div class="page__content">
        <header mznPageHeader>
          <nav mznBreadcrumb [items]="breadcrumb()"></nav>
        </header>
        <div mznSection><!-- content --></div>
      </div>
      <div mznPageFooter type="standard" supportingActionName="返回列表">
        <div actions>
          <button mznButton variant="base-primary" (click)="save()">儲存</button>
        </div>
      </div>
    </div>
  `,
})
export class ProductEditComponent {
  readonly breadcrumb = signal<readonly BreadcrumbItemData[]>([
    { id: 'products', name: '商品管理', href: '/products' },
    { id: 'edit', name: '編輯商品' },
  ]);

  save(): void { /* ... */ }
}
```

## Notes

- `MznPageHeader` 極其精簡：源碼只有 `role="banner"` 和 `hostClass`，不含任何 inputs 或 outputs。
- 實際的標題文字、Breadcrumb、操作按鈕均由放入 `<ng-content>` 的子元件負責（通常是 `MznBreadcrumb` 和 `MznContentHeader`）。
- Angular 版的 `MznPageHeader` 對應 React 版的 `<PageHeader>` 包裝容器概念，但不需要傳入任何 props，完全靠 content projection 組合內容。
- 使用 `<header>` 作為 host element 比 `<div>` 更符合語意，搭配 `role="banner"` 能讓螢幕閱讀器正確識別。

## Container & Body Alignment (重要 — 容易忽略)

`MznPageHeader` 內建水平/垂直 padding（CSS：`padding: spacious spacious 0`，水平對應 `--mzn-spacing-padding-horizontal-spacious`，預設 16px / compact 14px）。**這個 padding 來自 `_page-header-styles.scss`，在 inputs / template 上完全看不到**，是頁面排版最容易踩到的隱性陷阱。

頁面骨架請遵循：

1. **不變條件**：`mznPageHeader` 標題左緣 = `mznSection` 內容左緣。兩者各自帶 `horizontal-spacious`，放在同一個容器 `.page__content` 下就會對齊。
2. **外側留白由 `.page__content` 統一決定，且要同時包住 `mznPageHeader` 與 `mznSection`** — 頁面與 Section 同色（白底）不加水平 padding；不同色（灰底卡片）加 `padding-inline: horizontal-spacious`。只包住 Section 的 wrapper 不單獨加水平 padding，否則 Section 內容多縮 16px；表格 / 表單等無自帶內距的內容放進 `mznSection`。
3. **`mznPageFooter` 放在 `.page__content` 之外** — footer 也自帶 padding（`8px / 16px`）與 `border-top`，必須滿版，不可放進 `mznSection` 或有水平 padding 的容器內。
4. **垂直間距用 container 的 `row-gap`** — `padding-bottom` 是 `0`（刻意留給 container 分配），建議 `row-gap: var(--mzn-spacing-gap-calm)`；不要補 `margin-bottom`。

```html
<!-- ✅ 正確 -->
<div class="page">
  <div class="page__content">               <!-- 水平 padding 只在此決定；row-gap 分隔區塊 -->
    <header mznPageHeader>...</header>
    <div mznSection>                        <!-- 自帶內距 -->
      <div mznTable ...></div>
    </div>
  </div>
  <div mznPageFooter>...</div>              <!-- 在 .page__content 之外，border-top 滿版 -->
</div>
```

```scss
.page {
  display: flex;
  flex-direction: column;
}

.page__content {
  display: flex;
  flex: 1;
  flex-direction: column;
  padding-block-end: var(--mzn-spacing-padding-vertical-spacious);
  row-gap: var(--mzn-spacing-gap-calm);
  // 同色頁面不加水平 padding；灰底頁面加：
  // padding-inline: var(--mzn-spacing-padding-horizontal-spacious);
}
```

詳見 [PATTERNS.md → Page Body Alignment with MznPageHeader](../PATTERNS.md#page-body-alignment-with-mznpageheader-重要--容易忽略)。
