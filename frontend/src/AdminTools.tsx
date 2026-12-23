import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Link } from "react-router";
import { api } from "./api";

export function AddDoctorCard() {
  const queryClient = useQueryClient();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const add = useMutation({
    mutationFn: () => api<unknown>("/admin/professionals", { email, full_name: name }),
    onSuccess: () => {
      setName("");
      setEmail("");
      queryClient.invalidateQueries({ queryKey: ["admin"] });
    },
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    add.mutate();
  }

  return (
    <section className="card">
      <h2>Add a doctor</h2>
      <form className="row" onSubmit={submit}>
        <input required minLength={2} maxLength={120} placeholder="Full name" aria-label="Full name"
          value={name} onChange={(e) => setName(e.target.value)} />
        <input required type="email" placeholder="Email" aria-label="Email"
          value={email} onChange={(e) => setEmail(e.target.value)} />
        <button disabled={add.isPending}>Add and send link</button>
      </form>
      {add.isSuccess && <p>Added. A one-time password link was emailed.</p>}
      {add.error && <p className="error">{add.error.message}</p>}
    </section>
  );
}

export function SenderCard() {
  const queryClient = useQueryClient();
  const { data } = useQuery({
    queryKey: ["sender"],
    queryFn: () => api<{ selected: string; choices: string[] }>("/admin/sender"),
  });
  const choose = useMutation({
    mutationFn: (sender: string) => api<unknown>("/admin/sender", { sender }, "PUT"),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["sender"] }),
  });

  if (!data) return null;

  return (
    <section className="card">
      <h2>Send patient emails from</h2>
      <div className="row">
        {data.choices.map((email) => (
          <button key={email} aria-pressed={email === data.selected}
            onClick={() => choose.mutate(email)}>
            {email}
          </button>
        ))}
      </div>
      {choose.error && <p className="error">{choose.error.message}</p>}
    </section>
  );
}

export function EmergencyCard() {
  const queryClient = useQueryClient();
  const [key, setKey] = useState("");
  const [reason, setReason] = useState("");
  const { data } = useQuery({
    queryKey: ["emergency"],
    queryFn: () => api<{ seconds_left: number }>("/admin/emergency"),
    refetchInterval: 30000,
  });
  const refresh = () => queryClient.invalidateQueries({ queryKey: ["emergency"] });
  const start = useMutation({
    mutationFn: () => api<unknown>("/admin/emergency", { key, reason }),
    onSuccess: () => { setKey(""); setReason(""); refresh(); },
  });
  const stop = useMutation({
    mutationFn: () => api<unknown>("/admin/emergency", undefined, "DELETE"),
    onSuccess: () => {
      // Forget any records that were loaded during the emergency.
      queryClient.removeQueries({ queryKey: ["patients"] });
      queryClient.removeQueries({ queryKey: ["record"] });
      refresh();
    },
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    start.mutate();
  }

  return (
    <section className="card">
      <h2>Emergency record access</h2>
      {data && data.seconds_left > 0 ? (
        <div className="row">
          <span>Active for about {Math.ceil(data.seconds_left / 60)} more minutes. All views are logged.</span>
          <Link to="/admin/patients">View patient records</Link>
          <button onClick={() => stop.mutate()}>Stop now</button>
        </div>
      ) : (
        <form className="row" onSubmit={submit}>
          <input type="password" required autoComplete="off" placeholder="Emergency key"
            aria-label="Emergency key" value={key} onChange={(e) => setKey(e.target.value)} />
          <input required minLength={10} maxLength={200} placeholder="Reason (10+ characters)"
            aria-label="Reason" value={reason} onChange={(e) => setReason(e.target.value)} />
          <button disabled={start.isPending}>Open for 15 minutes</button>
        </form>
      )}
      {start.error && <p className="error">{start.error.message}</p>}
    </section>
  );
}
