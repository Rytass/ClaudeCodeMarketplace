# Mock Data Generation Strategy

Generated prototypes use `@faker-js/faker` with `zh_TW` locale to produce realistic Traditional Chinese mock data, and module-store hooks (`useSyncExternalStore`) for full CRUD interactivity shared across pages.

## Package Dependency

```json
{
  "@faker-js/faker": "^9.0.0"
}
```

## Deterministic Seed

Use `faker.seed()` to produce **deterministic** mock data. This ensures the same data appears across page reloads and is stable for demos and screenshots.

Each entity hook should use a unique seed derived from the entity name. A simple approach:

```tsx
function hashCode(str: string): number {
  let hash = 0;
  for (let i = 0; i < str.length; i++) {
    hash = ((hash << 5) - hash + str.charCodeAt(i)) | 0;
  }
  return Math.abs(hash);
}
```

Call `faker.seed(hashCode('{EntityName}'))` **once** before generating `mock{Entity}Data`, so each entity has consistent but distinct data.

## Hook Pattern (module-level store)

Each entity generates one `useMock{Entity}` hook file. The data lives in a **module-level store** read through `useSyncExternalStore`, so every page of the same browser tab sees the same list: records created on `/create` or in a modal show up in the list and the detail page, and edits and deletes are reflected everywhere. A full reload returns to the seeded data.

Do **not** keep the list in `useState` — each page would hold its own copy and the detail page could never see a record created elsewhere.

```tsx
'use client';

import { useCallback, useSyncExternalStore } from 'react';
import { faker } from '@faker-js/faker/locale/zh_TW';
import type { Mock{Entity} } from '@/types';

function hashCode(str: string): number {
  let hash = 0;
  for (let i = 0; i < str.length; i++) {
    hash = ((hash << 5) - hash + str.charCodeAt(i)) | 0;
  }
  return Math.abs(hash);
}

faker.seed(hashCode('{Entity}'));
faker.setDefaultRefDate('2026-01-01T00:00:00.000Z');

function createMock{Entity}(): Mock{Entity} {
  return {
    id: faker.string.uuid(),
    // ... fields mapped by type (see Field Type → Faker Mapping below)
  };
}

export const mock{Entity}Data: readonly Mock{Entity}[] = Array.from(
  { length: 50 },
  createMock{Entity},
);

// Module-level store: shared by every page in the tab; reload resets it.
let store: readonly Mock{Entity}[] = mock{Entity}Data;
const listeners = new Set<() => void>();

function setItems(
  updater: (prev: readonly Mock{Entity}[]) => readonly Mock{Entity}[],
): void {
  store = updater(store);
  listeners.forEach((notify) => notify());
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

export function useMock{Entity}(): {
  readonly items: readonly Mock{Entity}[];
  readonly create: (values: Omit<Mock{Entity}, 'id'>) => void;
  readonly update: (id: string, values: Partial<Mock{Entity}>) => void;
  readonly remove: (id: string) => void;
} {
  // Third argument = server snapshot: always the seeded data, so the static
  // export / SSR output and the first client render match (no hydration mismatch).
  const items = useSyncExternalStore(subscribe, () => store, () => mock{Entity}Data);

  const create = useCallback((values: Omit<Mock{Entity}, 'id'>): void => {
    const newItem: Mock{Entity} = { ...values, id: faker.string.uuid() };
    setItems((prev) => [newItem, ...prev]);
  }, []);

  const update = useCallback((id: string, values: Partial<Mock{Entity}>): void => {
    setItems((prev) =>
      prev.map((item) => (item.id === id ? { ...item, ...values } : item)),
    );
  }, []);

  const remove = useCallback((id: string): void => {
    setItems((prev) => prev.filter((item) => item.id !== id));
  }, []);

  return { items, create, update, remove } as const;
}
```

Rules:

- `faker.setDefaultRefDate(...)` with a **fixed** ISO date goes right after `faker.seed(...)`. Without it `faker.date.past()` / `recent()` are relative to "now", so the dates baked in at build time differ from the browser's and cause hydration errors days later.
- The store is only ever replaced with a new array (immutable updates); `getSnapshot` must return the same reference until the data changes.
- Fields the create form does not collect (a status, a code, a related id…) still need a **default value**: the page's create handler fills them (`create({ ...values, status: '啟用', code: faker.string.alphanumeric(8).toUpperCase() })`), so no row shows empty cells.
- `/create` pages and modals both call the same hook, so a record created on one is visible on the list and detail pages.

## Field Type → Faker Mapping

