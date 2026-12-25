import type { ReactNode } from "react";
import { NavLink } from "react-router";
import type { User } from "./api";

const ICONS = {
  dashboard: "M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z",
  calendar: "M4 6h16v14H4zM4 10h16M8 3v5M16 3v5",
  clock: "M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16zM12 8v4l3 2",
  people: "M9 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM3 20c0-3 3-5 6-5s6 2 6 5M17 8v6M14 11h6",
  account: "M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21c0-4 4-6 8-6s8 2 8 6",
  theme: "M20 14A8 8 0 0 1 10 4a8 8 0 1 0 10 10z",
  logout: "M10 4H4v16h6M9 12h11M16 8l4 4-4 4",
};

function Icon({ name }: { name: keyof typeof ICONS }) {
  return (
    <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor"
      strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={ICONS[name]} />
    </svg>
  );
}

function links(user: User): { to: string; label: string; icon: keyof typeof ICONS }[] {
  if (user.role === "admin") {
    return [
      { to: "/admin", label: "Dashboard", icon: "dashboard" },
      { to: "/admin/calendar", label: "Appointments", icon: "calendar" },
      { to: "/admin/availability", label: "Availability", icon: "clock" },
      { to: "/admin/patients", label: "Patients", icon: "people" },
    ];
  }
  if (user.role === "professional") {
    return [
      { to: "/professional", label: "Patients", icon: "people" },
      { to: "/professional/calendar", label: "My calendar", icon: "calendar" },
      { to: "/professional/account", label: "My account", icon: "account" },
    ];
  }
  if (user.role === "pathology") {
    return [{ to: "/pathology", label: "Lab reports", icon: "dashboard" }];
  }
  return [{ to: `/patient/${user.patient_id}`, label: "My record", icon: "account" }];
}

type Props = { user: User; onTheme: () => void; onLogout: () => void; children: ReactNode };

export function Shell({ user, onTheme, onLogout, children }: Props) {
  return (
    <div className="shell">
      <nav className="sidebar" aria-label="Main">
        <div className="logo" aria-hidden="true">+</div>
        {links(user).map((l) => (
          <NavLink key={l.to} to={l.to} end title={l.label}>
            <Icon name={l.icon} />
            <span>{l.label}</span>
          </NavLink>
        ))}
        <div className="spacer" />
        <button title="Theme" onClick={onTheme}>
          <Icon name="theme" /><span>Theme</span>
        </button>
        <button title="Log out" onClick={onLogout}>
          <Icon name="logout" /><span>Log out</span>
        </button>
      </nav>
      <div className="content">
        <header className="topbar">
          <strong>Healthcare Assistant</strong>
          <span className="muted">{user.email} ({user.role})</span>
        </header>
        <main>{children}</main>
      </div>
    </div>
  );
}
