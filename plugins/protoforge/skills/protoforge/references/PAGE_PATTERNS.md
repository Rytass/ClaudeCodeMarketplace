# Page Patterns

Four page types are supported. Each pattern defines the complete file structure and component composition built from `@mezzanine-ui/react` primitives.

> For any component's props / behaviour, consult `plugin:mezzanine-ui:using-mezzanine-ui-react` → `components/*.md`. The form modal binding convention is defined in `plugin:project-rule:scaffolding-nextjs-page` → `FORM_MODAL_TEMPLATE.md`.

---

## Page Skeleton (all page types)

Every page uses the same skeleton. Mezzanine page-level components carry their own horizontal padding (`PageHeader`, `Tab` / `FilterArea` with `size="main"`, `Section`), so the page must not add another layer. Follow the canonical skeleton in `plugin:mezzanine-ui:using-mezzanine-ui-react` → `SKILL.md` (page layout padding contract) and `references/PATTERNS.md`; if the project already has its own page-spacing rules, the project wins.

Generate `src/utils/pageLayout.ts` once per project; pages import the style objects and write the JSX structure explicitly:

```ts
import type { CSSProperties } from 'react';

/**
 * `.page`: stacks `.content` and `PageFooter`; no horizontal padding.
 * `100dvh`, not `100%`: `Layout.Main` has no definite height, so a percentage would leave PageFooter mid-page.
 * For a grey page add: backgroundColor: 'var(--mzn-color-layer-1)'
 */
export const pageStyle: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  minHeight: '100dvh',
  width: '100%',
};

/**
 * `.content`: the single owner of horizontal padding. It wraps PageHeader, Tab / FilterArea (main) and Section.
 * Prototype pages are white (same colour as Section), so no horizontal padding here.
 * For a grey page (Section is a visible card) add:
 *   paddingInline: 'var(--mzn-spacing-padding-horizontal-spacious)'
 */
export const contentStyle: CSSProperties = {
  display: 'flex',
  flex: 1,
  flexDirection: 'column',
  paddingBlockEnd: 'var(--mzn-spacing-padding-vertical-spacious)',
  // PageHeader has padding-bottom 0; block spacing comes from row-gap, never margin
  rowGap: 'var(--mzn-spacing-gap-calm)',
};

/** Inside `Section`: gap between content blocks such as Table and Pagination. */
export const sectionBodyStyle: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  rowGap: 'var(--mzn-spacing-gap-calm)',
};
```

```tsx
<div style={pageStyle}>
  <div style={contentStyle}>
    <PageHeader>…</PageHeader>
    {/* Tab / FilterArea (main) stay here, as direct children */}
    <Section>{/* Table, forms, detail fields: content without its own padding goes inside Section */}</Section>
  </div>
  {/* PageFooter, when used, is a direct child of the page div — outside `.content` */}
</div>
```

Rules:

1. `PageHeader` title left edge equals `Section` content left edge: both live in the same `.content`.
2. Never wrap only the `Section` in a div with horizontal padding.
3. Horizontal padding is decided only by `.content` (white page: none; grey page: `padding-horizontal-spacious`).
4. `Table`, forms and detail fields go inside `Section`; keep a gap between `Table` and `Pagination` (`sectionBodyStyle`).
5. `PageFooter` sits outside `.content` so its border-top spans the full width.
6. Do not add `var(--mzn-spacing-N)` numeric tokens — they are not defined. Use the semantic tokens listed under "Mezzanine Spacing" below.

---

## 1. List Page (most common)

**Use for**: Entity management with table, optional tabs / filters, pagination, and CRUD modal.

### File Structure

```
app/(admin)/{route}/
├── page.tsx                          # Main page component
└── _components/
    ├── {Entity}FormModal.tsx         # Create/Edit modal
    └── index.ts                      # Re-exports
```

### page.tsx Template