| Field Type | Faker Call | Example Output |
|------------|-----------|----------------|
| `string` (name) | `faker.person.fullName()` | "陳建宏" |
| `string` (company) | `faker.company.name()` | "台灣積體電路製造股份有限公司" |
| `string` (generic) | `faker.lorem.words(3)` | "有限公司管理" |
| `string` (code/sku) | `faker.string.alphanumeric(8).toUpperCase()` | "A3K9M2P1" |
| `string` (email) | `faker.internet.email()` | "jianming@example.com" |
| `string` (phone) | `faker.phone.number()` | "02-2345-6789" |
| `string` (address) | `faker.location.streetAddress()` | "台北市信義區松仁路100號" |
| `text` | `faker.lorem.paragraphs(2)` | Long text |
| `number` (count) | `faker.number.int({ min: 1, max: 1000 })` | 42 |
| `number` (price) | `faker.number.int({ min: 100, max: 99999 })` | 12500 |
| `number` (percentage) | `faker.number.float({ min: 0, max: 100, fractionDigits: 1 })` | 87.3 |
| `date` | `faker.date.past().toISOString()` | "2024-03-15T..." |
| `datetime` | `faker.date.recent().toISOString()` | "2024-06-20T14:30:..." |
| `boolean` | `faker.datatype.boolean({ probability: 0.8 })` | true |
| `enum` | `faker.helpers.arrayElement(['option1', 'option2'])` | "option1" |
| `select` (ref) | Referenced entity's id from its mock data | "uuid-of-related" |
| `multiselect` | `faker.helpers.arrayElements(options, { min: 1, max: 3 })` | ["緊急", "重要"] |
| `image` | `faker.image.url({ width: 200, height: 200 })` | "https://picsum.photos/seed/.../200" |
| `file` | `faker.system.commonFileName()` | "report.pdf" |
| `password` | `faker.internet.password({ length: 12 })` | "aB3$xK9mP2qR" |
| `autocomplete` | Same as `string` — choose contextually | "台北市" |

## Type Definition Pattern

Each entity generates a TypeScript type in `src/types/index.ts`. Declare it with `type`, **not** `interface`: `Table` and `downloadCSV` constrain their row type to `Record<string, unknown>`, and an `interface` has no implicit index signature, so it fails type checking.

```typescript
export type Mock{Entity} = {
  readonly id: string;
  readonly name: string;
  readonly category: string;
  readonly price: number;
  readonly isActive: boolean;
  readonly createdAt: string;
  // ... all fields from EntitySpec
};
```

## Contextual Faker Selection

The LLM should choose the most appropriate faker method based on the field's semantic meaning, not just its type. Guidelines:

- Field named `name` + entity is a person → `faker.person.fullName()`
- Field named `name` + entity is a company → `faker.company.name()`
- Field named `name` + entity is a product → `faker.commerce.productName()`
- Field named `email` → `faker.internet.email()`
- Field named `phone` → `faker.phone.number()`
- Field named `address` → `faker.location.streetAddress()`
- Field named `price` or `amount` → `faker.number.int({ min: 100, max: 99999 })`
- Field named `quantity` or `count` → `faker.number.int({ min: 1, max: 1000 })`
- Field named `description` or `note` → `faker.lorem.sentences(2)`
- Field named `createdAt` or `updatedAt` → `faker.date.past().toISOString()`

## Cross-Entity Referential Integrity

When entity A has a `select` or `multiselect` field referencing entity B, the mock data must use **actual IDs** from entity B's data. Follow this pattern:

### Generation Order

Generate hooks for **reference/leaf entities first**, then entities that depend on them. The prototype-generator agent should:

1. Topologically sort entities by their `select`/`multiselect` dependencies
2. Generate independent entities first (no `relatedEntity` fields)
3. Generate dependent entities after, importing from their dependencies

### Cross-Reference Pattern

Reference data is the other hook file's exported `mock{Entity}Data` constant:

```tsx
// src/hooks/useMockOrder.ts (top of file)
'use client';

import { faker } from '@faker-js/faker/locale/zh_TW';
import { mockProductData } from './useMockProduct'; // Import reference data
import type { MockOrder } from '@/types';

// ... hashCode + seed + setDefaultRefDate ...

function createMockOrder(): MockOrder {
  return {
    id: faker.string.uuid(),
    orderNo: faker.string.alphanumeric(8).toUpperCase(),
    // Use actual product ID from reference data
    productId: faker.helpers.arrayElement(mockProductData).id,
    // ...
  };
}
```

Each module seeds immediately before generating, so import order does not change the data.

### Option ids = stored values

A `select` / `enum` field's option `id` must be **exactly the value the mock stores** and the table cell shows, e.g. options `{ id: '原物料', name: '原物料' }` with mock `faker.helpers.arrayElement(['原物料', '半成品', '成品'])`. If they differ, the edit modal cannot pre-select the current value and the list shows raw codes. For a reference `select`, the option id is the referenced entity's `id` and the column renders that entity's name; build the options from the related hook's `items` (e.g. `useMockEmployee().items`), not the seed constant, so newly created records are selectable.

Dates are formatted in local time: build in the same time zone the prototype is viewed in (e.g. `TZ=Asia/Taipei` in a UTC container or CI), otherwise statically exported dates can differ by a day and cause a hydration error.

## Initial Data Count

- Generate **50 items** per entity by default (enough for 5 pages of 10-item pagination)
- For entities that are "reference data" (categories, warehouses) generate **5-10 items**
- Dashboard stats should be derived from actual mock data counts
