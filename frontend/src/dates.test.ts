import { expect, test } from "vitest";
import { dayKey, step, visibleDays } from "./dates";

test("a month view shows whole weeks from Sunday", () => {
  const days = visibleDays(new Date(2026, 11, 24), "month");

  expect(days.length % 7).toBe(0);
  expect(dayKey(days[0])).toBe("2026-11-29");
  expect(days.map(dayKey)).toContain("2026-12-31");
});

test("moving a month does not skip February", () => {
  expect(dayKey(step(new Date(2027, 0, 31), "month", 1))).toBe("2027-02-01");
});
