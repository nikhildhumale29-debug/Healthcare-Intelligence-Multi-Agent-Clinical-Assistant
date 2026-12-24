export type View = "month" | "week" | "day";

/** Local calendar date as YYYY-MM-DD. */
export function dayKey(date: Date): string {
  const two = (n: number) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${two(date.getMonth() + 1)}-${two(date.getDate())}`;
}

export function addDays(date: Date, days: number): Date {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate() + days);
}

/** The days shown for a view. Weeks start on Sunday. */
export function visibleDays(date: Date, view: View): Date[] {
  if (view === "day") return [addDays(date, 0)];
  if (view === "week") {
    const start = addDays(date, -date.getDay());
    return Array.from({ length: 7 }, (_, i) => addDays(start, i));
  }
  const first = new Date(date.getFullYear(), date.getMonth(), 1);
  const start = addDays(first, -first.getDay());
  const length = new Date(date.getFullYear(), date.getMonth() + 1, 0).getDate();
  const cells = Math.ceil((first.getDay() + length) / 7) * 7;
  return Array.from({ length: cells }, (_, i) => addDays(start, i));
}

/** Move one month, week or day. */
export function step(date: Date, view: View, direction: 1 | -1): Date {
  if (view === "month") return new Date(date.getFullYear(), date.getMonth() + direction, 1);
  return addDays(date, direction * (view === "week" ? 7 : 1));
}
