# Mezzanine-UI Common Usage Patterns

Common UI pattern implementation examples.

> Baseline: `@mezzanine-ui/react` `1.11.0` · `@mezzanine-ui/core` ≥ `1.4.0` · `@mezzanine-ui/system` / `@mezzanine-ui/icons` ≥ `1.0.2`. Last verified: 2026-12-02.

## Table of Contents

- [Layout Patterns](#layout-patterns)
- [Form Patterns](#form-patterns)
- [Table Patterns](#table-patterns)
- [Dialog Patterns](#dialog-patterns)
- [Navigation Patterns](#navigation-patterns)
- [Positioning Patterns](#positioning-patterns)
- [Loading States](#loading-states)
- [Error Handling](#error-handling)
- [Notifications](#notifications)

---

## Layout Patterns

### Page Body Alignment with PageHeader (重要 — 容易忽略)

`PageHeader` 內建水平/垂直 padding（CSS 為 `padding: spacious spacious 0`，對應 `--mzn-spacing-padding-horizontal-spacious`，預設 16px / compact 14px），`Section` 同樣自帶 `horizontal-spacious`。頁面骨架遵循以下規則，否則會出現標題與 Section 內容左緣錯開或貼死邊緣：

1. **不變條件**：`PageHeader` 標題左緣 = `Section` 內容左緣（外框 left + padding-left）。兩者放在同一個水平基準（同一個容器）下就會對齊。
2. **只包住 `Section` 的 wrapper 永遠不單獨加水平 padding** — 會讓 Section 內容比標題多縮一次（量測：標題 256px、內容 272px）。這類 wrapper 只負責垂直排列（`row-gap`、`padding-block-end`），不需要就省略。
3. **外側留白看頁面底色，由 `.content` 統一處理**，`.content` 同時包住 `PageHeader`、`Tab` / `FilterArea`（main）與 `Section`：
   - 頁面與 `Section` 同色（白底，看不出卡片邊界）：`.content` 不加水平 padding。
   - 頁面與 `Section` 不同色（灰底，Section 是看得見的卡片）：`.content` 加 `padding-inline: horizontal-spacious`，卡片不貼側欄與右緣，內容仍對齊標題。Mezzanine Storybook `SectionVerticalLayout` 即此做法。
4. 沒有自帶內距的內容（`Table`、表單）一律放進 `Section`。
5. **`PageFooter` 放在 `.content` 之外**（`.page` 的直接子代）— 它帶滿版 `border-top` 與底色，放進有水平 padding 的容器，線會縮進（量測：外層 240–1280px，內層 256–1264px）。
6. **垂直間距靠 `row-gap`** — `PageHeader` 的 `padding-bottom` 刻意為 `0`，區塊分隔由容器分配（建議 `var(--mzn-spacing-gap-calm)`）；不要對 `PageHeader` 補 `margin-bottom`。
7. 專案已有明確的頁面間距規則時以專案為準，同一專案只用一種。

> 量測（React 1.13.2，側欄 240px）：
>
> | 頁面底色  | `.content` 水平 padding | 標題左緣 | Section 外框左緣 | Section 內容左緣 | 外框與內容區左右距離 |
> | --------- | ----------------------- | -------- | ---------------- | ---------------- | -------------------- |
> | 白（同色） | 無                      | 256      | 240              | 256              | 0 / 0                |
> | 灰（異色） | `horizontal-spacious`   | 272      | 256              | 272              | 16 / 16              |
>
> 驗證要量「Section 內容左緣」，只量外框會漏掉雙層縮排。含 `Tab`、`FilterArea`（main）時，其文字與輸入框左緣同為標題左緣（白 256 / 灰 272）。`Tab` 底線白底滿版（240–1280），灰底與卡片外框同寬（256–1264）。

| 元件                     | 生效條件                                     | host padding                                                             | default       | compact       |
| ------------------------ | -------------------------------------------- | ------------------------------------------------------------------------ | ------------- | ------------- |
| `PageHeader`             | 無條件                                       | `vertical-spacious horizontal-spacious 0`                                | `16 / 16 / 0` | `12 / 14 / 0` |
| `PageFooter`             | 無條件                                       | `vertical-base horizontal-spacious`                                      | `8 / 16`      | `4 / 14`      |
| `FilterArea`             | `size="main"`（預設）                        | `padding-inline: horizontal-spacious` + `padding-top: vertical-spacious` | `16 / top 16` | `14 / top 12` |
| `Tab`                    | `size="main"`（預設）+ horizontal            | `vertical-spacious horizontal-spacious 0`                                | `16 / 16 / 0` | `12 / 14 / 0` |
| `Tab`                    | `size="main"` + vertical                     | `0 0 0 horizontal-spacious`                                              | `left 16`     | `left 14`     |
| `Section`                | 無條件（**卡片**，自帶內距） | `vertical-spacious horizontal-spacious`                                  | `16 / 16`     | `12 / 14`     |
| `Layout` / `Layout.Main` | —                                            | 無                                                                       | —             | —             |

> **`size="main"` = 頁面級、自帶 gutter；`size="sub"` = 放在 `Section` 內、無外距。** `FilterArea` 與 `Tab` 的預設值都是 `main`，放進 `Section` 內而沒改成 `sub`，就是 16 + 16 的雙層內縮；放在 `.content` 層則用 `main`。`Section` 會自動把 `contentHeader` / `filterArea` 改寫成 `sub`，並把 main size 的 `Tab` padding 歸零。

```tsx
// ContentHeader 從未在主入口匯出（一直是 sub-path only），但 PageHeader / Section 仍要求其作為必要子元件，
// 需改由 sub-path 匯入（詳見 references/components/ContentHeader.md 的說明）
import ContentHeader from '@mezzanine-ui/react/ContentHeader';

// ✅ 正確：.content 同時包住 PageHeader 與 Section；PageFooter 在 .content 之外
function ProductListPage() {
  return (
    <div className={styles.page}>
      <div className={styles.content}>
        <PageHeader>
          <Breadcrumb items={[{ name: 'Home', href: '/' }, { name: 'Products' }]} />
          <ContentHeader title="Product Management" description="管理所有商品">
            <Button>Add Product</Button>
          </ContentHeader>
        </PageHeader>

        <Section>
          {/* Table 與 Pagination 之間用 wrapper 的 row-gap 隔開 */}
          <div className={styles.sectionBody}>
            <Table columns={columns} dataSource={data} />
            <Pagination {...pagination} />
          </div>
        </Section>
      </div>

      <PageFooter actions={{ primaryButton: { children: 'Save' } }} />
    </div>
  );
}
```

```scss
// page.module.scss
.page {
  display: flex;
  flex-direction: column;
  // 標準外殼（Navigation 與 Layout.Main 並列於 Layout）：短頁頁尾貼視窗底部。
  // 頁面上方另有固定列（Layout 上方或 Layout.Main 內的頁首、橫幅）：改 calc(100dvh - 該列高度)。
  // 只有 .page 的「直接父層」有固定高度時，才改 height: 100%，並在 .content 加 overflow-y: auto；
  // 只把 Layout 或 body 鎖在視窗高度、由主區內捲時，維持 100dvh。
  // 不用 min-height: 100%：Layout.Main 沒有固定高度，百分比不生效，短頁頁尾會停在中段。
  min-height: 100dvh;
}

.content {
  display: flex;
  flex: 1;
  flex-direction: column;
  padding-block-end: var(--mzn-spacing-padding-vertical-spacious);
  // PageHeader 的 padding-bottom 為 0，區塊分隔由這裡的 row-gap 負責
  row-gap: var(--mzn-spacing-gap-calm);

  // 同色頁面（白底）不加水平 padding。灰底頁面在這裡加：
  // padding-inline: var(--mzn-spacing-padding-horizontal-spacious);
}

// Section 內 Table 與 Pagination 的間距
.sectionBody {
  display: flex;
  flex-direction: column;
  row-gap: var(--mzn-spacing-gap-calm);
}
```

```tsx
// ❌ 反例 1：灰底頁面的 padding 只包住 PageHeader，Section 在容器之外
<div className={styles.page}>
  <div className={styles.padded}>      {/* padding-inline 16 */}
    <PageHeader>...</PageHeader>       {/* 標題 272px */}
  </div>
  <Section>...</Section>               {/* 卡片貼邊，內容 256px，與標題錯開 */}
</div>

// ❌ 反例 2：表格直接放在 .content 下、沒有放進 Section
<div className={styles.content}>
  <PageHeader>...</PageHeader>
  <Table ... />                        {/* 表格沒有自帶內距，比標題左緣少 16px；應放進 Section */}
</div>

// ❌ 反例 3：PageFooter 被塞進有 padding 的容器（如 Section）
<div className={styles.content}>
  <PageHeader>...</PageHeader>
  <Section>
    <Table ... />
    <PageFooter ... />                 {/* border-top 沒有滿版，兩側各縮 16px */}
  </Section>
</div>

// ❌ 反例 3b：只包住 Section 的 wrapper 單獨加了 padding-inline
<div className={styles.content}>
  <PageHeader>...</PageHeader>
  <main style={{ paddingInline: 16 }}>   {/* 標題 256px、Section 內容 272px */}
    <Section>...</Section>
  </main>
</div>

// ❌ 反例 4：用 margin 補間距
<PageHeader style={{ marginBottom: 24 }}>...</PageHeader>  {/* 應改用 container row-gap */}
```

> **為什麼這個 pattern 容易被忽略**：`PageHeader` 的 padding 由元件內部 CSS 注入，從 React props / TypeScript 型別上看不出來。代理或開發者不檢查 SCSS 原始碼時，自然會在各層各自補 padding，反而造成視覺錯位。**規則的心智模型**：元件各自帶內距，外側留白只在 `.content` 決定一次（同色 0、異色 `horizontal-spacious`），且要同時包住 `PageHeader` 與 `Section`；沒有自帶內距的內容放進 `Section`。

### Full Page Layout + Right Panel

> `Layout` 只接受 `Navigation` / `Layout.LeftPanel` / `Layout.Main` / `Layout.RightPanel` 作為**直接子代**（多包一層 `<div>` 會被靜默丟棄）。`Layout.Main` **不提供任何 padding**，頁面骨架的 padding 契約完全由上一節的規則負責。

```tsx
import {
  Layout,
  Navigation,
  NavigationHeader,
  NavigationOption,
  NavigationOptionCategory,
  PageHeader,
  Breadcrumb,
  Button,
  Section,
  Table,
} from '@mezzanine-ui/react';
import ContentHeader from '@mezzanine-ui/react/ContentHeader';
import { HomeIcon, SettingIcon } from '@mezzanine-ui/icons';
import { useState } from 'react';
import styles from './page.module.scss';

function AppWithRightPanel(): JSX.Element {
  const [rightPanelOpen, setRightPanelOpen] = useState(false);
  const [selectedItem, setSelectedItem] = useState<DataItem | null>(null);

  const handleItemClick = (item: DataItem): void => {
    setSelectedItem(item);
    setRightPanelOpen(true);
  };

  return (
    <Layout>
      <Navigation>
        <NavigationHeader title="Mezzanine" />
        <NavigationOptionCategory title="Main Menu">
          <NavigationOption icon={HomeIcon} title="Home" />
          <NavigationOption icon={SettingIcon} title="Settings" />
        </NavigationOptionCategory>
      </Navigation>

      <Layout.Main>
        <div className={styles.page}>
          {/* .content：PageHeader 與 Section 同層，水平 padding 只在這裡決定（同色 0、異色 horizontal-spacious） */}
          <div className={styles.content}>
            <PageHeader>
              <Breadcrumb items={[{ name: 'Home', href: '/' }, { name: 'Items' }]} />
              <ContentHeader title="Item List">
                <Button>Add Item</Button>
              </ContentHeader>
            </PageHeader>

            <Section>
              <Table
                columns={columns}
                dataSource={data}
              />
            </Section>
          </div>
        </div>
      </Layout.Main>

      <Layout.RightPanel open={rightPanelOpen} defaultWidth={400}>
        {selectedItem && (
          <div className={styles.panel}>
            <h2>{selectedItem.name}</h2>
            <p>{selectedItem.description}</p>
            <Button onClick={() => setRightPanelOpen(false)}>Close</Button>
          </div>
        )}
      </Layout.RightPanel>
    </Layout>
  );
}
```

---

## Form Patterns

### Basic Form

```tsx
import {
  FormField,
  Input,
  Select,
  Button,
} from '@mezzanine-ui/react';

const typeOptions = [
  { id: 'personal', name: 'Personal' },
  { id: 'business', name: 'Business' },
];

function BasicForm() {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [type, setType] = useState<{ id: string; name: string } | null>(null);

  const handleSubmit = () => {
    // Handle submission
  };

  return (
    <form onSubmit={handleSubmit}>
      <FormField name="name" label="Name" required>
        <Input
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Enter name"
        />
      </FormField>

      <FormField name="email" label="Email" required hintText="We will not disclose your Email">
        <Input
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="Enter Email"
        />
      </FormField>

      <FormField name="type" label="Type">
        <Select
          value={type}
          onChange={(value) => setType(value)}
          placeholder="Select type"
          options={typeOptions}
        />
      </FormField>

      <div style={{ display: 'flex', gap: 8, justifyContent: 'flex-end' }}>
        <Button variant="base-secondary" onClick={() => {}}>
          Cancel
        </Button>
        <Button variant="base-primary" onClick={handleSubmit}>
          Submit
        </Button>
      </div>
    </form>
  );
}
```

### Form Validation

```tsx
import {
  FormField,
  Input,
} from '@mezzanine-ui/react';
import type { SeverityWithInfo } from '@mezzanine-ui/system/severity';

function FormWithValidation() {
  const [email, setEmail] = useState('');
  const [error, setError] = useState('');

  const validateEmail = (value: string) => {
    if (!value) {
      setError('Email is required');
      return false;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) {
      setError('Invalid Email format');
      return false;
    }
    setError('');
    return true;
  };

  const severity: SeverityWithInfo = error ? 'error' : 'info';

  return (
    <FormField name="email" label="Email" required severity={severity} hintText={error || undefined}>
      <Input
        value={email}
        onChange={(e) => {
          setEmail(e.target.value);
          validateEmail(e.target.value);
        }}
        placeholder="Enter Email"
      />
    </FormField>
  );
}
```

### Search Form

```tsx
import { Input, Button } from '@mezzanine-ui/react';

function SearchForm() {
  const [keyword, setKeyword] = useState('');

  const handleSearch = () => {
    // Execute search
  };

  return (
    <div style={{ display: 'flex', gap: 8 }}>
      <Input
        variant="search"
        value={keyword}
        onChange={(e) => setKeyword(e.target.value)}
        placeholder="Search..."
        clearable
      />
      <Button variant="base-primary" onClick={handleSearch}>
        Search
      </Button>
    </div>
  );
}
```

---

## Table Patterns

### Basic Data Table

```tsx
import { Table, Badge, Button, Modal } from '@mezzanine-ui/react';
import type { TableColumn } from '@mezzanine-ui/react';
import { useState } from 'react';

function DataTable() {
  const [deleteTarget, setDeleteTarget] = useState<DataItem | null>(null);

  const handleDeleteConfirm = () => {
    if (deleteTarget) {
      handleDelete(deleteTarget.id);
      setDeleteTarget(null);
    }
  };

  const columns: TableColumn<DataItem>[] = [
    {
      key: 'name',
      title: 'Name',
      dataIndex: 'name',
    },
    {
      key: 'status',
      title: 'Status',
      // 狀態欄用 Badge 的 dot-* + text，不是 Tag —— Tag 沒有語意色，
      // 且表格狀態欄用圓點才不會與同列的 text-link 操作按鈕混淆。
      // 見 references/components/Badge.md → 表格狀態欄用 dot-*
      render: (record: DataItem) => (
        <Badge
          variant={record.status === 'active' ? 'dot-success' : 'dot-inactive'}
          text={record.status === 'active' ? 'Active' : 'Inactive'}
        />
      ),
    },
    {
      key: 'createdAt',
      title: 'Created At',
      render: (record: DataItem) => new Date(record.createdAt).toLocaleDateString(),
    },
    {
      key: 'actions',
      title: 'Actions',
      render: (record: DataItem) => (
        <div style={{ display: 'flex', gap: 8 }}>
          <Button
            variant="base-text-link"
            size="minor"
            onClick={() => handleEdit(record)}
          >
            Edit
          </Button>
          <Button
            variant="destructive-text-link"
            size="minor"
            onClick={() => setDeleteTarget(record)}
          >
            Delete
          </Button>
        </div>
      ),
    },
  ];

  const data = [
    { id: '1', name: 'Item 1', status: 'active', createdAt: '2024-01-01' },
    { id: '2', name: 'Item 2', status: 'inactive', createdAt: '2024-01-02' },
  ];

  return (
    <>
      <Table columns={columns} dataSource={data} />
      <Modal
        open={!!deleteTarget}
        onClose={() => setDeleteTarget(null)}
        size="narrow"
        modalType="standard"
        showModalHeader
        title="Confirm Deletion"
        showModalFooter
        confirmText="Delete"
        onConfirm={handleDeleteConfirm}
        cancelText="Cancel"
        onCancel={() => setDeleteTarget(null)}
      >
        Are you sure you want to delete "{deleteTarget?.name}"?
      </Modal>
    </>
  );
}
```

### Selectable Table

```tsx
import { Table, Button } from '@mezzanine-ui/react';
import type { TableRowSelection } from '@mezzanine-ui/react';

function SelectableTable() {
  const [selectedKeys, setSelectedKeys] = useState<string[]>([]);

  const rowSelection: TableRowSelection = {
    mode: 'checkbox',
    selectedRowKeys: selectedKeys,
    onChange: (keys) => setSelectedKeys(keys as string[]),
  };

  const handleBatchDelete = () => {
    // Batch delete selected items
  };

  return (
    <div>
      {selectedKeys.length > 0 && (
        <div style={{ marginBottom: 16 }}>
          <span>{selectedKeys.length} items selected</span>
          <Button
            variant="destructive-secondary"
            size="sub"
            onClick={handleBatchDelete}
          >
            Batch Delete
          </Button>
        </div>
      )}
      <Table
        columns={columns}
        dataSource={data}
        rowSelection={rowSelection}
      />
    </div>
  );
}
```

### Table with Pagination

```tsx
import { Table, Pagination } from '@mezzanine-ui/react';

function PaginatedTable() {
  const [data, setData] = useState([]);
  const [total, setTotal] = useState(0);
  const [currentPage, setCurrentPage] = useState(1);

  useEffect(() => {
    fetchData(1, 10);
  }, []);

  return (
    <div>
      <Table columns={columns} dataSource={data} />
      <div style={{ marginTop: 16, display: 'flex', justifyContent: 'flex-end' }}>
        <Pagination
          total={total}
          pageSize={10}
          current={currentPage}
          onChange={(page) => {
            setCurrentPage(page);
            fetchData(page, 10);
          }}
        />
      </div>
    </div>
  );
}
```

---

## Dialog Patterns

### Confirmation Dialog

```tsx
import { Modal } from '@mezzanine-ui/react';

function ConfirmModal({ open, onClose, onConfirm }) {
  return (
    <Modal
      open={open}
      onClose={onClose}
      size="narrow"
      modalType="standard"
      showModalHeader
      title="Confirm Deletion"
      showModalFooter
      confirmText="Delete"
      onConfirm={onConfirm}
      cancelText="Cancel"
      onCancel={onClose}
    >
      Are you sure you want to delete this item? This action cannot be undone.
    </Modal>
  );
}
```

### Form Dialog

```tsx
import {
  Modal,
  FormField,
  Input,
} from '@mezzanine-ui/react';

function FormModal({ open, onClose, onSubmit }) {
  const [name, setName] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async () => {
    setLoading(true);
    try {
      await onSubmit({ name });
      onClose();
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      modalType="standard"
      showModalHeader
      title="Add Item"
      showModalFooter
      confirmText="Confirm"
      onConfirm={handleSubmit}
      cancelText="Cancel"
      onCancel={onClose}
      loading={loading}
    >
      <FormField name="name" label="Name" required>
        <Input
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Enter name"
        />
      </FormField>
    </Modal>
  );
}
```

### Drawer Detail

```tsx
import {
  Drawer,
  Description,
  DescriptionGroup,
  DescriptionContent,
} from '@mezzanine-ui/react';

function DetailDrawer({ open, onClose, data }) {
  return (
    <Drawer
      open={open}
      onClose={onClose}
      isHeaderDisplay
      headerTitle="Item Details"
      isBottomDisplay
      bottomSecondaryActionText="Cancel"
      bottomOnSecondaryActionClick={onClose}
      bottomPrimaryActionText="Edit"
      bottomOnPrimaryActionClick={() => handleEdit(data)}
    >
      <DescriptionGroup>
        <Description title="Name">
          <DescriptionContent>{data?.name}</DescriptionContent>
        </Description>
        <Description title="Status">
          <DescriptionContent>{data?.status}</DescriptionContent>
        </Description>
        <Description title="Created At">
          <DescriptionContent>{data?.createdAt}</DescriptionContent>
        </Description>
      </DescriptionGroup>
    </Drawer>
  );
}
```

---

## Navigation Patterns

### Side Navigation

```tsx
import {
  Navigation,
  NavigationHeader,
  NavigationOption,
  NavigationOptionCategory,
  NavigationFooter,
  NavigationUserMenu,
} from '@mezzanine-ui/react';
import { HomeIcon, SettingIcon, FileIcon } from '@mezzanine-ui/icons';

function SideNavigation() {
  const [activeKey, setActiveKey] = useState('home');

  return (
    <Navigation>
      <NavigationHeader title="Acme">
        <img src="/logo.svg" alt="Logo" />
      </NavigationHeader>

      <NavigationOptionCategory title="Main Menu">
        <NavigationOption
          icon={HomeIcon}
          title="Home"
          active={activeKey === 'home'}
          onTriggerClick={() => setActiveKey('home')}
        />
        <NavigationOption
          icon={FileIcon}
          title="Documents"
          active={activeKey === 'documents'}
          onTriggerClick={() => setActiveKey('documents')}
        />
      </NavigationOptionCategory>

      <NavigationOptionCategory title="Settings">
        <NavigationOption
          icon={SettingIcon}
          title="System Settings"
          active={activeKey === 'settings'}
          onTriggerClick={() => setActiveKey('settings')}
        />
      </NavigationOptionCategory>

      <NavigationFooter>
        <NavigationUserMenu
          imgSrc="/avatar.png"
          options={[{ id: 'logout', name: 'Log out' }]}
        />
      </NavigationFooter>
    </Navigation>
  );
}
```

### Tab Navigation

```tsx
import { Tab, TabItem } from '@mezzanine-ui/react';
import { Key } from 'react';

function TabNavigation() {
  const [activeKey, setActiveKey] = useState<Key>('overview');

  return (
    <div>
      <Tab activeKey={activeKey} onChange={(key) => setActiveKey(key)}>
        <TabItem key="overview">Overview</TabItem>
        <TabItem key="details">Details</TabItem>
        <TabItem key="history">History</TabItem>
      </Tab>

      {activeKey === 'overview' && <OverviewContent />}
      {activeKey === 'details' && <DetailsContent />}
      {activeKey === 'history' && <HistoryContent />}
    </div>
  );
}
```

---

## Positioning Patterns

### Viewport-aware Flip + Placement Tracking (Dropdown / Select / Popper, v1.2.0 – v1.5.0)

`Dropdown` 與 `Select`（內部轉發至 `Dropdown`）都提供 opt-in `flip?: boolean` prop（預設 `false`）。啟用後選單在視窗邊緣空間不足時會沿主軸自動翻轉方向，且進場動畫會跟隨翻轉後的實際方向播放。`Popper` 則新增 `onPlacementChange` callback，可用來讀取 floating-ui 解析後的最終 placement（含 middleware 翻轉結果）。

> **v1.5.0 新增 `shift?: boolean`**（預設 `false`，與 `flip` 同為 opt-in）— 處理的是跟 `flip` 不同的軸向問題：`flip` 解決「主軸空間不夠、整個選單要翻到另一側」，`shift` 解決「選單貼近視窗**橫向**邊界時被裁切」（例如表格最後一欄的 row-action 選單）。兩者可同時開啟、互不衝突，`Dropdown` 內部會依 floating-ui 建議自動排序（`flip` 再 `shift`）。`Table` 的 dropdown 型 row action 已內部預設開啟 `shift`；一般呼叫端仍要自行傳入 `shift` 才會生效。

```tsx
import { Button, Select, Dropdown, Popper } from '@mezzanine-ui/react';
import { useState } from 'react';
import type { PopperPlacement } from '@mezzanine-ui/react';

// Select 靠近視窗底部時自動往上翻轉
function BottomAwareSelect() {
  return (
    <Select
      flip
      placeholder="Select type"
      options={typeOptions}
      value={value}
      onChange={setValue}
    />
  );
}

// Dropdown 直接使用 flip，維持 sameWidth 對齊
function FlippableDropdown() {
  return (
    <Dropdown flip sameWidth open={open} options={options}>
      <Button>Open menu</Button>
    </Dropdown>
  );
}

// Popper 監聽翻轉後的實際 placement，動態調整進場動畫方向
function PlacementAwarePopper() {
  const [placement, setPlacement] = useState<PopperPlacement>('bottom-start');

  return (
    <Popper
      open={open}
      anchor={anchorRef}
      options={{ placement: 'bottom-start' }}
      onPlacementChange={setPlacement}
    >
      <div data-enter-from={placement.startsWith('top') ? 'bottom' : 'top'}>
        Floating content
      </div>
    </Popper>
  );
}
```

> `flip` 預設關閉以維持既有版位行為，僅在會出現在視窗邊緣（如表格分頁大小選單、底部工具列的 Select）的呼叫端才建議開啟。

---

## Loading States

### Page Loading

```tsx
import { Spin, Skeleton } from '@mezzanine-ui/react';

function PageLoading() {
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState(null);

  if (loading) {
    return (
      <div style={{ padding: 24, textAlign: 'center' }}>
        <Spin loading description="Loading..." />
      </div>
    );
  }

  return <PageContent data={data} />;
}

// Or use Skeleton
function PageWithSkeleton() {
  const [loading, setLoading] = useState(true);

  if (loading) {
    return (
      <div style={{ padding: 24 }}>
        <Skeleton width={200} height={24} />
        <Skeleton width="100%" height={16} style={{ marginTop: 16 }} />
        <Skeleton width="100%" height={16} style={{ marginTop: 8 }} />
        <Skeleton width="80%" height={16} style={{ marginTop: 8 }} />
      </div>
    );
  }

  return <PageContent />;
}
```

### Button Loading

```tsx
import { Button } from '@mezzanine-ui/react';

function SubmitButton() {
  const [loading, setLoading] = useState(false);

  const handleClick = async () => {
    setLoading(true);
    try {
      await submitData();
    } finally {
      setLoading(false);
    }
  };

  return (
    <Button variant="base-primary" loading={loading} onClick={handleClick}>
      Submit
    </Button>
  );
}
```

---

## Error Handling

### Form Errors

```tsx
import { FormField, Input, InlineMessageGroup } from '@mezzanine-ui/react';

function FormWithErrors({ errors }) {
  const nameError = errors.find(e => e.field === 'name');

  return (
    <div>
      {errors.length > 0 && (
        <InlineMessageGroup
          items={errors.map(err => ({
            key: err.field,
            severity: 'error' as const,
            content: err.message,
          }))}
        />
      )}

      <FormField
        name="name"
        label="Name"
        required
        severity={nameError ? 'error' : 'info'}
        hintText={nameError?.message}
      >
        <Input placeholder="Enter name" />
      </FormField>
    </div>
  );
}
```

### Empty State

```tsx
import { Empty, Button } from '@mezzanine-ui/react';

function EmptyState() {
  return (
    <Empty
      title="No data available"
      type="initial-data"
    >
      <Button onClick={() => handleCreate()}>
        Create first entry
      </Button>
    </Empty>
  );
}
```

### Result State

```tsx
import { ResultState, Button } from '@mezzanine-ui/react';

function SuccessResult() {
  return (
    <ResultState
      type="success"
      title="Operation Successful"
      description="Your changes have been saved"
      actions={{
        secondaryButton: { children: 'Back to list', onClick: () => navigate('/list') },
        primaryButton: { children: 'Continue adding', onClick: () => reset() },
      }}
    />
  );
}

function ErrorResult() {
  return (
    <ResultState
      type="error"
      title="Operation Failed"
      description="An error occurred, please try again later"
      actions={{
        secondaryButton: { children: 'Retry', onClick: () => retry() },
      }}
    />
  );
}
```

---

## Notifications

### Message Alerts

```tsx
import { Message, Button } from '@mezzanine-ui/react';

function NotificationExample() {
  const handleSave = async () => {
    try {
      await saveData();
      Message.success('Saved successfully');
    } catch (error) {
      Message.error('Save failed, please try again later');
    }
  };

  return (
    <Button variant="base-primary" onClick={handleSave}>
      Save
    </Button>
  );
}
```

### Notification Center

```tsx
import { NotificationCenter, Button } from '@mezzanine-ui/react';

function NotificationExample() {
  const showNotification = () => {
    NotificationCenter.success({
      title: 'Operation Successful',
      description: 'Your changes have been saved',
      duration: 5000,
    });
  };

  const showError = () => {
    NotificationCenter.error({
      title: 'Operation Failed',
      description: 'An error occurred, please contact the administrator',
      duration: 0, // Does not auto-close
    });
  };

  return (
    <div>
      <Button onClick={showNotification}>Show success notification</Button>
      <Button onClick={showError}>Show error notification</Button>
    </div>
  );
}
```

### Alert Banner

```tsx
import { AlertBanner } from '@mezzanine-ui/react';

function PageWithBanner() {
  const [showBanner, setShowBanner] = useState(true);

  return (
    <div>
      {showBanner && (
        <AlertBanner
          severity="warning"
          message="System maintenance tonight at 22:00, estimated downtime: 2 hours."
          onClose={() => setShowBanner(false)}
        />
      )}
      <PageContent />
    </div>
  );
}
```