```tsx
'use client';

import { useCallback, useMemo, useState, type Key, type ReactNode } from 'react';
import { useRouter } from 'next/navigation';
import {
  Button,
  PageHeader,
  Pagination,
  Section,
  Table,
  Tab,
  TabItem,
  Tag,
  Typography,
} from '@mezzanine-ui/react';
import type { TableActionItem, TableColumn } from '@mezzanine-ui/react';
import ContentHeader from '@mezzanine-ui/react/ContentHeader';
import { useMock{Entity} } from '@/hooks/useMock{Entity}';
import { {Entity}FormModal } from './_components/{Entity}FormModal';
import { contentStyle, pageStyle, sectionBodyStyle } from '@/utils/pageLayout';
import type { Mock{Entity} } from '@/types';

export default function {Entity}ListPage(): ReactNode {
  const router = useRouter();
  const { items, create, update, remove } = useMock{Entity}();

  const [page, setPage] = useState<number>(1);
  const pageSize = 10;

  const [modalOpen, setModalOpen] = useState<boolean>(false);
  const [editingItem, setEditingItem] = useState<Mock{Entity} | null>(null);

  // Optional: tabs state when the entity has a status tab strip
  const [activeTab, setActiveTab] = useState<Key>('all');

  const handleCreate = useCallback((): void => {
    setEditingItem(null);
    setModalOpen(true);
  }, []);

  const handleEdit = useCallback((item: Mock{Entity}): void => {
    setEditingItem(item);
    setModalOpen(true);
  }, []);

  const handleDelete = useCallback((item: Mock{Entity}): void => {
    remove(item.id);
  }, [remove]);

  const handleSubmit = useCallback((values: Omit<Mock{Entity}, 'id'>): void => {
    if (editingItem) {
      update(editingItem.id, values);
    } else {
      create(values);
    }
    setModalOpen(false);
  }, [editingItem, create, update]);

  // Columns (see COMPONENT_MAPPING.md for render patterns)
  const columns = useMemo((): TableColumn<Mock{Entity}>[] => [
    // ... columns derived from EntitySpec.fields where isTableColumn === true
  ], []);

  const filteredItems = useMemo(
    () => items, // Apply tab / filter logic here when applicable
    [items],
  );

  const paginatedData = useMemo(
    () => filteredItems.slice((page - 1) * pageSize, page * pageSize),
    [filteredItems, page],
  );

  return (
    <div style={pageStyle}>
      <div style={contentStyle}>
        <PageHeader>
          <ContentHeader title="{pageTitle}">
            <Button onClick={handleCreate}>新增{entityLabel}</Button>
          </ContentHeader>
        </PageHeader>

        {/* Optional tabs (render only when the entity has a status strip); direct child of .content, default size="main" */}
        <Tab activeKey={activeTab} onChange={setActiveTab}>
          <TabItem key="all">全部</TabItem>
          <TabItem key="active">啟用中</TabItem>
        </Tab>

        {/* Filter row: FilterArea (size="main") sits here as a direct child of .content — see COMPONENT_MAPPING.md → Filter Row Pattern */}

        <Section>
          <div style={sectionBodyStyle}>
            <Table<Mock{Entity}>
              fullWidth
              dataSource={paginatedData}
              columns={columns}
              actions={{
                render: (): TableActionItem<Mock{Entity}>[] => [
                  // Only when the spec has a `view` action; the detail route takes the id as a query string
                  { name: '檢視', onClick: (row) => router.push(`/{route}/detail?id=${encodeURIComponent(row.id)}`) },
                  { name: '編輯', onClick: (row) => handleEdit(row) },
                  { name: '刪除', variant: 'destructive-text-link', onClick: (row) => handleDelete(row) },
                ],
              }}
            />
            <Pagination
              total={filteredItems.length}
              current={page}
              onChange={setPage}
              pageSize={pageSize}
            />
          </div>
        </Section>
      </div>

      <{Entity}FormModal
        open={modalOpen}
        loading={false}
        {entity}={editingItem}
        onClose={() => setModalOpen(false)}
        onSubmit={handleSubmit}
      />
    </div>
  );
}
```

### FormModal Template

Use the canonical manual-register pattern from `plugin:project-rule:scaffolding-nextjs-page/FORM_MODAL_TEMPLATE.md`. Skeleton:

