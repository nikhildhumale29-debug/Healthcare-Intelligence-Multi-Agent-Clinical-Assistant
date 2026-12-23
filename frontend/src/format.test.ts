import { expect, test } from "vitest";
import { resultValue } from "./format";

test("rounds numbers and adds the unit", () => {
  expect(resultValue({ value_numeric: 84.1677, unit: "kg" })).toBe("84.17 kg");
});

test("falls back to text", () => {
  expect(resultValue({ value_numeric: null, value_text: "Never smoker" })).toBe("Never smoker");
});
