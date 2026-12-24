import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router";
import { api } from "./api";
import { dayKey, step, visibleDays, type View } from "./dates";

type Appointment = {
  id: number;
  patient_id: number;
  patient_name: string;
  start_time: string;
  status: string;
  record_shared: boolean;
};
type Data = {
  appointments: Appointment[];
  hours: { day: string; start: string; end: string }[];
};

const WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const clock = (value: Date) =>
  value.toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit", hour12: true });
/** "14:00" becomes "2:00 pm". */
const hour = (value: string) => clock(new Date(`2000-01-01T${value}:00`));

export function MyCalendar() {
  const [date, setDate] = useState(() => new Date());
  const [view, setView] = useState<View>("month");
  const [open, setOpen] = useState<Appointment | null>(null);
  const { data, error } = useQuery({
    queryKey: ["my-calendar"],
    queryFn: () => api<Data>("/my/calendar"),
  });

  if (error) return <p className="error">{error.message}</p>;
  if (!data) return <p>Loading...</p>;

  const byDay = new Map<string, Appointment[]>();
  for (const item of data.appointments) {
    const key = dayKey(new Date(item.start_time));
    byDay.set(key, [...(byDay.get(key) ?? []), item]);
  }
  const hours = new Map(data.hours.map((h) => [h.day, h]));
  const today = dayKey(new Date());
  const todays = (byDay.get(today) ?? []).filter((a) => a.status !== "cancelled");

  return (
    <>
      <div className="page-head">
        <div>
          <h1>My calendar</h1>
          <p className="muted">Appointments today: {todays.length}</p>
        </div>
      </div>

      <section className="card">
        <div className="row between">
          <div className="row">
            <button onClick={() => setDate(new Date())}>Today</button>
            <button aria-label="Previous" onClick={() => setDate(step(date, view, -1))}>&lsaquo;</button>
            <button aria-label="Next" onClick={() => setDate(step(date, view, 1))}>&rsaquo;</button>
            <strong>
              {view === "day" ? date.toDateString()
                : date.toLocaleDateString("en-IN", { month: "long", year: "numeric" })}
            </strong>
          </div>
          <select aria-label="View" value={view} onChange={(e) => setView(e.target.value as View)}>
            <option value="month">Monthly</option>
            <option value="week">Weekly</option>
            <option value="day">Daily</option>
          </select>
        </div>

        <div className={`grid ${view}`}>
          {view !== "day" && WEEKDAYS.map((d) => <div key={d} className="weekday">{d}</div>)}
          {visibleDays(date, view).map((d) => {
            const key = dayKey(d);
            const items = byDay.get(key) ?? [];
            const limit = view === "month" ? 2 : items.length;
            const shift = hours.get(key);
            return (
              <div key={key}
                className={`cell ${view === "month" && d.getMonth() !== date.getMonth() ? "faded" : ""}`}>
                <span className={key === today ? "number today" : "number"}>{d.getDate()}</span>
                {shift && <small className="muted">{hour(shift.start)} - {hour(shift.end)}</small>}
                {items.slice(0, limit).map((a) => (
                  <button key={a.id} className={`chip tone4 ${a.status}`} onClick={() => setOpen(a)}>
                    <span>{a.patient_name}</span>
                    <small>{clock(new Date(a.start_time))}</small>
                  </button>
                ))}
                {items.length > limit && (
                  <button className="more" onClick={() => { setDate(d); setView("day"); }}>
                    {items.length - limit} more...
                  </button>
                )}
              </div>
            );
          })}
        </div>
      </section>

      {open && (
        <div className="overlay" onClick={() => setOpen(null)}>
          <div className="popup" role="dialog" aria-modal="true" aria-label="Appointment details"
            onClick={(e) => e.stopPropagation()}>
            <div className="row between">
              <strong>Appointment #{open.id}</strong>
              <button onClick={() => setOpen(null)}>Close</button>
            </div>
            <div className="box">
              <p><strong>{open.patient_name}</strong> (patient {open.patient_id})</p>
              <p>{new Date(open.start_time).toLocaleDateString("en-IN", { dateStyle: "medium" })},{" "}
                {clock(new Date(open.start_time))}</p>
              <p>Status: {open.status}</p>
            </div>
            <p>
              {open.record_shared
                ? <Link to={`/professional/patients/${open.patient_id}`}>Open patient record</Link>
                : <span className="muted">This patient has stopped sharing their record.</span>}
            </p>
            <p className="muted">To change or cancel, ask the admin.</p>
          </div>
        </div>
      )}
    </>
  );
}
