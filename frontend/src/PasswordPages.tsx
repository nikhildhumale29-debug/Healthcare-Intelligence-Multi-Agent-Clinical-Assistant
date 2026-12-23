import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router";
import { api } from "./api";

export function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");

  async function submit(event: FormEvent) {
    event.preventDefault();
    try {
      await api("/auth/forgot-password", { email });
      setMessage("If that account exists, a reset link has been sent.");
    } catch (e) {
      setMessage((e as Error).message);
    }
  }

  return (
    <form className="card login" onSubmit={submit}>
      <h1>Forgot password</h1>
      <label>
        Email
        <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
      </label>
      <p>{message}</p>
      <button>Send reset link</button>
      <p><Link to="/login">Back to login</Link></p>
    </form>
  );
}

export function ResetPassword() {
  const [token] = useState(() => new URLSearchParams(window.location.hash.slice(1)).get("token"));
  const [password, setPassword] = useState("");
  const [repeat, setRepeat] = useState("");
  const [message, setMessage] = useState("");
  const [done, setDone] = useState(false);

  // Remove the token from the address bar and browser history.
  useEffect(() => {
    window.history.replaceState(window.history.state, "", window.location.pathname);
  }, []);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (password.length < 12 || password !== repeat) {
      setMessage("Passwords must match and have 12 or more characters.");
      return;
    }
    try {
      await api("/auth/reset-password", { token, password });
      setDone(true);
      setMessage("Password changed.");
    } catch (e) {
      setMessage((e as Error).message);
    }
  }

  return (
    <form className="card login" onSubmit={submit}>
      <h1>New password</h1>
      {!token && <p className="error">Open the link from your email again.</p>}
      {token && !done && (
        <>
          <label>
            New password
            <input type="password" autoComplete="new-password" maxLength={128}
              value={password} onChange={(e) => setPassword(e.target.value)} />
          </label>
          <label>
            Repeat password
            <input type="password" autoComplete="new-password" maxLength={128}
              value={repeat} onChange={(e) => setRepeat(e.target.value)} />
          </label>
          <button>Save password</button>
        </>
      )}
      <p>{message}</p>
      <p><Link to="/login">Back to login</Link></p>
    </form>
  );
}