```tsx
'use client';

import { useCallback, useEffect, type ReactNode } from 'react';
import { useForm, useController } from 'react-hook-form';
import { yupResolver } from '@hookform/resolvers/yup';
import * as yup from 'yup';
import { Input, Modal, ModalFooter, ModalHeader, Select } from '@mezzanine-ui/react';
import FormField from '@mezzanine-ui/react/Form/FormField';
import { FormFieldLayout } from '@mezzanine-ui/core/form';
import type { Mock{Entity} } from '@/types';

const categoryOptions = [
  { id: '原物料', name: '原物料' },
  { id: '半成品', name: '半成品' },
  { id: '成品', name: '成品' },
];
// Option `id` MUST equal the value the mock stores (see MOCK_DATA.md → Option ids = stored values).

const {entity}FormSchema = yup.object({
  name: yup.string().required('請輸入名稱').max(100),
  category: yup.string().required('請選擇分類'),
});

type {Entity}FormData = yup.InferType<typeof {entity}FormSchema>;

interface {Entity}FormModalProps {
  readonly open: boolean;
  readonly {entity}: Mock{Entity} | null;
  readonly loading: boolean;
  readonly onClose: () => void;
  readonly onSubmit: (data: {Entity}FormData) => void | Promise<void>;
}

export function {Entity}FormModal({
  open,
  {entity},
  loading,
  onClose,
  onSubmit,
}: {Entity}FormModalProps): ReactNode {
  const isEditMode = {entity} !== null;

  const {
    register,
    control,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<{Entity}FormData>({
    resolver: yupResolver({entity}FormSchema),
    defaultValues: { name: '', category: '' },
  });

  useEffect(() => {
    if (open && {entity}) {
      reset({ name: {entity}.name, category: {entity}.category });
    } else if (open) {
      reset({ name: '', category: '' });
    }
  }, [open, {entity}, reset]);

  const { field: categoryField } = useController({ name: 'category', control });

  const handleFormSubmit = useCallback(
    async (data: {Entity}FormData): Promise<void> => {
      await onSubmit(data);
    },
    [onSubmit],
  );

  return (
    <Modal modalType="standard" open={open} onClose={onClose}>
      <ModalHeader title={isEditMode ? '編輯{entityLabel}' : '新增{entityLabel}'} />
      <form onSubmit={(e) => { void handleSubmit(handleFormSubmit)(e); }}>
        <div style={{ minWidth: 400, padding: 'var(--mzn-spacing-padding-vertical-generous) var(--mzn-spacing-padding-horizontal-relaxed)', display: 'flex', flexDirection: 'column', gap: 'var(--mzn-spacing-gap-comfort)' }}>
          <FormField
            name="name"
            label="名稱"
            layout={FormFieldLayout.VERTICAL}
            required
            severity={errors.name ? 'error' : 'info'}
            hintText={errors.name?.message}
          >
            <Input
              fullWidth
              placeholder="請輸入名稱"
              error={!!errors.name}
              name={register('name').name}
              onChange={(e) => { void register('name').onChange(e); }}
              onBlur={(e) => { void register('name').onBlur(e); }}
              inputRef={register('name').ref}
            />
          </FormField>

          <FormField
            name="category"
            label="分類"
            layout={FormFieldLayout.VERTICAL}
            required
            severity={errors.category ? 'error' : 'info'}
            hintText={errors.category?.message}
          >
            <Select
              fullWidth
              placeholder="請選擇分類"
              value={categoryOptions.find((o) => o.id === categoryField.value) ?? null}
              onChange={(o) => categoryField.onChange(o?.id ?? '')}
              options={categoryOptions}
            />
          </FormField>

          {/* Additional fields — see COMPONENT_MAPPING.md for per-type recipes */}
        </div>
        <ModalFooter
          cancelText="取消"
          confirmText={isEditMode ? '儲存' : '新增'}
          onCancel={onClose}
          cancelButtonProps={{ disabled: loading }}
          confirmButtonProps={{ type: 'submit', loading }}
        />
      </form>
    </Modal>
  );
}
```

> Element props detail (`Input`, `Select`, `Modal`, `FormField`, `Textarea`, `DatePicker`, `Upload` …) — see `plugin:mezzanine-ui:using-mezzanine-ui-react` → `components/<Name>.md`.

