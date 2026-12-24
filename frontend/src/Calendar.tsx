import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { api } from "./api";
import { dayKey, step, visibleDays, type View } from "./dates";

type Person = { id: number; full_name: string | null; email: string; patient_id: number | null };
type Appointment = {
  id: number;
  professional_id: number;
  patient_id: number;
  start_time: string;
  status: string;
};
type Data = {
  professionals: Person[];
  patients: Person[];
  patient_names: Record<string, string | null>;
  appointments: Appointment[];
};
type Change = { path: string; method: string; body: unknown };

const WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const clock = (value: string) =>
  new Date(value).toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit", hour12: true });
const monthName = (date: Date) =>
  date.toLocaleDateString("en-IN", { month: "long", year: "numeric" });

export function Calendar() {
  const queryClient = useQueryClient();
  const [date, setDate] = useState(() => new Date());
  const [view, setView] = useState<View>("month");
  const [doctor, setDoctor] = useState("");
  const [status, setStatus] = useState("");
  const [search, setSearch] = useState("");
  const [openId, setOpenId] = useState<number | null>(null);
  const [adding, setAdding] = useState(false);

  const { data, error } = useQuery({
    queryKey: ["admin"],
    queryFn: () => api<Data>("/admin/dashboard"),
  });
  const change = useMutation({
    mutationFn: (c: Change) => api<unknown>(c.path, c.body, c.method),
    onSuccess: () => {
      setOpenId(null);
      setAdding(false);
      queryClient.invalidateQueries({ queryKey: ["admin"] });
    },
  });

  if (error) return <p className="error">{error.message}</p>;
  if (!data) return <p>Loading...</p>;

  const doctorName = (id: number) => {
    const found = data.professionals.find((p) => p.id === id);
    return found?.full_name ?? found?.email ?? `Doctor ${id}`;
  };
  const patientName = (id: number) => data.patient_names[id] ?? `Patient ${id}`;
  const text = search.trim().toLowerCase();
  const shown = data.appointments
    .filter((a) => !doctor || a.professional_id === Number(doctor))
    .filter((a) => !status || a.status === status)
    .filter((a) =>
      `${patientName(a.patient_id)} ${doctorName(a.professional_id)}`.toLowerCase().includes(text))
    .sort((a, b) => a.start_time.localeCompare(b.start_time));

  const byDay = new Map<string, Appointment[]>();
  for (const item of shown) {
    const key = dayKey(new Date(item.start_time));
    byDay.set(key, [...(byDay.get(key) ?? []), item]);
  }

  const today = dayKey(new Date());
  const days = visibleDays(date, view);
  const open = data.appointments.find((a) => a.id === openId);

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Calendar View</h1>
          <p className="muted">Track daily, weekly and monthly appointments.</p>
        </div>
        <input className="search" type="search" placeholder="Search patient or doctor"
          aria-label="Search" value={search} onChange={(e) => setSearch(e.target.value)} />
        <button className="primary" onClick={() => { change.reset(); setAdding(true); }}>
          + Add Appointment
        </button>
      </div>

      <div className="calendar-layout card">
        <aside>
          <div className="row between">
            <strong>{monthName(date)}</strong>
            <span>
              <button aria-label="Previous month" onClick={() => setDate(step(date, "month", -1))}>&lsaquo;</button>{" "}
              <button aria-label="Next month" onClick={() => setDate(step(date, "month", 1))}>&rsaquo;</button>
            </span>
          </div>
          <div className="mini">
            {WEEKDAYS.map((d) => <span key={d} className="muted">{d[0]}</span>)}
            {visibleDays(date, "month").map((d) => (
              <button key={dayKey(d)}
                className={[
                  d.getMonth() !== date.getMonth() ? "faded" : "",
                  dayKey(d) === dayKey(date) ? "selected" : "",
                  byDay.has(dayKey(d)) ? "busy" : "",
                ].join(" ")}
                onClick={() => setDate(d)}>
                {d.getDate()}
              </button>
            ))}
          </div>

          <details open>
            <summary>Filter appointments</summary>
            <select aria-label="Status" value={status} onChange={(e) => setStatus(e.target.value)}>
              <option value="">All statuses</option>
              <option value="scheduled">Scheduled</option>
              <option value="rescheduled">Rescheduled</option>
              <option value="cancelled">Cancelled</option>
            </select>
          </details>
          <details open>
            <summary>Filter by doctor</summary>
            <select aria-label="Doctor" value={doctor} onChange={(e) => setDoctor(e.target.value)}>
              <option value="">All doctors</option>
              {data.professionals.map((p) => (
                <option key={p.id} value={p.id}>{doctorName(p.id)}</option>
              ))}
            </select>
          </details>
        </aside>

        <section>
          <div className="row between">
            <div className="row">
              <button onClick={() => setDate(new Date())}>Today</button>
              <button aria-label="Previous" onClick={() => setDate(step(date, view, -1))}>&lsaquo;</button>
              <button aria-label="Next" onClick={() => setDate(step(date, view, 1))}>&rsaquo;</button>
              <strong>{view === "day" ? date.toDateString() : monthName(date)}</strong>
            </div>
            <select aria-label="View" value={view} onChange={(e) => setView(e.target.value as View)}>
              <option value="month">Monthly</option>
              <option value="week">Weekly</option>
              <option value="day">Daily</option>
            </select>
          </div>

          <div className={`grid ${view}`}>
            {view !== "day" && WEEKDAYS.map((d) => <div key={d} className="weekday">{d}</div>)}
            {days.map((d) => {
              const items = byDay.get(dayKey(d)) ?? [];
              const limit = view === "month" ? 2 : items.length;
              return (
                <div key={dayKey(d)}
                  className={`cell ${view === "month" && d.getMonth() !== date.getMonth() ? "faded" : ""}`}>
                  <span className={dayKey(d) === today ? "number today" : "number"}>{d.getDate()}</span>
                  {items.slice(0, limit).map((a) => (
                    <button key={a.id} className={`chip tone${a.professional_id % 5} ${a.status}`}
                      onClick={() => { change.reset(); setOpenId(a.id); }}>
                      <span>{patientName(a.patient_id)}</span>
                      <small>{clock(a.start_time)}</small>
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
      </div>

      {open && (
        <Details key={open.id} item={open} patient={patientName(open.patient_id)}
          email={data.patients.find((p) => p.patient_id === open.patient_id)?.email}
          doctor={doctorName(open.professional_id)} error={change.error?.message}
          busy={change.isPending} onClose={() => setOpenId(null)}
          onChange={(body) => change.mutate({
            path: `/admin/appointments/${open.id}`, method: "PATCH", body,
          })} />
      )}
      {adding && (
        <AddForm doctors={data.professionals.map((p) => ({ id: p.id, name: doctorName(p.id) }))}
          patients={data.patients} error={change.error?.message} busy={change.isPending}
          onClose={() => setAdding(false)}
          onSave={(body) => change.mutate({ path: "/admin/appointments", method: "POST", body })} />
      )}
    </>
  );
}

function Details(props: {
  item: Appointment;
  patient: string;
  email?: string;
  doctor: string;
  error?: string;
  busy: boolean;
  onClose: () => void;
  onChange: (body: unknown) => void;
}) {
  const { item } = props;
  const [time, setTime] = useState("");
  const start = new Date(item.start_time);

  return (
    <div className="overlay" onClick={props.onClose}>
      <div className="popup" role="dialog" aria-modal="true" aria-label="Appointment details"
        onClick={(e) => e.stopPropagation()}>
        <div className="row between">
          <strong>Appointment #{item.id}</strong>
          <button onClick={props.onClose}>Close</button>
        </div>
        <div className="row box">
          <div className="avatar">{props.patient.slice(0, 1)}</div>
          <div>
            <strong>{props.patient}</strong>
            <div className="muted">Patient {item.patient_id} - {props.email ?? "no account"}</div>
          </div>
        </div>
        <div className="row box">
          <strong>{start.toLocaleDateString("en-IN", { month: "short", day: "numeric" })}</strong>
          <div>
            <div>Doctor: <strong>{props.doctor}</strong></div>
            <div>Time: <strong>{clock(item.start_time)}</strong></div>
            <div>Status: <strong>{item.status}</strong></div>
          </div>
        </div>
        {item.status !== "cancelled" && (
          <div className="row">
            <input type="datetime-local" aria-label="New time" value={time}
              onChange={(e) => setTime(e.target.value)} />
            <button className="primary" disabled={!time || props.busy}
              onClick={() => props.onChange({
                action: "reschedule", start_time: new Date(time).toISOString(),
              })}>
              Reschedule
            </button>
            <button disabled={props.busy}
              onClick={() => window.confirm("Cancel this appointment?")
                && props.onChange({ action: "cancel" })}>
              Cancel appointment
            </button>
          </div>
        )}
        {props.error && <p className="error">{props.error}</p>}
      </div>
    </div>
  );
}

function AddForm(props: {
  doctors: { id: number; name: string }[];
  patients: Person[];
  error?: string;
  busy: boolean;
  onClose: () => void;
  onSave: (body: unknown) => void;
}) {
  const [doctor, setDoctor] = useState("");
  const [patient, setPatient] = useState("");
  const [time, setTime] = useState("");

  function submit(event: FormEvent) {
    event.preventDefault();
    props.onSave({
      professional_id: Number(doctor),
      patient_id: Number(patient),
      start_time: new Date(time).toISOString(),
    });
  }

  return (
    <div className="overlay">
      <form className="popup" role="dialog" aria-modal="true" aria-label="Add appointment" onSubmit={submit}>
        <div className="row between">
          <strong>Add appointment</strong>
          <button type="button" onClick={props.onClose}>Close</button>
        </div>
        <label>Doctor
          <select required value={doctor} onChange={(e) => setDoctor(e.target.value)}>
            <option value="">Choose</option>
            {props.doctors.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
          </select>
        </label>
        <label>Patient id (pick or type a number)
          <input type="number" required min={1} list="patient-options" value={patient}
            onChange={(e) => setPatient(e.target.value)} />
          <datalist id="patient-options">
            {props.patients.map((p) => (
              <option key={p.id} value={p.patient_id ?? ""}>{p.full_name ?? p.email}</option>
            ))}
          </datalist>
        </label>
        <label>Date and time
          <input type="datetime-local" required value={time} onChange={(e) => setTime(e.target.value)} />
        </label>
        {props.error && <p className="error">{props.error}</p>}
        <p><button className="primary" disabled={props.busy}>Save</button></p>
      </form>
    </div>
  );
}
