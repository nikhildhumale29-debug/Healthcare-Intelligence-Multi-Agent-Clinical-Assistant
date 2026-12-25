import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { AddDoctorCard, EmergencyCard, SenderCard } from "./AdminTools";
import { api } from "./api";

type Person = {
  id: number;
  full_name: string | null;
  email: string;
  patient_id: number | null;
  available: boolean;
  upcoming: number;
};

type Appointment = {
  id: number;
  professional_id: number;
  patient_id: number;
  start_time: string;
  status: string;
};

type Dashboard = {
  counts: Record<string, number>;
  professionals: Person[];
  removed: Person[];
  patient_names: Record<string, string | null>;
  patients: Person[];
  appointments: Appointment[];
  log: {
    id: number;
    appointment_id: number;
    action: string;
    old_time: string | null;
    new_time: string;
    changed_by: number;
    changed_at: string;
  }[];
};

type Change = { path: string; body: unknown; method: string };

const when = (value: string | null) => (value ? new Date(value).toLocaleString() : "-");
const nameOf = (p?: Person) => (p ? `${p.full_name ?? "(no name)"} - ${p.email}` : "-");

export function Admin() {
  const queryClient = useQueryClient();
  const [professional, setProfessional] = useState("");
  const [patient, setPatient] = useState("");
  const [time, setTime] = useState("");
  const [newTimes, setNewTimes] = useState<Record<number, string>>({});
  const { data, error } = useQuery({
    queryKey: ["admin"],
    queryFn: () => api<Dashboard>("/admin/dashboard"),
  });
  const change = useMutation({
    mutationFn: (c: Change) => api<unknown>(c.path, c.body, c.method),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin"] }),
  });

  if (error) return <p className="error">{error.message}</p>;
  if (!data) return <p>Loading...</p>;

  // Old appointments still show the name of a doctor who has left.
  const professionalById = (id: number) =>
    [...data.professionals, ...data.removed].find((p) => p.id === id);
  const patientById = (id: number) => data.patients.find((p) => p.patient_id === id);

  const updateUser = (id: number, body: unknown) =>
    change.mutate({ path: `/admin/users/${id}`, body, method: "PUT" });

  function editName(person: Person) {
    const full_name = window.prompt("Full name", person.full_name ?? "");
    if (full_name !== null) updateUser(person.id, { full_name });
  }

  function editEmail(person: Person) {
    const email = window.prompt("New email (a password link is sent to it)", person.email);
    if (email !== null) {
      change.mutate({ path: `/admin/professionals/${person.id}/email`, body: { email }, method: "PUT" });
    }
  }

  function removeDoctor(person: Person) {
    const message =
      `Remove ${nameOf(person)}? They can no longer log in. ` +
      `Upcoming appointments that will be cancelled: ${person.upcoming}.`;
    if (window.confirm(message)) {
      change.mutate({ path: `/admin/professionals/${person.id}`, body: undefined, method: "DELETE" });
    }
  }

  function book(event: FormEvent) {
    event.preventDefault();
    change.mutate({
      path: "/admin/appointments",
      method: "POST",
      body: {
        professional_id: Number(professional),
        patient_id: Number(patient),
        start_time: new Date(time).toISOString(),
      },
    });
  }

  return (
    <>
      <section className="card">
        <h2>Overview</h2>
        <p>
          Professionals: {data.counts.professionals} (available: {data.counts.available}).
          Upcoming appointments: {data.counts.upcoming_appointments}.
          Patients with appointments: {data.counts.patients_with_appointments}.
        </p>
        {change.error && <p className="error">{change.error.message}</p>}
      </section>

      <AddDoctorCard />
      <SenderCard />
      <EmergencyCard />

      <section className="card">
        <h2>Professionals</h2>
        <table>
          <thead><tr><th>Name and email</th><th>Upcoming</th><th>Availability</th><th></th></tr></thead>
          <tbody>
            {data.professionals.map((p) => (
              <tr key={p.id}>
                <td>{nameOf(p)}</td>
                <td>{p.upcoming}</td>
                <td>
                  <button onClick={() => updateUser(p.id, { available: !p.available })}>
                    {p.available ? "Available" : "Not available"}
                  </button>
                </td>
                <td>
                  <button onClick={() => editName(p)}>Edit name</button>{" "}
                  <button onClick={() => editEmail(p)}>Change email</button>{" "}
                  <button disabled={change.isPending} onClick={() => removeDoctor(p)}>Remove</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      {data.removed.length > 0 && (
        <section className="card">
          <h2>Doctors who left</h2>
          <table>
            <thead><tr><th>Name and email</th><th></th></tr></thead>
            <tbody>
              {data.removed.map((p) => (
                <tr key={p.id}>
                  <td>{nameOf(p)}</td>
                  <td>
                    <button disabled={change.isPending}
                      onClick={() => change.mutate({
                        path: `/admin/professionals/${p.id}/restore`,
                        body: undefined,
                        method: "POST",
                      })}>
                      Restore
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}

      <section className="card">
        <h2>Patient accounts</h2>
        <table>
          <thead><tr><th>Patient id</th><th>Name and email</th><th></th></tr></thead>
          <tbody>
            {data.patients.map((p) => (
              <tr key={p.id}>
                <td>{p.patient_id}</td>
                <td>{nameOf(p)}</td>
                <td><button onClick={() => editName(p)}>Edit name</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="card">
        <h2>Appointments</h2>
        <form className="row" onSubmit={book}>
          <select required value={professional} onChange={(e) => setProfessional(e.target.value)}
            aria-label="Professional">
            <option value="">Professional</option>
            {data.professionals.filter((p) => p.available).map((p) => (
              <option key={p.id} value={p.id}>{nameOf(p)}</option>
            ))}
          </select>
          <input required type="number" min={1} placeholder="Patient id" aria-label="Patient id"
            value={patient} onChange={(e) => setPatient(e.target.value)} />
          <input required type="datetime-local" aria-label="Time"
            value={time} onChange={(e) => setTime(e.target.value)} />
          <button disabled={change.isPending}>Book</button>
        </form>
        <table>
          <thead><tr><th>Professional</th><th>Patient</th><th>Time</th><th>Status</th><th>Change</th></tr></thead>
          <tbody>
            {data.appointments.map((a) => (
              <tr key={a.id}>
                <td>{nameOf(professionalById(a.professional_id))}</td>
                <td>
                  {a.patient_id}: {data.patient_names[a.patient_id] ?? "(no name)"}
                  <div className="muted">{patientById(a.patient_id)?.email ?? "no account"}</div>
                </td>
                <td>{when(a.start_time)}</td>
                <td>{a.status}</td>
                <td>
                  {a.status !== "cancelled" && (
                    <div className="row">
                      <input type="datetime-local" aria-label="New time" value={newTimes[a.id] ?? ""}
                        onChange={(e) => setNewTimes({ ...newTimes, [a.id]: e.target.value })} />
                      <button disabled={!newTimes[a.id] || change.isPending}
                        onClick={() => change.mutate({
                          path: `/admin/appointments/${a.id}`,
                          method: "PATCH",
                          body: { action: "reschedule", start_time: new Date(newTimes[a.id]).toISOString() },
                        })}>
                        Reschedule
                      </button>
                      <button disabled={change.isPending}
                        onClick={() => window.confirm("Cancel this appointment?") && change.mutate({
                          path: `/admin/appointments/${a.id}`,
                          method: "PATCH",
                          body: { action: "cancel" },
                        })}>
                        Cancel
                      </button>
                    </div>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="card">
        <h2>Appointment log</h2>
        <table>
          <thead><tr><th>Changed at</th><th>Appointment</th><th>Action</th><th>Old time</th><th>New time</th><th>Admin id</th></tr></thead>
          <tbody>
            {data.log.map((e) => (
              <tr key={e.id}>
                <td>{when(e.changed_at)}</td>
                <td>{e.appointment_id}</td>
                <td>{e.action}</td>
                <td>{when(e.old_time)}</td>
                <td>{when(e.new_time)}</td>
                <td>{e.changed_by}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </>
  );
}
