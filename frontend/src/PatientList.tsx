import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router";
import { api, type Page, type Patient } from "./api";
import { Pager } from "./Pager";

export function PatientList() {
  const [offset, setOffset] = useState(0);
  const { data, error } = useQuery({
    queryKey: ["patients", offset],
    queryFn: () => api<Page<Patient>>(`/patients?limit=20&offset=${offset}`),
  });

  if (error) return <p className="error">{error.message}</p>;
  if (!data) return <p>Loading...</p>;

  return (
    <section className="card">
      <h2>Patients</h2>
      <table>
        <thead>
          <tr><th>Patient</th><th>Gender</th><th>Birth date</th></tr>
        </thead>
        <tbody>
          {data.items.map((p) => (
            <tr key={p.id}>
              <td><Link to={`/professional/patients/${p.id}`}>Patient {p.id}</Link></td>
              <td>{p.gender ?? "-"}</td>
              <td>{p.birth_date ?? "-"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <Pager page={data} onChange={setOffset} />
    </section>
  );
}
