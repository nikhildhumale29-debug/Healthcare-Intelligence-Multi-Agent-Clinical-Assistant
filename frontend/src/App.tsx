import { useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";
import { Navigate, Outlet, Route, Routes, useNavigate, useParams } from "react-router";
import { Account } from "./Account";
import { Admin } from "./Admin";
import { AdminPatients } from "./AdminPatients";
import { api, homeFor, useMe, type User } from "./api";
import { Availability } from "./Availability";
import { Calendar } from "./Calendar";
import { Lab } from "./Lab";
import { Login } from "./Login";
import { MyCalendar } from "./MyCalendar";
import { ForgotPassword, ResetPassword } from "./PasswordPages";
import { PatientList } from "./PatientList";
import { Record } from "./Record";
import { Shell } from "./Shell";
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
    <Shell user={user} onTheme={toggle} onLogout={logout}>
      <Outlet />
    </Shell>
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
        <Route path="calendar" element={<MyCalendar />} />
      </Route>
      <Route path="/patient/:patientId" element={<RoleGuard role="patient" />}>
        <Route index element={<Record />} />
      </Route>
      <Route path="/pathology" element={<RoleGuard role="pathology" />}>
        <Route index element={<Lab />} />
      </Route>
      <Route path="/admin" element={<RoleGuard role="admin" />}>
        <Route index element={<Admin />} />
        <Route path="availability" element={<Availability />} />
        <Route path="calendar" element={<Calendar />} />
        {/* The backend refuses record access unless emergency access is active. */}
        <Route path="patients" element={<AdminPatients />} />
        <Route path="patients/:patientId" element={<Record />} />
      </Route>
      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  );
}
