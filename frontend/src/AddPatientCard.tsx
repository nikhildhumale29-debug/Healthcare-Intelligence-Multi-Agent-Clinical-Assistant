import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { api } from "./api";

type Created = { id: number; login_created: boolean };

const empty = {
  full_name: "",
  gender: "",
  birth_date: "",
  phone: "",
  email: "",
  address: "",
  create_login: false,
};

export function AddPatientCard() {
  const queryClient = useQueryClient();
  const [form, setForm] = useState(empty);
  const [done, setDone] = useState<string | null>(null);

  const add = useMutation({
    mutationFn: (body: unknown) => api<Created>("/admin/patients", body, "POST"),
    onSuccess: (result) => {
      setDone(
        result.login_created
          ? `Patient ${result.id} added. A set-password link was emailed.`
          : `Patient ${result.id} added.`,
      );
      setForm(empty);
      queryClient.invalidateQueries({ queryKey: ["admin"] });
      queryClient.invalidateQueries({ queryKey: ["admin-patients"] });
    },
  });

  const set = (key: keyof typeof empty, value: string | boolean) =>
    setForm({ ...form, [key]: value });

  function submit(event: FormEvent) {
    event.preventDefault();
    setDone(null);
    // Send only the fields that were filled in.
    const body: Record<string, unknown> = { full_name: form.full_name.trim() };
    if (form.gender) body.gender = form.gender;
    if (form.birth_date) body.birth_date = form.birth_date;
    if (form.phone.trim()) body.phone = form.phone.trim();
    if (form.email.trim()) body.email = form.email.trim();
    if (form.address.trim()) body.address = form.address.trim();
    body.create_login = form.create_login;
    add.mutate(body);
  }

  return (
    <section className="card">
      <h2>Add patient</h2>
      <form onSubmit={submit}>
        <div className="row">
          <input required minLength={2} maxLength={120} placeholder="Full name *"
            aria-label="Full name" value={form.full_name}
            onChange={(e) => set("full_name", e.target.value)} />
          <select aria-label="Gender" value={form.gender}
            onChange={(e) => set("gender", e.target.value)}>
            <option value="">Gender</option>
            <option value="female">Female</option>
            <option value="male">Male</option>
            <option value="other">Other</option>
            <option value="unknown">Unknown</option>
          </select>
          <input type="date" aria-label="Birth date" value={form.birth_date}
            onChange={(e) => set("birth_date", e.target.value)} />
        </div>
        <div className="row">
          <input type="tel" placeholder="Phone number" aria-label="Phone number"
            value={form.phone} onChange={(e) => set("phone", e.target.value)} />
          <input type="email" placeholder="Email" aria-label="Email" value={form.email}
            onChange={(e) => set("email", e.target.value)} />
        </div>
        <div className="row">
          <input placeholder="Address" aria-label="Address" value={form.address}
            onChange={(e) => set("address", e.target.value)} />
        </div>
        <label>
          <input type="checkbox" checked={form.create_login}
            onChange={(e) => set("create_login", e.target.checked)} />{" "}
          Create a login and email a set-password link (needs an email)
        </label>
        <div className="row">
          <button disabled={add.isPending}>Add patient</button>
        </div>
      </form>
      {done && <p>{done}</p>}
      {add.error && <p className="error">{add.error.message}</p>}
    </section>
  );
}
