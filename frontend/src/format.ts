export type Row = Record<string, string | number | null>;

const text = (value: Row[string]) => (value === null || value === undefined ? "-" : String(value));
const day = (value: Row[string]) => (value ? String(value).slice(0, 10) : "-");

export function resultValue(row: Row): string {
  if (row.value_numeric !== null && row.value_numeric !== undefined) {
    return `${Number(Number(row.value_numeric).toFixed(2))} ${row.unit ?? ""}`.trim();
  }
  return text(row.value_text);
}

const itemTab = (label: string) => ({
  label,
  columns: ["Name", "Status", "Date"],
  cells: (r: Row) => [text(r.display_name ?? r.code), text(r.status), day(r.event_time)],
});

export const TABS = {
  reports: {
    label: "Lab reports",
    columns: ["Test", "Result", "Date", "PDF"],
    cells: (r: Row) => [text(r.test_name), text(r.result), day(r.report_date)],
  },
  live: {
    label: "Live (simulated)",
    columns: ["Measure", "Value", "Time"],
    cells: (r: Row) => [
      text(r.metric).replace("_", " "),
      `${text(r.value)} ${text(r.unit)}`,
      new Date(String(r.recorded_at)).toLocaleTimeString(),
    ],
  },
  "items/medications": itemTab("Medicines"),
  "items/allergies": itemTab("Allergies"),
  "items/procedures": itemTab("Procedures"),
  "items/immunizations": itemTab("Vaccines"),
  conditions: {
    label: "Conditions",
    columns: ["Condition", "Status", "Started"],
    cells: (r: Row) => [text(r.display_name ?? r.code), text(r.clinical_status), day(r.onset_time)],
  },
  observations: {
    label: "Results",
    columns: ["Test", "Value", "Date"],
    cells: (r: Row) => [text(r.display_name ?? r.code), resultValue(r), day(r.effective_time)],
  },
  encounters: {
    label: "Visits",
    columns: ["Type", "Status", "Date"],
    cells: (r: Row) => [text(r.encounter_class), text(r.status), day(r.start_time)],
  },
};

export type TabName = keyof typeof TABS;
