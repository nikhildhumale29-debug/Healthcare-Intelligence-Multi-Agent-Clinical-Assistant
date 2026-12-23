import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { api } from "./api";

type Doctor = { id: number; name: string; start: string; end: string };
type Schedule = {
  today: string;
  available_today: number;
  days: { date: string; doctors: Doctor[] }[];
};
type Overview = {
  professionals: { id: number; full_name: string | null; email: string }[];
};

/** "14:00" becomes "2:00 PM". */
function clock(value: string): string {
  const [hour, minute] = value.split(":").map(Number);
  return `${hour % 12 || 12}:${String(minute).padStart(2, "0")} ${hour < 12 ? "AM" : "PM"}`;
}

function dayName(value: string): string {
  return new Date(`${value}T00:00:00`).toLocaleDateString("en-IN", {
    weekday: "short", day: "numeric", month: "short",
  });
}

export function Availability() {
  const queryClient = useQueryClient();
  const [doctor, setDoctor] = useState("");
  const [first, setFirst] = useState("");
  const [days, setDays] = useState("1");
  const [start, setStart] = useState("14:00");
  const [end, setEnd] = useState("20:00");

  const schedule = useQuery({
    queryKey: ["availability"],
    queryFn: () => api<Schedule>("/admin/availability"),
  });
  const overview = useQuery({
    queryKey: ["admin"],
    queryFn: () => api<Overview>("/admin/dashboard"),
  });
  const refresh = () => queryClient.invalidateQueries({ queryKey: ["availability"] });
  const save = useMutation({
    mutationFn: () => api<unknown>("/admin/availability", {
      professional_id: Number(doctor),
      first_day: first || schedule.data?.today,
      days: Number(days),
      start_time: start,
      end_time: end,
    }, "PUT"),
    onSuccess: refresh,
  });
  const remove = useMutation({
    mutationFn: (path: string) => api<unknown>(path, undefined, "DELETE"),
    onSuccess: refresh,
  });

  if (schedule.error) return <p className="error">{schedule.error.message}</p>;
  if (!schedule.data) return <p>Loading...</p>;
  const { data } = schedule;
  const error = save.error ?? remove.error;

  function submit(event: FormEvent) {
    event.preventDefault();
    save.mutate();
  }

  return (
    <>
      <section className="card">
        <h2>Doctors available today: {data.available_today}</h2>
        {data.days[0].doctors.map((d) => (
          <p key={d.id}>{d.name} is available from {clock(d.start)} to {clock(d.end)}</p>
        ))}
      </section>

      <section className="card">
        <h2>Set working hours</h2>
        <form className="row" onSubmit={submit}>
          <select required aria-label="Doctor" value={doctor} onChange={(e) => setDoctor(e.target.value)}>
            <option value="">Doctor</option>
            {overview.data?.professionals.map((p) => (
              <option key={p.id} value={p.id}>{p.full_name ?? p.email}</option>
            ))}
          </select>
          <label>From date
            <input type="date" required min={data.today} value={first || data.today}
              onChange={(e) => setFirst(e.target.value)} />
          </label>
          <label>Number of days
            <input type="number" required min={1} max={11} value={days}
              onChange={(e) => setDays(e.target.value)} />
          </label>
          <label>Start
            <input type="time" required value={start} onChange={(e) => setStart(e.target.value)} />
          </label>
          <label>End
            <input type="time" required value={end} onChange={(e) => setEnd(e.target.value)} />
          </label>
          <button disabled={save.isPending}>Save hours</button>
        </form>
        {error && <p className="error">{error.message}</p>}
      </section>

      <section className="card">
        <h2>Today and the next 10 days</h2>
        <table>
          <thead><tr><th>Date</th><th>Doctors</th><th>Available hours</th></tr></thead>
          <tbody>
            {data.days.map((day) => (
              <tr key={day.date}>
                <td>{dayName(day.date)}</td>
                <td>{day.doctors.length}</td>
                <td>
                  {day.doctors.length === 0 && "No hours entered"}
                  {day.doctors.map((d) => (
                    <div key={d.id} className="row">
                      <span>{d.name}: {clock(d.start)} to {clock(d.end)}</span>
                      <button onClick={() => remove.mutate(`/admin/availability/${d.id}/${day.date}`)}>
                        Remove
                      </button>
                    </div>
                  ))}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </>
  );
}
