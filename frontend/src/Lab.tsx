import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { api } from "./api";

type Found = { id: number; name: string | null; gender: string | null; birth_date: string | null };
type Report = { id: number; patient_id: number; test_name: string; report_date: string; has_pdf: boolean };

export function Lab() {
  const queryClient = useQueryClient();
  const [patient, setPatient] = useState<Found | null>(null);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const { data: reports } = useQuery({
    queryKey: ["lab-reports"],
    queryFn: () => api<Report[]>("/lab/reports"),
  });

  async function find(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");
    setPatient(null);
    const id = new FormData(event.currentTarget).get("patient_id");
    try {
      setPatient(await api<Found>(`/lab/patients/${id}`));
    } catch (e) {
      setMessage((e as Error).message);
    }
  }

  async function add(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const body = new FormData(form);
    body.set("patient_id", String(patient!.id));
    const file = body.get("pdf") as File;
    if (!file.size) body.delete("pdf");
    setBusy(true);
    setMessage("");
    try {
      // A file upload is sent as form data, not JSON.
      const response = await fetch("/api/v1/lab/reports", { method: "POST", body });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(typeof data.detail === "string" ? data.detail : "Could not save");
      }
      form.reset();
      setMessage("Report saved.");
      queryClient.invalidateQueries({ queryKey: ["lab-reports"] });
    } catch (e) {
      setMessage((e as Error).message);
    }
    setBusy(false);
  }

  return (
    <>
      <section className="card">
        <h2>Add a test report</h2>
        <form className="row" onSubmit={find}>
          <input name="patient_id" type="number" min={1} required
            placeholder="Patient id" aria-label="Patient id" onChange={() => setPatient(null)} />
          <button>Find patient</button>
        </form>
        {patient && (
          <form key={patient.id} onSubmit={add}>
            <p className="box">
              <strong>{patient.name ?? `Patient ${patient.id}`}</strong> (id {patient.id}),{" "}
              {patient.gender ?? "-"}, born {patient.birth_date ?? "-"}
            </p>
            <label>Test name<input name="test_name" required minLength={2} maxLength={160} /></label>
            <label>Result<input name="result" required maxLength={4000} /></label>
            <label>Report date<input name="report_date" type="date" required /></label>
            <label>PDF report (optional, up to 5 MB)
              <input name="pdf" type="file" accept="application/pdf" />
            </label>
            <p><button className="primary" disabled={busy}>Save report</button></p>
          </form>
        )}
        {message && <p>{message}</p>}
      </section>

      <section className="card">
        <h2>Reports you added</h2>
        <table>
          <thead><tr><th>Date</th><th>Patient id</th><th>Test</th><th>PDF</th></tr></thead>
          <tbody>
            {reports?.map((r) => (
              <tr key={r.id}>
                <td>{r.report_date}</td>
                <td>{r.patient_id}</td>
                <td>{r.test_name}</td>
                <td>{r.has_pdf ? "Attached" : "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </>
  );
}