### Orderable List Variant

When `PageSpec.orderable` is `true`, enable `<Table>`'s native `draggable` (the table stays inside `Section`, as in the list template). The order must live in the **store**, otherwise it is lost when the user leaves the page and comes back. For an orderable entity the hook gets one extra member, `reorder`, next to `create` / `update` / `remove`:

```tsx
// in useMock{Entity}, for orderable entities only
const reorder = useCallback((next: readonly Mock{Entity}[]): void => {
  setItems(() => next);
}, []);
// ...and add `reorder` to the returned object and its declared return type
```

```tsx
const { items, reorder } = useMock{Entity}();

// `paginatedData` is the current page slice of `items` (see list template).
const pageStart = (page - 1) * pageSize;

const handleDragEnd = useCallback(
  (next: readonly Mock{Entity}[]): void => {
    // `next` is the re-ordered current page only: splice it back into the full list.
    reorder([
      ...items.slice(0, pageStart),
      ...next,
      ...items.slice(pageStart + next.length),
    ]);
  },
  [items, pageStart, reorder],
);

<Table<Mock{Entity}>
  fullWidth
  dataSource={paginatedData}
  columns={columns}
  draggable={{ enabled: true, onDragEnd: handleDragEnd }}
/>
```

Do not keep a separate `orderedItems` `useState` copy; `items` from the store is the single source of truth. Orderable pages should not combine drag with a filter (the slice would no longer map onto `items`).

---

## 2. Detail Page

**Use for**: Single entity detail view with optional tabs.

### File Structure

```
app/(admin)/{route}/detail/
└── page.tsx        # opened as /{route}/detail?id=<id>
```

