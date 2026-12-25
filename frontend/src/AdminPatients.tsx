import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { AddPatientCard } from "./AddPatientCard";
import { api } from "./api";

type AdminPatient = {
  id: number;
  display_name: string | null;
  gender: string | null;
  birth_date: string | null;
  phone: string | null;
  email: string | null;
  address: string | null;
  has_login: boolean;
};

/** Patient contact details for admins. Medical records stay behind emergency access. */
export function AdminPatients() {
  const [filter, setFilter] = useState("");
  const queryClient = useQueryClient();
  const savePhone = useMutation({
    mutationFn: (c: { id: number; phone: string | null }) =>
      api<void>(`/admin/patients/${c.id}/phone`, { phone: c.phone }, "PUT"),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin-patients"] }),
  });
  const { data, error } = useQuery({
    queryKey: ["admin-patients"],
    queryFn: () => api<AdminPatient[]>("/admin/patients"),
  });

  if (error) return <p className="error">{error.message}</p>;
  if (!data) return <p>Loading...</p>;

  const q = filter.trim().toLowerCase();
  const rows = q
    ? data.filter((p) =>
        [p.display_name, p.email, p.phone, String(p.id)].some(
          (value) => value?.toLowerCase().includes(q),
        ),
      )
    : data;

  function editPhone(p: AdminPatient) {
    const phone = window.prompt("Mobile number with country code, like +919876543210", p.phone ?? "");
    // Cancel or an empty box changes nothing; use Remove to delete a number.
    if (phone?.trim()) savePhone.mutate({ id: p.id, phone });
  }

  function removePhone(p: AdminPatient) {
    if (window.confirm(`Remove the phone number of ${p.display_name ?? `patient ${p.id}`}?`)) {
      savePhone.mutate({ id: p.id, phone: null });
    }
  }

  return (
    <>
      <AddPatientCard />

      <section className="card">
        <h2>Patient records</h2>
        <input
          placeholder="Search by name, email, phone or id"
          aria-label="Search patients"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        />
        {savePhone.error && <p className="error">{savePhone.error.message}</p>}
        <table>
          <thead>
            <tr>
              <th>ID</th><th>Name</th><th>Gender</th><th>Birth date</th>
              <th>Phone</th><th>Email</th><th>Address</th><th>Login</th>
            </tr>
          </thead>
          <tbody>
            {rows.slice(0, 100).map((p) => (
              <tr key={p.id}>
                <td>{p.id}</td>
                <td>{p.display_name ?? "(no name)"}</td>
                <td>{p.gender ?? "-"}</td>
                <td>{p.birth_date ?? "-"}</td>
                <td>
                  {p.phone ?? "-"}{" "}
                  <button disabled={savePhone.isPending} onClick={() => editPhone(p)}>
                    {p.phone ? "Edit" : "Add"}
                  </button>{" "}
                  {p.phone && (
                    <button disabled={savePhone.isPending} onClick={() => removePhone(p)}>
                      Remove
                    </button>
                  )}
                </td>
                <td>{p.email ?? "-"}</td>
                <td>{p.address ?? "-"}</td>
                <td>{p.has_login ? "Yes" : "No"}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {rows.length === 0 && <p className="muted">No patients match.</p>}
        {rows.length > 100 && (
          <p className="muted">Showing 100 of {rows.length}. Search to find others.</p>
        )}
      </section>
    </>
  );
}
