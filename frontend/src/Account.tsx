import { useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router";
import { api } from "./api";

export function Account() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [email, setEmail] = useState("");
  const [current, setCurrent] = useState("");
  const [password, setPassword] = useState("");
  const [repeat, setRepeat] = useState("");
  const [error, setError] = useState("");

  async function save(path: string, body: object) {
    setError("");
    try {
      await api(path, body, "PUT");
      // The backend ends every session after a change.
      queryClient.clear();
      window.alert("Saved. Please log in again.");
      navigate("/login", { replace: true });
    } catch (e) {
      setError((e as Error).message);
    }
  }

  function changeEmail(event: FormEvent) {
    event.preventDefault();
    save("/account/email", { current_password: current, email });
  }

  function changePassword(event: FormEvent) {
    event.preventDefault();
    if (password !== repeat) {
      setError("The new passwords do not match.");
      return;
    }
    save("/account/password", { current_password: current, new_password: password });
  }

  return (
    <section className="card login">
      <h2>My account</h2>
      <label>
        Current password (needed for any change)
        <input type="password" autoComplete="current-password" value={current}
          onChange={(e) => setCurrent(e.target.value)} />
      </label>
      <p className="error">{error}</p>

      <form onSubmit={changeEmail}>
        <h3>Change email</h3>
        <label>
          New email
          <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        <p><button disabled={!current}>Save email</button></p>
      </form>

      <form onSubmit={changePassword}>
        <h3>Change password</h3>
        <label>
          New password (12+ characters)
          <input type="password" autoComplete="new-password" required minLength={12} maxLength={128}
            value={password} onChange={(e) => setPassword(e.target.value)} />
        </label>
        <label>
          Repeat new password
          <input type="password" autoComplete="new-password" required value={repeat}
            onChange={(e) => setRepeat(e.target.value)} />
        </label>
        <p><button disabled={!current}>Save password</button></p>
      </form>
    </section>
  );
}