Why a query string and not `[id]`: prototypes use `output: 'export'`, and records created at runtime have ids that no build could pre-render (`generateStaticParams` only covers the seeded data, so a new record's detail page would 404). `/{route}/detail` is one static page; it reads `?id=` on the client and looks the record up in the shared store.

### Template

```tsx
'use client';

import { Suspense, useMemo, useState, type Key, type ReactNode } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import {
  Button,
  PageHeader,
  Section,
  Tab,
  TabItem,
  Table,
  Typography,
} from '@mezzanine-ui/react';
import ContentHeader from '@mezzanine-ui/react/ContentHeader';
import { useMock{Entity} } from '@/hooks/useMock{Entity}';
// Import related entity hooks only when a tab uses relatedEntity:
import { useMock{RelatedEntity} } from '@/hooks/useMock{RelatedEntity}';
import { contentStyle, pageStyle, sectionBodyStyle } from '@/utils/pageLayout';

function {Entity}DetailContent(): ReactNode {
  const searchParams = useSearchParams();
  const id = searchParams.get('id');
  const router = useRouter();
  const { items } = useMock{Entity}();
  const item = useMemo(
    () => (id === null ? undefined : items.find((i) => i.id === id)),
    [items, id],
  );

  // Only for tabs with relatedEntity. {relatedRefField} = the select field on the
  // RELATED entity that points at this entity (e.g. `managerId` on Warehouse).
  const { items: relatedItems } = useMock{RelatedEntity}();
  const filteredRelated = useMemo(
    () => relatedItems.filter((r) => r.{relatedRefField} === id),
    [relatedItems, id],
  );

  const [activeTab, setActiveTab] = useState<Key>('tab-0');

  if (!item) {
    return (
      <div style={pageStyle}>
        <div style={contentStyle}>
          <PageHeader>
            <ContentHeader title="找不到資料" onBackClick={() => router.push('/{route}')} />
          </PageHeader>
          <Section>
            <div style={sectionBodyStyle}>
              <Typography variant="body">找不到這筆資料，可能已被刪除或網址不正確。</Typography>
              <Button onClick={() => router.push('/{route}')}>返回列表</Button>
            </div>
          </Section>
        </div>
      </div>
    );
  }

  return (
    <div style={pageStyle}>
      <div style={contentStyle}>
        <PageHeader>
          <ContentHeader
            title={`${item.name} 詳情`}
            onBackClick={() => router.push('/{route}')}
          />
        </PageHeader>

        {/* Direct child of .content, default size="main" */}
        <Tab activeKey={activeTab} onChange={setActiveTab}>
          <TabItem key="tab-0">{tabSpec[0].label}</TabItem>
          <TabItem key="tab-1">{tabSpec[1].label}</TabItem>
        </Tab>

        <Section>
          {activeTab === 'tab-0' && (
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--mzn-spacing-gap-comfort)' }}>
              {/* Render one <div> per field in tabSpec.fields */}
              <div>
                <Typography variant="caption" color="text-neutral-light">{fieldLabel}</Typography>
                <Typography variant="body">{String(item[fieldName])}</Typography>
              </div>
            </div>
          )}

          {activeTab === 'tab-1' && (
            <Table
              fullWidth
              dataSource={filteredRelated}
              columns={relatedColumns}
            />
          )}
        </Section>
      </div>
    </div>
  );
}

// `useSearchParams` needs a Suspense boundary for static export.
export default function {Entity}DetailPage(): ReactNode {
  return (
    <Suspense fallback={null}>
      <{Entity}DetailContent />
    </Suspense>
  );
}
```

**Fallback when `PageSpec.tabs` is absent**: render a single "基本資訊" tab containing every entity field as a label/value pair.

---

## 3. Form Page

**Use for**: Standalone create/edit form (when forms are too complex for a modal).

### File Structure

```
app/(admin)/{route}/create/
└── page.tsx
```

### Template

```tsx
'use client';

import { useCallback, type ReactNode } from 'react';
import { useRouter } from 'next/navigation';
import { useForm } from 'react-hook-form';
import { yupResolver } from '@hookform/resolvers/yup';
import * as yup from 'yup';
import { Button, Input, PageHeader, Section } from '@mezzanine-ui/react';
import FormField from '@mezzanine-ui/react/Form/FormField';
import { FormFieldLayout } from '@mezzanine-ui/core/form';
import ContentHeader from '@mezzanine-ui/react/ContentHeader';
import { useMock{Entity} } from '@/hooks/useMock{Entity}';
import { contentStyle, pageStyle } from '@/utils/pageLayout';

const {entity}FormSchema = yup.object({
  name: yup.string().required('請輸入名稱'),
});

type {Entity}FormData = yup.InferType<typeof {entity}FormSchema>;

export default function Create{Entity}Page(): ReactNode {
  const router = useRouter();
  const { create } = useMock{Entity}();

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<{Entity}FormData>({
    resolver: yupResolver({entity}FormSchema),
    defaultValues: { name: '' },
  });

  const handleFormSubmit = useCallback((data: {Entity}FormData): void => {
    // Fields the form does not collect still need defaults, or the list shows empty cells
    create({ ...data, /* status: '啟用', code: faker.string.alphanumeric(8).toUpperCase(), ... */ });
    router.push('/{route}');
  }, [create, router]);

  return (
    <div style={pageStyle}>
      <div style={contentStyle}>
        <PageHeader>
          <ContentHeader title="新增{entityLabel}" onBackClick={() => router.back()} />
        </PageHeader>

        <Section>
          <form
            onSubmit={(e) => { void handleSubmit(handleFormSubmit)(e); }}
            style={{ display: 'flex', flexDirection: 'column', gap: 'var(--mzn-spacing-gap-comfort)', maxWidth: 720 }}
          >
            <FormField
              name="name"
              label="名稱"
              layout={FormFieldLayout.VERTICAL}
              required
              severity={errors.name ? 'error' : 'info'}
              hintText={errors.name?.message}
            >
              <Input
                fullWidth
                placeholder="請輸入名稱"
                error={!!errors.name}
                name={register('name').name}
                onChange={(e) => { void register('name').onChange(e); }}
                onBlur={(e) => { void register('name').onBlur(e); }}
                inputRef={register('name').ref}
              />
            </FormField>

            {/* Additional fields — see COMPONENT_MAPPING.md */}

            <div style={{ display: 'flex', gap: 'var(--mzn-spacing-gap-calm)', justifyContent: 'flex-end', marginTop: 'var(--mzn-spacing-gap-comfort)' }}>
              <Button
                type="button"
                variant="base-secondary"
                onClick={() => router.back()}
                disabled={isSubmitting}
              >
                取消
              </Button>
              <Button type="submit" loading={isSubmitting}>儲存</Button>
            </div>
          </form>
        </Section>
      </div>
    </div>
  );
}
```

---

## 4. Dashboard Page

**Use for**: Overview page with stat cards and summary tables.

### Template

```tsx
'use client';

import { useMemo, type ReactNode } from 'react';
import {
  Icon,
  PageHeader,
  Section,
  Table,
  Tag,
  Typography,
} from '@mezzanine-ui/react';
import type { TableColumn } from '@mezzanine-ui/react';
import ContentHeader from '@mezzanine-ui/react/ContentHeader';
import { BoxIcon, CheckedIcon, FolderMoveIcon } from '@mezzanine-ui/icons';
import { useMockProduct } from '@/hooks/useMockProduct';
import { useMockWarehouse } from '@/hooks/useMockWarehouse';
import { contentStyle, pageStyle, sectionBodyStyle } from '@/utils/pageLayout';

function StatCard({ title, value, icon }: { readonly title: string; readonly value: string | number; readonly icon: ReactNode }): ReactNode {
  return (
    <div style={{
      padding: 'var(--mzn-spacing-padding-vertical-relaxed) var(--mzn-spacing-padding-horizontal-relaxed)',
      borderRadius: 'var(--mzn-radius-roomy)',
      border: '1px solid var(--mzn-color-border-neutral)',
      display: 'flex',
      alignItems: 'center',
      gap: 'var(--mzn-spacing-gap-comfort)',
    }}>
      {icon}
      <div>
        <Typography variant="caption" color="text-neutral-light">{title}</Typography>
        <Typography variant="h3">{value}</Typography>
      </div>
    </div>
  );
}

export default function DashboardPage(): ReactNode {
  const { items: products } = useMockProduct();
  const { items: warehouses } = useMockWarehouse();

  const stats = useMemo(() => ({
    productCount: products.length,
    warehouseCount: warehouses.length,
    activeProducts: products.filter((p) => p.isActive).length,
  }), [products, warehouses]);

  const recentProducts = useMemo(
    () => [...products].sort((a, b) =>
      new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime(),
    ).slice(0, 5),
    [products],
  );

  const recentProductColumns = useMemo((): TableColumn<typeof products[number]>[] => [
    { key: 'name', title: '商品名稱', dataIndex: 'name', width: 200 },
    { key: 'category', title: '分類', dataIndex: 'category', width: 100 },
  ], []);

  return (
    <div style={pageStyle}>
      <div style={contentStyle}>
        <PageHeader>
          <ContentHeader title="總覽" description="營運資訊快覽" />
        </PageHeader>

        <Section>
          <div style={{ ...sectionBodyStyle, rowGap: 'var(--mzn-spacing-gap-spacious)' }}>
            <div style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))',
              gap: 'var(--mzn-spacing-gap-comfort)',
            }}>
              <StatCard title="商品總數" value={stats.productCount} icon={<Icon icon={BoxIcon} size={24} />} />
              <StatCard title="倉庫數量" value={stats.warehouseCount} icon={<Icon icon={FolderMoveIcon} size={24} />} />
              <StatCard title="啟用商品" value={stats.activeProducts} icon={<Icon icon={CheckedIcon} size={24} />} />
            </div>

            <div>
              <Typography variant="h3" style={{ marginBottom: 'var(--mzn-spacing-gap-calm)' }}>狀態分佈</Typography>
              <div style={{ display: 'flex', gap: 'var(--mzn-spacing-gap-calm)', flexWrap: 'wrap' }}>
                <Tag label={`啟用中: ${stats.activeProducts}`} />
                <Tag label={`停用: ${stats.productCount - stats.activeProducts}`} />
              </div>
            </div>

            <div>
              <Typography variant="h3" style={{ marginBottom: 'var(--mzn-spacing-gap-calm)' }}>最近異動</Typography>
              <Table
                fullWidth
                dataSource={recentProducts}
                columns={recentProductColumns}
              />
            </div>

            <div style={{
              padding: 'var(--mzn-spacing-padding-vertical-breath) var(--mzn-spacing-padding-horizontal-breath)',
              border: '2px dashed var(--mzn-color-border-neutral)',
              borderRadius: 'var(--mzn-radius-roomy)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              minHeight: 200,
            }}>
              <Typography color="text-neutral-light">圖表區域（待整合）</Typography>
            </div>
          </div>
        </Section>
      </div>
    </div>
  );
}
```

---

## 5. Export (CSV Download) Pattern

**Use for**: Any list page whose `actions` array contains `'export'`.

### Utility Function

Create `src/utils/downloadCSV.ts` once per project:

```tsx
'use client';

interface CSVColumn<T> {
  readonly title: string;
  readonly dataIndex?: keyof T;
  readonly render?: (source: T) => string;
}

export function downloadCSV<T extends Record<string, unknown>>(
  data: readonly T[],
  columns: readonly CSVColumn<T>[],
  filename: string,
): void {
  const header = columns.map((col) => col.title).join(',');
  const rows = data.map((item) =>
    columns
      .map((col) => {
        const value = col.render
          ? col.render(item)
          : String(col.dataIndex ? item[col.dataIndex] ?? '' : '');
        return value.includes(',') || value.includes('"')
          ? `"${value.replace(/"/g, '""')}"`
          : value;
      })
      .join(','),
  );

  const csvContent = [header, ...rows].join('\n');
  const BOM = '\uFEFF';
  const blob = new Blob([BOM + csvContent], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);

  const link = document.createElement('a');
  link.href = url;
  link.download = `${filename}.csv`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}
