import { useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";
import { Link, Navigate, Outlet, Route, Routes, useNavigate, useParams } from "react-router";
import { Account } from "./Account";
import { Admin } from "./Admin";
import { api, homeFor, useMe, type User } from "./api";
import { Availability } from "./Availability";
import { Login } from "./Login";
import { ForgotPassword, ResetPassword } from "./PasswordPages";
import { PatientList } from "./PatientList";
import { Record } from "./Record";
import { useTheme } from "./theme";

/** Screens only; the backend enforces the real access rules. */
function RoleGuard({ role }: { role: User["role"] }) {
  const { data: user, isPending } = useMe();
  const { patientId } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { toggle } = useTheme();

  if (isPending) return <p>Loading...</p>;
  if (!user) return <Navigate to="/login" replace />;
  const wrongPatient = role === "patient" && patientId !== String(user.patient_id);
  if (user.role !== role || wrongPatient) return <Navigate to={homeFor(user)} replace />;

  async function logout() {
    await api("/auth/logout", undefined, "POST");
    queryClient.clear();
    navigate("/login", { replace: true });
  }

  return (
    <>
      <header className="row">
        <a href={homeFor(user)}>Healthcare Assistant</a>
        <span className="muted">{user.email} ({user.role})</span>
        {user.role === "professional" && (
          <>
            <Link to="/professional">Patients</Link>
            <Link to="/professional/account">My account</Link>
          </>
        )}
        {user.role === "admin" && (
          <>
            <Link to="/admin">Dashboard</Link>
            <Link to="/admin/availability">Availability</Link>
          </>
        )}
        <button onClick={toggle}>Theme</button>
        <button onClick={logout}>Log out</button>
      </header>
      <main>
        <Outlet />
      </main>
    </>
  );
}

export function App() {
  const theme = useTheme((s) => s.theme);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/forgot-password" element={<ForgotPassword />} />
      <Route path="/reset-password" element={<ResetPassword />} />
      <Route path="/professional" element={<RoleGuard role="professional" />}>
        <Route index element={<PatientList />} />
        <Route path="patients/:patientId" element={<Record />} />
        <Route path="account" element={<Account />} />
      </Route>
      <Route path="/patient/:patientId" element={<RoleGuard role="patient" />}>
        <Route index element={<Record />} />
      </Route>
      <Route path="/admin" element={<RoleGuard role="admin" />}>
        <Route index element={<Admin />} />
        <Route path="availability" element={<Availability />} />
        {/* The backend refuses these unless emergency access is active. */}
        <Route path="patients" element={<PatientList />} />
        <Route path="patients/:patientId" element={<Record />} />
      </Route>
      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  );
}
