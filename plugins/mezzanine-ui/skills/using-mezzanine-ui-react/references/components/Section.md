# Section Component

> **Category**: Data Display
>
> **Storybook**: `Data Display/Section`
>
> **Source**: [GitHub Source](https://github.com/Mezzanine-UI/mezzanine/tree/main/packages/react/src/Section) · Verified 1.11.0 (2026-12-02)

Section container component for composing `ContentHeader`, `FilterArea`, `Tab`, and other sub-components to build structured page sections. The passed `contentHeader` and `filterArea` automatically receive `size="sub"`.

> **Aliases** — Panel · Fieldset · Well · Card（作為頁面區塊時）· 區塊 · 卡片式區塊 · Figma `Section / *`
> **Not for** — 圖文卡片／商品卡（用 [`Card`](Card.md) 家族）。`Section` 自帶 16px 內距與底色，**不要再幫它補 padding**；外側留白由頁面的 `.content` 決定（見下方版面 padding 契約）。

> **ContentHeader note**: `ContentHeader` is not exported from the `@mezzanine-ui/react` main entry and never has been — verified against the published `src/index.ts` of every release from 1.0.0 through 1.11.0. It is not removed, and it carries no `@deprecated` marker in source. However, it **remains internally required** by Section's `contentHeader` prop — runtime validation rejects any other component type. Import `ContentHeader` via the sub-path `@mezzanine-ui/react/ContentHeader` and continue using it as shown in the examples below. See [ContentHeader.md](ContentHeader.md) for details.

## Import

```tsx
import { Section, SectionGroup } from '@mezzanine-ui/react';
import type { SectionProps, SectionGroupProps } from '@mezzanine-ui/react';
```

> **Live Examples**: [View in Storybook](https://storybook.mezzanine-ui.org/react/?path=/docs/data-display-section--docs) — 當行為不確定時，Storybook 的互動範例為權威參考。

---

## Props

The component is typed as `PropsWithChildren<SectionProps> & RefAttributes<HTMLDivElement>`, so it accepts `children` and a standard div `ref`.

> **Important (1.11.0)**: `SectionProps extends NativeElementPropsWithoutKeyAndRef<'div'>` and the component spreads the remaining props (`...rest`: `style`, `id`, `data-*`, `aria-*`, event handlers, etc.) onto the root `<div>`. (Earlier versions of this document claimed otherwise; that no longer matches source.) `children` is rendered inside an inner `<div className="mzn-section__content">` after the slots.

| Property        | Type                               | Default | Description                                                          |
| --------------- | ---------------------------------- | ------- | -------------------------------------------------------------------- |
| `className`     | `string`                           | -       | Additional CSS class                                                 |
| `contentHeader` | `ReactElement<ContentHeaderProps>` | -       | Must be a `<ContentHeader />` element (matched by `element.type === ContentHeader`); it is cloned with `size: 'sub'` (overrides any `size` you pass). Any other valid element triggers a console warning and is **not rendered** |
| `filterArea`    | `ReactElement<FilterAreaProps>`    | -       | Must be a `<FilterArea />` element (`element.type === FilterArea`); cloned with `size: 'sub'` (overrides any `size` you pass). Any other valid element triggers a console warning and is **not rendered** |
| `tab`           | `ReactElement<TabProps>`           | -       | Must be a `<Tab />` element (`element.type === Tab`); rendered as-is (no size injection). Any other valid element triggers a console warning and is **not rendered** |
| `children`      | `ReactNode`                        | -       | Section body content, rendered after contentHeader, filterArea, and tab           |

> Section automatically injects `size="sub"` prop into the passed `contentHeader` and `filterArea` (via `cloneElement`), ensuring correct sizing in sub-sections. `tab` is passed through unchanged. Non-element values (e.g. a bare string) are silently ignored; only valid React elements of the wrong type produce the warning. `contentHeader` / `filterArea` / `tab` are not forwarded to the DOM.

---

## SectionGroup Props

SectionGroup is a layout container component that groups multiple `Section` components with a configurable direction.

> Extends `HTMLAttributes<HTMLDivElement>` — unlike `Section`, `SectionGroup` spreads remaining props (`style`, `id`, `data-*`, event handlers, etc.) onto its root `<div>`.

| Property    | Type                           | Default      | Description                                                    |
| ----------- | ------------------------------ | ------------ | -------------------------------------------------------------- |
| `className` | `string`                       | -            | Additional CSS class                                           |
| `direction` | `'horizontal' \| 'vertical'`   | `'vertical'` | Layout direction for grouped sections                          |
| `children`  | `ReactNode`                    | -            | Child elements, typically multiple `Section` components        |

---

## Render Order

The internal render order within Section is fixed as follows:

1. `contentHeader` (ContentHeader component)
2. `filterArea` (FilterArea component)
3. `tab` (Tab component)
4. `children` (body content)

---

## Usage Examples

### Basic Section

```tsx
import { Section } from '@mezzanine-ui/react';
import ContentHeader from '@mezzanine-ui/react/ContentHeader';

function BasicSection() {
  return (
    <Section
      contentHeader={<ContentHeader title="Order List" />}
    >
      <p>Order content area</p>
    </Section>
  );
}
```

### With FilterArea

```tsx
import { Filter, FilterArea, FilterLine, FormField, Input, Section } from '@mezzanine-ui/react';
import ContentHeader from '@mezzanine-ui/react/ContentHeader';

function SectionWithFilter() {
  return (
    <Section
      contentHeader={<ContentHeader title="Product Management" />}
      filterArea={
        <FilterArea>
          <FilterLine>
            <Filter>
              <FormField name="query" label="Keyword">
                <Input placeholder="Search" />
              </FormField>
            </Filter>
          </FilterLine>
        </FilterArea>
      }
    >
      <div>Product list</div>
    </Section>
  );
}
```

### With Tab Pagination

```tsx
import { Section, Tab, TabItem } from '@mezzanine-ui/react';
import ContentHeader from '@mezzanine-ui/react/ContentHeader';
import { Key, useState } from 'react';

function SectionWithTabs() {
  const [activeTab, setActiveTab] = useState<Key>('all');

  return (
    <Section
      contentHeader={<ContentHeader title="Member Management" />}
      tab={
        <Tab activeKey={activeTab} onChange={(key) => setActiveTab(key)}>
          <TabItem key="all">All</TabItem>
          <TabItem key="active">Active</TabItem>
          <TabItem key="inactive">Inactive</TabItem>
        </Tab>
      }
    >
      <div>
        {activeTab === 'all' && <p>All members</p>}
        {activeTab === 'active' && <p>Active members</p>}
        {activeTab === 'inactive' && <p>Inactive members</p>}
      </div>
    </Section>
  );
}
```

### Full Composition

```tsx
import {
  Filter,
  FilterArea,
  FilterLine,
  FormField,
  Input,
  Section,
  Tab,
  TabItem,
} from '@mezzanine-ui/react';
import ContentHeader from '@mezzanine-ui/react/ContentHeader';

function FullSection() {
  return (
    <Section
      contentHeader={
        <ContentHeader
          title="Report Overview"
          actions={[{ children: 'Export', variant: 'base-secondary' }]}
        />
      }
      filterArea={
        <FilterArea>
          <FilterLine>
            <Filter>
              <FormField name="query" label="Keyword">
                <Input placeholder="Search" />
              </FormField>
            </Filter>
          </FilterLine>
        </FilterArea>
      }
      tab={
        <Tab activeKey="daily">
          <TabItem key="daily">Daily</TabItem>
          <TabItem key="weekly">Weekly</TabItem>
          <TabItem key="monthly">Monthly</TabItem>
        </Tab>
      }
    >
      <div>Report data area</div>
    </Section>
  );
}
```

### SectionGroup - Vertical Layout (Default)

```tsx
import { Section, SectionGroup } from '@mezzanine-ui/react';
import ContentHeader from '@mezzanine-ui/react/ContentHeader';

function VerticalSectionGroup() {
  return (
    <SectionGroup direction="vertical">
      <Section
        contentHeader={<ContentHeader title="Sales Analytics" />}
      >
        <div>Sales data visualization</div>
      </Section>
      <Section
        contentHeader={<ContentHeader title="Revenue Trends" />}
      >
        <div>Revenue charts and metrics</div>
      </Section>
      <Section
        contentHeader={<ContentHeader title="Regional Performance" />}
      >
        <div>Regional breakdown</div>
      </Section>
    </SectionGroup>
  );
}
```

### SectionGroup - Horizontal Layout

```tsx
import { Section, SectionGroup } from '@mezzanine-ui/react';
import ContentHeader from '@mezzanine-ui/react/ContentHeader';

function HorizontalSectionGroup() {
  return (
    <SectionGroup direction="horizontal">
      <Section
        contentHeader={<ContentHeader title="Active Users" />}
      >
        <div>User count: 1,250</div>
      </Section>
      <Section
        contentHeader={<ContentHeader title="Total Revenue" />}
      >
        <div>Revenue: $45,000</div>
      </Section>
      <Section
        contentHeader={<ContentHeader title="Conversion Rate" />}
      >
        <div>Rate: 12.5%</div>
      </Section>
    </SectionGroup>
  );
}
```

### SectionGroup with Custom Styling

```tsx
import { Section, SectionGroup } from '@mezzanine-ui/react';
import ContentHeader from '@mezzanine-ui/react/ContentHeader';

function StyledSectionGroup() {
  return (
    <SectionGroup
      direction="horizontal"
      className="section-group-custom"
      style={{ gap: '24px' }}
    >
      <Section
        contentHeader={<ContentHeader title="Section 1" />}
        className="section-custom"
      >
        <div>Content 1</div>
      </Section>
      <Section
        contentHeader={<ContentHeader title="Section 2" />}
        className="section-custom"
      >
        <div>Content 2</div>
      </Section>
    </SectionGroup>
  );
}
```

> **Live Examples**: [View in Storybook](https://storybook.mezzanine-ui.org/react/?path=/docs/data-display-section--docs) — 當行為不確定時，Storybook 的互動範例為權威參考。

---

## Type Validation

Section validates the types of passed sub-components at runtime:

- `contentHeader` only accepts `<ContentHeader />` component
- `filterArea` only accepts `<FilterArea />` component
- `tab` only accepts `<Tab />` component

Passing non-matching components will output a console warning, e.g.:

```
[Section] Invalid contentHeader type: <MyCustomHeader>. Only <ContentHeader /> component from @mezzanine-ui/react is allowed.
```

> **Live Examples**: [View in Storybook](https://storybook.mezzanine-ui.org/react/?path=/docs/data-display-section--docs) — 當行為不確定時，Storybook 的互動範例為權威參考。

---

## Scenario-Oriented Best Practices

### 場景推薦

| 使用場景 | 建議做法 | 原因 |
| -------- | -------- | ---- |
| 內容區配備標題和操作 | 使用 `contentHeader` 搭配 `children` | ContentHeader 提供標題、搜尋、操作按鈕等，Section 自動調整尺寸 |
| 多條件篩選 | 使用 `filterArea` 放置過濾控制項 | FilterArea 佔據專用區域，隔離篩選邏輯，內容獨立更新 |
| 分頁籤式檢視 | 使用 `tab` 切換不同資料集合 | Tab 改變時 children 內容更新，Section 保持結構穩定 |
| 完整的列表頁面 | 組合 contentHeader、filterArea、tab、children | 按順序組合可建立標準的資料管理頁面 |
| 需要最小高度保持版面穩定 | 內容區 `.mzn-section__content` 已內建 `min-height`（`size-container-small` token）；需更高時對 children 包一層設定 `minHeight` | 避免內容少時頁面塌陷（原始碼沒有 `--section-content-min-height` 這個 custom property） |
| 垂直排列多個 Section | 使用 `SectionGroup` 搭配 `direction="vertical"` | 統一管理多個 Section 的間距和佈局 |
| 水平排列多個統計卡 | 使用 `SectionGroup` 搭配 `direction="horizontal"` | 並排顯示 KPI 或統計數據，充分利用寬度 |

### 常見錯誤

- **傳入非指定元件到 contentHeader/filterArea/tab**：Section 會在控制台警告，且該 slot **不會被渲染**（內容直接消失）。應傳入正確的 Mezzanine 元件
- **嘗試在 contentHeader 中手動設置 `size="main"`**：Section 會自動覆寫為 `size="sub"`，手動設置無效
- **在 filterArea 內放置非篩選相關內容**：FilterArea 語義上應該只包含篩選條件，其他內容應放在 children
- **期望 tab 改變時 contentHeader 也更新**：ContentHeader 位置固定在頂部，改變 tab 不會影響它。若需聯動，應在 children 處理
- **嵌套多層 Section**：雖然技術上可行但會導致複雜的嵌套層級。應扁平化結構或改用其他容器
- **在 SectionGroup 中混合不同的 direction**：SectionGroup 只支援單一 direction。若需複雜佈局，應嵌套多個 SectionGroup

## Best Practices

> **版面 padding 契約**：`Section` 自帶 `padding: vertical-spacious horizontal-spacious`（預設 16px、compact 12/14px）、圓角與卡片底色，但**沒有 margin**。
>
> - **外側**：與 `PageHeader` 放在同一個 `.content` 內。頁面與 Section 同色（白底）時 `.content` 不加水平 padding；不同色（灰底，Section 是看得見的卡片）時 `.content` 加 `padding-inline: horizontal-spacious`，卡片不貼邊。只包住 Section 的 wrapper 不單獨加水平 padding，否則 Section 內容比標題多縮 16px。沒有自帶內距的內容（`Table`、表單）一律放進 `Section`。驗證時量「Section 內容左緣（外框 left + padding-left）」。
> - **內側**：卡片內距由元件自己提供，**不要**再對 `Section` 或它的直接子元素補 padding。
>
> 對齊結果：Section 內容左緣 = `PageHeader` 標題文字左緣（量測：白底 256 / 256，灰底 272 / 272）。詳見 [PATTERNS.md → Page Body Alignment with PageHeader](../PATTERNS.md#page-body-alignment-with-pageheader-重要--容易忽略)。

1. **Use designated components**: `contentHeader`, `filterArea`, `tab` only accept their corresponding Mezzanine components; do not pass custom components.
2. **Automatic size adjustment**: Section automatically sets `contentHeader` and `filterArea` to `size="sub"`; no manual specification needed.
3. **Structural consistency**: Use the Section composition pattern consistently across pages to ensure uniform layout and spacing.
4. **Body content in children**: Place tables, lists, and other main data content in `children`; let Section manage the block layout.
5. **Consistent height**: Use `minHeight` on the content area when you need consistent section heights across a page.
6. **SectionGroup for multiple sections**: Use `SectionGroup` to manage layout of multiple `Section` components; set `direction="vertical"` for stacked layouts or `direction="horizontal"` for side-by-side layouts.
7. **Responsive layouts**: Consider using CSS media queries with `SectionGroup direction` for responsive behavior (e.g., horizontal on desktop, vertical on mobile).