```

### Integration with PageHeader

Put the export button inside `<ContentHeader>` alongside the primary create button:

```tsx
import { Button, PageHeader } from '@mezzanine-ui/react';
import ContentHeader from '@mezzanine-ui/react/ContentHeader';
import { DownloadIcon } from '@mezzanine-ui/icons';
import { downloadCSV } from '@/utils/downloadCSV';

<PageHeader>
  <ContentHeader title="商品管理">
    <Button
      variant="base-secondary"
      icon={DownloadIcon}
      onClick={() => downloadCSV(items, exportColumns, 'products')}
    >
      匯出 CSV
    </Button>
    <Button onClick={handleCreate}>新增商品</Button>
  </ContentHeader>
</PageHeader>
```

---

## Common Patterns

### `'use client'` Directive

Every page and component file **must** start with `'use client'` since every prototype uses `useState`, `useForm`, and other client hooks.

### Mezzanine-UI Spacing

Use the semantic CSS variables for spacing, never hardcoded pixels. Numeric tokens such as `--mzn-spacing-6` are **not defined** by `@mezzanine-ui/system`; a declaration using them is silently dropped.

| Purpose                    | Token                                                                      | Default value |
| -------------------------- | -------------------------------------------------------------------------- | ------------- |
| Gap between items          | `--mzn-spacing-gap-tight` / `base` / `calm` / `comfort` / `spacious`       | 4 / 8 / 12 / 16 / 24 |
| Horizontal padding         | `--mzn-spacing-padding-horizontal-base` / `comfort` / `spacious` / `open` / `relaxed` / `breath` | 8 / 12 / 16 / 20 / 24 / 32 |
| Vertical padding           | `--mzn-spacing-padding-vertical-base` / `comfort` / `spacious` / `generous` / `relaxed` / `breath` | 8 / 12 / 16 / 20 / 24 / 32 |
| Border radius              | `--mzn-radius-base` / `roomy`                                              | 4 / 8 |
| Neutral border colour      | `--mzn-color-border-neutral`                                               | gray-400 |

### Date Formatting

```tsx
import { format } from 'date-fns';
format(new Date(value), 'yyyy/MM/dd');
```

### Component Prop Details

All primitive APIs live in `plugin:mezzanine-ui:using-mezzanine-ui-react` (`components/*.md`). When in doubt, open that skill rather than guessing prop names.
