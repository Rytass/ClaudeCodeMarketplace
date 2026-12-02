# DatePicker

> **Source**: [GitHub Source](https://github.com/Mezzanine-UI/mezzanine/tree/main/packages/ng/date-picker) · Verified 1.0.0-rc.26 (2026-11-22)
>
> **Storybook**: https://storybook-ng.mezzanine-ui.org/?path=/docs/data-entry-date-picker--docs

A single-date picker that opens a calendar popover on input focus. Supports `day`, `week`, `month`, `year`, `quarter`, and `half-year` calendar modes. The typed input accepts formatted date strings (character-by-character mask). Implements `ControlValueAccessor` binding `DateType` (a string ISO date or the library's internal date representation). Requires `MZN_CALENDAR_CONFIG` to be provided (via an `MZN_CALENDAR_CONFIG` provider in `ApplicationConfig`, or an ancestor `[mznCalendarConfigProvider]` directive).

## Import

```ts
import {
  MznDatePicker,
  MznDatePickerCalendar,
  type MznDatePickerCalendarProps,
} from '@mezzanine-ui/ng/date-picker';
import type { DateType, CalendarMode } from '@mezzanine-ui/core/calendar';

// Required config (ApplicationConfig provider, or ancestor [mznCalendarConfigProvider] directive):
import { MZN_CALENDAR_CONFIG, createCalendarConfig, MznCalendarConfigProvider } from '@mezzanine-ui/ng/calendar';
```

## Selector

`[mznDatePicker]` — attribute selector applicable to any host element. `<div mznDatePicker>` is the idiomatic usage; the selector is not restricted to `div`.

## Inputs

| Input                   | Type                                | Default    | Description                                                  |
| ----------------------- | ----------------------------------- | ---------- | ------------------------------------------------------------ |
| `value`                 | `DateType \| undefined`             | —          | Input-driven date value (only applied when not `undefined`; use the form control or `(dateChanged)` to clear) |
| `mode`                  | `CalendarMode`                      | `'day'`    | Calendar mode: `'day' \| 'week' \| 'month' \| 'year' \| 'quarter' \| 'half-year'` |
| `format`                | `string`                            | —          | Display format; defaults to mode's default (e.g. `'YYYY-MM-DD'` for `day`) |
| `placeholder`           | `string`                            | `''`       | Placeholder text                                             |
| `disabled`              | `boolean`                           | `false`    | Disabled state                                               |
| `readOnly`              | `boolean`                           | `false`    | Read-only state                                              |
| `error`                 | `boolean`                           | `false`    | Error state styling                                          |
| `fullWidth`             | `boolean`                           | `false`    | Stretch to container width                                   |
| `clearable`             | `boolean`                           | `true`     | Show clear button                                            |
| `size`                  | `TextFieldSize`                     | `'main'`   | `'main' \| 'sub'`                                            |
| `referenceDate`         | `DateType`                          | —          | Initial calendar reference month/year                        |
| `disabledMonthSwitch`   | `boolean`                           | `false`    | Disable month navigation buttons in calendar                 |
| `disabledYearSwitch`    | `boolean`                           | `false`    | Disable year navigation buttons in calendar                  |
| `disableOnNext`         | `boolean`                           | `false`    | Disable "next" navigation button                             |
| `disableOnPrev`         | `boolean`                           | `false`    | Disable "previous" navigation button                         |
| `disableOnDoubleNext`   | `boolean`                           | `false`    | Disable "double next" navigation button                      |
| `disableOnDoublePrev`   | `boolean`                           | `false`    | Disable "double previous" navigation button                  |
| `displayMonthLocale`    | `string`                            | —          | Locale for month labels                                      |
| `displayWeekDayLocale`  | `string`                            | —          | Locale for weekday labels                                    |
| `isDateDisabled`        | `(date: DateType) => boolean`       | —          | Predicate to disable specific dates                          |
| `isMonthDisabled`       | `(date: DateType) => boolean`       | —          | Predicate to disable months                                  |
| `isYearDisabled`        | `(date: DateType) => boolean`       | —          | Predicate to disable years                                   |
| `isWeekDisabled`        | `(date: DateType) => boolean`       | —          | Predicate to disable weeks                                   |
| `isQuarterDisabled`     | `(date: DateType) => boolean`       | —          | Predicate to disable quarters                                |
| `isHalfYearDisabled`    | `(date: DateType) => boolean`       | —          | Predicate to disable half-years                              |
| `quickSelect`           | `{ activeId?: string; options: ReadonlyArray<CalendarQuickSelectOption> }` | — | Quick select shortcut options |
| `renderAnnotations`     | `(date: DateType) => CalendarDayAnnotation` | —  | Per-date annotation render function                          |
| `calendarProps`         | `MznDatePickerCalendarProps`        | —          | Calendar-only settings bundle (see below); flat inputs of the same name take priority. Hoist to a class field or signal — an inline object literal changes on every change detection |

> Inputs declared with signal API (`input()`) accept both static and reactive values.

`MznDatePickerCalendarProps` (all fields optional): `calendarDaysProps`, `calendarWeeksProps`, `calendarMonthsProps`, `calendarQuartersProps`, `calendarHalfYearsProps`, `calendarYearsProps` (each `MznCalendarBoardProps`), `calendarFooterControlProps` (`MznCalendarFooterControlProps`, e.g. `{ children: { day: '今天', month: '本月' } }` — prefer a per-mode label map because the footer follows the panel the user drilled down to), `disabledFooterControl` (`boolean`, hides the footer control), `displayWeekDayLocale` (`string`), `quickSelect` (`{ activeId?, options }`), `renderAnnotations` (`(date: DateType) => CalendarDayAnnotation`).

## Outputs

| Output            | Type                                 | Description                           |
| ----------------- | ------------------------------------ | ------------------------------------- |
| `dateChanged`     | `OutputEmitterRef<DateType \| undefined>` | Emitted on date selection or clear |
| `calendarToggled` | `OutputEmitterRef<boolean>`          | Emitted when calendar opens/closes    |

## ControlValueAccessor

`MznDatePicker` implements `ControlValueAccessor` binding `DateType | undefined`.

```html
<!-- formControlName -->
<form [formGroup]="form">
  <div mznDatePicker formControlName="birthDate" placeholder="Birthday" mode="day"></div>
</form>

<!-- formControl -->
<div mznDatePicker [formControl]="startDateCtrl" placeholder="Start date"></div>

<!-- ngModel -->
<div mznDatePicker [(ngModel)]="selectedDate" placeholder="Select date"></div>
```

`writeValue(DateType | undefined)` stores the value in `internalValue` and syncs `internalReferenceDate` so the calendar opens at the selected date's month. `null`/`undefined` clears the selection.

## Required Provider

All date/time components require `MZN_CALENDAR_CONFIG`. Provide it once in `ApplicationConfig`:

```ts
// app.config.ts
import { ApplicationConfig } from '@angular/core';
import { MZN_CALENDAR_CONFIG, createCalendarConfig, CalendarLocale } from '@mezzanine-ui/ng/calendar';
import CalendarMethodsDayjs from '@mezzanine-ui/core/calendarMethodsDayjs';

export const appConfig: ApplicationConfig = {
  providers: [
    {
      provide: MZN_CALENDAR_CONFIG,
      useValue: createCalendarConfig(CalendarMethodsDayjs, {
        locale: CalendarLocale.ZH_TW,
      }),
    },
  ],
};
```

(`MznCalendarConfigProvider` is an attribute directive `[mznCalendarConfigProvider]`, not a provider function; see `Calendar.md`.)

## Usage

```html
<!-- Basic reactive form -->
<form [formGroup]="form">
  <div mznFormField name="startDate" label="Start Date"
       [severity]="form.get('startDate')?.invalid ? 'error' : 'info'">
    <div mznDatePicker
      formControlName="startDate"
      placeholder="YYYY-MM-DD"
      [fullWidth]="true"
      [isDateDisabled]="isPastDate">
    </div>
  </div>
</form>

<!-- Month picker with disabled dates -->
<div mznDatePicker
  [(ngModel)]="selectedMonth"
  mode="month"
  placeholder="Select month"
  [clearable]="true">
</div>
```

```ts
import { MznDatePicker } from '@mezzanine-ui/ng/date-picker';
import type { DateType } from '@mezzanine-ui/core/calendar';
import { ReactiveFormsModule, FormGroup, FormControl, Validators } from '@angular/forms';

// DateType 為 ISO UTC 字串，不可用 toISOString().split('T')[0]（UTC+8 會少一天）；先轉本地日期再比較
const toLocalDate = (value: string | Date): string => {
  const d = new Date(value);
  const pad = (n: number): string => String(n).padStart(2, '0');

  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
};

@Component({
  imports: [MznDatePicker, MznFormField, ReactiveFormsModule],  // MznFormField from '@mezzanine-ui/ng/form'
})
export class BookingFormComponent {
  readonly form = new FormGroup({
    startDate: new FormControl<DateType | undefined>(undefined, Validators.required),
  });

  readonly isPastDate = (date: DateType): boolean => {
    return toLocalDate(date) < toLocalDate(new Date());
  };
}
```

## Injected Services / DI

`ClickAwayService` is injected in `ngAfterViewInit` and registers a click-outside listener on the host element. When the calendar is open and the user clicks outside, it closes the calendar and calls `onTouched()` to mark the control as touched.

`MZN_CALENDAR_CONFIG` is also injected (required) to supply the locale and date-formatting helpers. Provide it once at the application root via an `MZN_CALENDAR_CONFIG` provider (see Required Provider), or per-subtree via the `[mznCalendarConfigProvider]` directive.

`DestroyRef` and `ElementRef<HTMLElement>` are also injected internally for cleanup wiring and host-element access — these are Angular platform primitives, not Mezzanine-specific.

## MznDatePickerCalendar (sibling public export)

`MznDatePickerCalendar` is a first-class public export from `@mezzanine-ui/ng/date-picker` — it pairs `MznPopper` with `MznCalendar` and is the calendar popover that `MznDatePicker` itself uses internally. You can consume it directly when building custom picker compositions.

**Selector**: `[mznDatePickerCalendar]`

### Inputs

| Input                     | Type                                                        | Default              | Description                                               |
| ------------------------- | ----------------------------------------------------------- | -------------------- | --------------------------------------------------------- |
| `anchor`                  | `HTMLElement \| ElementRef<HTMLElement> \| null`           | `null`               | Reference element for Popper positioning                  |
| `open`                    | `boolean`                                                   | `false`              | Whether the popover is visible                            |
| `mode`                    | `CalendarMode`                                              | `'day'`              | Calendar mode                                             |
| `referenceDate`           | `DateType`                                                  | `''`                 | Reference date driving the displayed month/year           |
| `value`                   | `DateType \| undefined`                                     | `undefined`          | Currently-selected date                                   |
| `calendarProps`           | `MznDatePickerCalendarProps \| undefined`                   | `undefined`          | Calendar-only settings bundle (same shape as the `MznDatePicker` input) |
| `disableOnDoubleNext`     | `boolean`                                                   | `false`              | Disable the calendar "jump forward 2" control             |
| `disableOnDoublePrev`     | `boolean`                                                   | `false`              | Disable the calendar "jump back 2" control                |
| `disableOnNext`           | `boolean`                                                   | `false`              | Disable the calendar "next" control                       |
| `disableOnPrev`           | `boolean`                                                   | `false`              | Disable the calendar "prev" control                       |
| `disabledMonthSwitch`     | `boolean`                                                   | `false`              | Disable month switcher button                             |
| `disabledYearSwitch`      | `boolean`                                                   | `false`              | Disable year switcher button                              |
| `displayMonthLocale`      | `string \| undefined`                                       | —                    | Locale for month-header display                           |
| `displayWeekDayLocale`    | `string \| undefined`                                       | —                    | Locale for weekday-header display                         |
| `isDateDisabled`          | `((date: DateType) => boolean) \| undefined`                | —                    | Per-date predicate                                        |
| `isHalfYearDisabled`      | `((date: DateType) => boolean) \| undefined`                | —                    | Per-half-year predicate                                   |
| `isMonthDisabled`         | `((date: DateType) => boolean) \| undefined`                | —                    | Per-month predicate                                       |
| `isQuarterDisabled`       | `((date: DateType) => boolean) \| undefined`                | —                    | Per-quarter predicate                                     |
| `isWeekDisabled`          | `((date: DateType) => boolean) \| undefined`                | —                    | Per-week predicate                                        |
| `isYearDisabled`          | `((date: DateType) => boolean) \| undefined`                | —                    | Per-year predicate                                        |
| `popperPlacement`         | `PopperPlacement`                                           | `'bottom-start'`     | Popper placement                                          |
| `popperOffsetOptions`     | `PopperOffsetOptions`                                       | `{ mainAxis: 4 }`    | Popper offset middleware options                          |
| `quickSelect`             | `{ activeId?: string; options: ReadonlyArray<CalendarQuickSelectOption> } \| undefined` | — | Quick-select shortcuts for the footer                     |
| `renderAnnotations`       | `((date: DateType) => CalendarDayAnnotation) \| undefined`  | —                    | Per-cell annotation renderer                              |

### Outputs

| Output        | Type                   | Description                                     |
| ------------- | ---------------------- | ----------------------------------------------- |
| `dateChanged` | `output<DateType>()`   | Emitted when a date is selected in the calendar |
| `hover`       | `output<DateType>()`   | Emitted when a calendar cell is hovered         |
| `leave`       | `output<void>()`       | Emitted when the pointer leaves the calendar    |

> `MznDatePickerCalendar` does not implement ControlValueAccessor — it is a purely presentational popover for composing custom pickers.

## Notes

- `MznDatePicker` standalone `imports`: `MznDatePickerCalendar`, `MznIcon`, `MznPickerTrigger` (internal; consumers only import `MznDatePicker`).
- `MznDatePicker` does not implement `setDisabledState`; use the `[disabled]` / `[readOnly]` inputs rather than `control.disable()` to disable the field.
- `Enter` / `Escape` in the input close the calendar; selecting a date in the calendar closes it and emits `dateChanged`.
- `MZN_CALENDAR_CONFIG` must be provided — without it the component throws. Provide it in the `ApplicationConfig` providers array via `createCalendarConfig(...)`, or wrap with `[mznCalendarConfigProvider]`.
- The `format` input falls back to `getDefaultModeFormat(mode)` if not provided (e.g. `'YYYY-MM-DD'` for `day`, `'YYYY-MM'` for `month`).
- Typed input validation combines `isDateDisabled`, `isMonthDisabled`, etc. into a single `validateFn` predicate. Typing a disabled date in the input is silently rejected.
- Unlike React's `onChange?: (date) => void`, Angular uses CVA — no explicit handler needed when using `formControlName` / `[(ngModel)]`.
- `(dateChanged)` is provided as an additional event output alongside CVA, useful when you need to react to date changes without forms (e.g. driving a separate filter).
- See also `DateRangePicker.md` for the range variant, and `DateTimePicker.md` for combined date+time selection.
- **`dateChanged` 與 CVA 可能收到 `undefined`**：按清除鈕會送 `undefined`（`onClear`），型別為 `DateType | undefined`，handler 要用 `if (!value)` 判斷。輸入框為空或不完整時按 Enter／點外部不會送值。
- **值是 ISO UTC instant 字串（dayjs／moment 轉接器為 `toISOString()`，Temporal 為 `toInstant().toString()`）**：台北時間 12/02 00:00 是 `2026-12-01T16:00:00.000Z`，**直接取前 10 碼（`split('T')[0]`、`slice(0, 10)`）會少一天**。要日期字串請用 date library 轉回本地時區再 format（例如 `dayjs(value).format('YYYY-MM-DD')`）；沒有 date library 時用本地年月日組字串。Luxon 轉接器的 `toISO()` 帶本地 offset，不受影響，但跨轉接器不要依賴此行為。
- **focus 時輸入框被重設為格式樣板**：內部值不符 `format` 的遮罩時（`value` 用了不同格式解析出的字串），focus 會把顯示重設成樣板（看起來被清空）；incomplete 輸入 blur 同樣重設顯示，且只重設顯示、不發出 `undefined`（`DatePicker` 未綁定 `valueCleared`，依原始碼推導）。
