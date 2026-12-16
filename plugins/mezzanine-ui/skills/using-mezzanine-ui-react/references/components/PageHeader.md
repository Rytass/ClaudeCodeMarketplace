# PageHeader Component

> **Category**: Navigation
>
> **Storybook**: `Navigation/PageHeader`
>
> **Source**: [GitHub Source](https://github.com/Mezzanine-UI/mezzanine/tree/main/packages/react/src/PageHeader) · Verified 1.11.0 (2026-12-02)

Page header component for displaying page-level navigation and titles. Contains breadcrumb and content header.

## Import

```tsx
import { PageHeader } from '@mezzanine-ui/react';
import type { PageHeaderProps } from '@mezzanine-ui/react';
```

> **Live Examples**: [View in Storybook](https://storybook.mezzanine-ui.org/react/?path=/docs/navigation-pageheader--docs) — 當行為不確定時，Storybook 的互動範例為權威參考。

---

## Type Definitions

```ts
type PageHeaderChild =
  | ReactElement<BreadcrumbProps>
  | ReactElement<ContentHeaderProps>
  | null | undefined | false;

type PageHeaderProps = NativeElementPropsWithoutKeyAndRef<'header'> & {
  children?: PageHeaderChild | PageHeaderChild[];
};
```

---

## PageHeader Props

> Extends `NativeElementPropsWithoutKeyAndRef<'header'>`.

| Property   | Type                                  | Default | Description                                  |
| ---------- | ------------------------------------- | ------- | -------------------------------------------- |
| `children` | `PageHeaderChild \| PageHeaderChild[]`| -       | Breadcrumb and/or ContentHeader sub-components |

---

## Children Validation (重要 — 過濾並警告)

PageHeader 在 runtime 透過 `flattenChildren` + `isValidElement` + `child.type === Breadcrumb || child.type === ContentHeader` 檢查每個直接子元素。**任何不在白名單內的元件都會被丟棄並 console.warn**：

```
[Mezzanine][PageHeader] only accepts Breadcrumb or ContentHeader as its children.
```

### 接受的 children

| 元件 | 數量 | 備註 |
| --- | --- | --- |
| `Breadcrumb` | 0 或 1 | 多個 → warning（`only accepts one Breadcrumb as its child.`）+ **後者覆蓋前者**（實際保留的是最後一個，而非第一個） |
| `ContentHeader` | 必為 1 | 缺少 → **console.error**（`requires a ContentHeader as its child.`，非 warning）；多個 → warning + 後者覆蓋前者；`size` 強制改寫為 `'main'`，手動指定會觸發 warning 且無效 |

### 常見錯誤

```tsx
// ❌ 自訂 div / Typography 包住 ContentHeader
<PageHeader>
  <div className={styles.head}>
    <ContentHeader title="X" />
  </div>
</PageHeader>

// ❌ 多個 Breadcrumb
<PageHeader>
  <Breadcrumb items={a} />
  <Breadcrumb items={b} />   {/* warning，且 items={a} 會被覆蓋丟棄，最終只顯示 items={b} */}
  <ContentHeader title="X" />
</PageHeader>

// ❌ 自行嘗試插入工具列 / Tab
<PageHeader>
  <Breadcrumb items={a} />
  <ContentHeader title="X" />
  <Tab>...</Tab>             {/* warning + drop — Tab 應放在 Section */}
</PageHeader>

// ✅ 正確
<PageHeader>
  <Breadcrumb items={a} />
  <ContentHeader title="X">
    <Button>Save</Button>
  </ContentHeader>
</PageHeader>
```

> **Note**: `ContentHeader` is not exported from the `@mezzanine-ui/react` main entry; it must be imported from the sub-path `@mezzanine-ui/react/ContentHeader`.
>
> **ContentHeader status**: Never exported from the `@mezzanine-ui/react` main entry — verified against the published `src/index.ts` of every release from 1.0.0 through 1.11.0 — and never marked `@deprecated` in source. It **remains required** by PageHeader — a PageHeader must contain exactly one ContentHeader child, enforced by the type `PageHeaderChild = ReactElement<BreadcrumbProps> | ReactElement<ContentHeaderProps>`. Import via sub-path and use as shown in the examples below. See [ContentHeader.md](ContentHeader.md) for the full API.

---

## Usage Examples

### Basic Usage

```tsx
import { PageHeader, Breadcrumb, Button } from '@mezzanine-ui/react';
import ContentHeader from '@mezzanine-ui/react/ContentHeader';

<PageHeader>
  <Breadcrumb
    items={[
      { name: 'Home', href: '/' },
      { name: 'Product Management', href: '/products' },
      { name: 'Add Product' },
    ]}
  />
  <ContentHeader
    title="Add Product"
    description="Fill in the information below to add a product"
  >
    <Button variant="base-secondary">Cancel</Button>
    <Button>Save</Button>
  </ContentHeader>
</PageHeader>
```

### With Back Button

```tsx
<PageHeader>
  <Breadcrumb
    items={[
      { name: 'Home', href: '/' },
      { name: 'Settings' },
    ]}
  />
  <ContentHeader
    title="Account Settings"
    onBackClick={() => router.back()}
  >
    <Button>Save Changes</Button>
  </ContentHeader>
</PageHeader>
```

### Without Breadcrumb

```tsx
<PageHeader>
  <ContentHeader
    title="Dashboard"
    description="Welcome back"
  >
    <Button>Add Report</Button>
  </ContentHeader>
</PageHeader>
```

### With Search and Filter

```tsx
<PageHeader>
  <Breadcrumb
    items={[
      { name: 'Home', href: '/' },
      { name: 'Order Management' },
    ]}
  />
  <ContentHeader
    title="Order List"
    filter={{
      variant: 'search',
      placeholder: 'Search orders...',
      onChange: handleSearch,
    }}
  >
    <Button variant="base-secondary">Export</Button>
    <Button>Add Order</Button>
  </ContentHeader>
</PageHeader>
```

---

## Component Structure

```
+------------------------------------------------------+
| PageHeader                                            |
| +--------------------------------------------------+ |
| | Breadcrumb                                        | |
| | Home > Product Management > Add Product           | |
| +--------------------------------------------------+ |
| +--------------------------------------------------+ |
| | ContentHeader                                     | |
| | [Back] Add Product    [Search] [Secondary] [Primary]| |
| |        Fill in the information...                 | |
| +--------------------------------------------------+ |
+------------------------------------------------------+
```

---

## Figma Mapping

| Figma Variant                     | React Props                              |
| --------------------------------- | ---------------------------------------- |
| `PageHeader / With Breadcrumb`    | Includes Breadcrumb                      |
| `PageHeader / Without Breadcrumb` | Does not include Breadcrumb              |
| `PageHeader / With Back`          | ContentHeader has `onBackClick`          |
| `PageHeader / With Actions`       | ContentHeader has children (buttons)     |

---

## Best Practices (最佳實踐)

### 容器與內容對齊 (Container & Body Alignment) — 重要

`PageHeader` 內建水平/垂直 padding（CSS：`padding: spacious spacious 0`，水平對應 `--mzn-spacing-padding-horizontal-spacious`，預設 16px / compact 14px）。**這個 padding 從 React props 上看不到**，因此頁面骨架要遵循：

1. **不變條件**：`PageHeader` 標題左緣 = `Section` 內容左緣。兩者各自帶 `horizontal-spacious`，放在同一個容器 `.content` 下就會對齊。
2. **外側留白由 `.content` 統一決定，且要同時包住 `PageHeader` 與 `Section`** — 頁面與 `Section` 同色（白底）不加水平 padding；不同色（灰底卡片）加 `padding-inline: horizontal-spacious`。只包住 `Section` 的 wrapper 不單獨加水平 padding，否則 Section 內容多縮 16px；表格 / 表單等無自帶內距的內容放進 `Section`。
3. **`PageFooter` 放在 `.content` 之外** — `PageFooter` 也自帶 padding（`8px / 16px`）與 `border-top`，必須滿版，不可放進 `Section` 或有水平 padding 的容器內。
4. **垂直間距用 container 的 `row-gap`** — `PageHeader` 的 `padding-bottom` 是 `0`（刻意留給 container 分配），建議 `row-gap: var(--mzn-spacing-gap-calm)`；不要補 `margin-bottom`。

```tsx
// ✅ 正確
<div className={styles.page}>
  <div className={styles.content}>        {/* 水平 padding 只在此決定；row-gap 分隔區塊 */}
    <PageHeader>...</PageHeader>
    <Section>                             {/* 自帶內距 */}
      <Table ... />
    </Section>
  </div>
  <PageFooter ... />                      {/* 在 .content 之外，border-top 滿版 */}
</div>
```

```scss
.page {
  display: flex;
  flex-direction: column;
}

.content {
  display: flex;
  flex: 1;
  flex-direction: column;
  padding-block-end: var(--mzn-spacing-padding-vertical-spacious);
  row-gap: var(--mzn-spacing-gap-calm);
  // 同色頁面不加水平 padding；灰底頁面加：
  // padding-inline: var(--mzn-spacing-padding-horizontal-spacious);
}
```

詳見 [PATTERNS.md → Page Body Alignment with PageHeader](../PATTERNS.md#page-body-alignment-with-pageheader-重要--容易忽略)。

### 場景推薦 (Scenario Recommendations)

| 場景 | 推薦做法 | 相關元件 |
| --- | --- | --- |
| 多層級導航 | 包含 `Breadcrumb` 顯示當前位置 | `Breadcrumb` |
| 簡單頁面 | 僅使用 `ContentHeader` 無需面包屑 | `ContentHeader` |
| 返回功能 | 在 `ContentHeader` 設定 `onBackClick` | `onBackClick` |
| 搜尋和篩選 | 使用 `ContentHeader` 的 `filter` 屬性 | `filter` |
| 頁面操作按鈕 | 在 `ContentHeader` children 放置操作按鈕 | `children` |
| 描述信息 | 使用 `ContentHeader` 的 `description` 屬性 | `description` |
| 響應式設計 | 在小螢幕上隱藏冗餘元素 | Media queries |

### 常見錯誤 (Common Mistakes)

1. **缺少 ContentHeader**
   - ❌ 誤：`<PageHeader><Breadcrumb ... /></PageHeader>` 只有面包屑
   - ✅ 正確：必須包含 `ContentHeader`，面包屑是可選的
   - 範例：至少要有 `<ContentHeader title="..." />`

2. **多層 Breadcrumb**
   - ❌ 誤：包含多個 `Breadcrumb` 組件
   - ✅ 正確：最多只能有一個 `Breadcrumb`
   - 影響：多個會導致重複或覆蓋

3. **自訂 ContentHeader size**
   - ❌ 誤：手動設定 `<ContentHeader size="sub" />`
   - ✅ 正確：不設定 `size`，自動為 `main`
   - 影響：確保一致的視覺層級

4. **未結構化導航**
   - ❌ 誤：深層導航不使用面包屑
   - ✅ 正確：超過 2 層導航結構建議使用面包屑
   - 範例：`Home > Products > Category > Item` 需面包屑

5. **按鈕位置混亂**
   - ❌ 誤：操作按鈕放在 `Breadcrumb` 下方
   - ✅ 正確：操作按鈕放在 `ContentHeader` children
   - 範例：`<ContentHeader><Button /></ContentHeader>`

6. **水平 padding 只包住一部分內容，標題與 Section 內容左緣錯開**
   - ❌ 誤：只包住 `Section` 的 wrapper 加了 `padding-inline`（標題 256px、內容 272px）；或灰底頁面的 padding 只包 `PageHeader`、`Section` 在容器之外
   - ✅ 正確：由 `.content` 同時包住 `PageHeader` 與 `Section`，同色頁面不加水平 padding、灰底頁面加 `horizontal-spacious`；無自帶內距的內容放進 `Section`
   - 影響：標題文字與下方表格 / 表單左緣會錯開，視覺破裂

7. **PageHeader 內的按鈕無法縮成 `sub`**
   - ❌ 誤：`<ContentHeader><Button size="sub">…</Button></ContentHeader>`（`size` 被強制成 `main`，只有 console.warn）
   - ✅ 正確：接受 main 尺寸；要 sub 尺寸的 header 用 `Section` 的 `contentHeader`（強制 sub）。`type="submit"` 同樣被覆寫成 `button`，見 [ContentHeader](ContentHeader.md)。

### 核心建議 (Core Recommendations)

1. **必須包含 ContentHeader**：PageHeader 必須包含一個 `ContentHeader`
2. **面包屑可選**：面包屑可選，但導航層級多時推薦使用
3. **大小自動設定**：`ContentHeader` 的大小自動設為 main
4. **語義化**：正確使用 `<header>` 標籤提升可訪問性
5. **響應式考量**：考慮在小螢幕上隱藏某些元素
