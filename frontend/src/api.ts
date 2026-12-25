import { useQuery } from "@tanstack/react-query";

export type User = {
  email: string;
  role: "patient" | "professional" | "admin" | "pathology";
  patient_id: number | null;
};

export type Page<T> = { total: number; limit: number; offset: number; items: T[] };

export type Patient = {
  id: number;
  display_name: string | null;
  gender: string | null;
  birth_date: string | null;
};

export type Answer = {
  agent: string;
  answer: string;
  notice: string;
  sources: { number: number; content: string }[];
};

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export async function api<T>(path: string, body?: unknown, method?: string): Promise<T> {
  const response = await fetch(`/api/v1${path}`, {
    method: method ?? (body ? "POST" : "GET"),
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) {
    // An expired session sends the user back to the login page.
    if (response.status === 401 && !path.startsWith("/auth/")) {
      window.location.assign("/login");
    }
    const data = await response.json().catch(() => ({}));
    const detail = typeof data.detail === "string" ? data.detail : "Request failed";
    throw new ApiError(response.status, detail);
  }
  return response.status === 204 ? (undefined as T) : response.json();
}

/** The signed-in user, as verified by the backend. */
export function useMe() {
  return useQuery({ queryKey: ["me"], queryFn: () => api<User>("/auth/me"), retry: false });
}

export function homeFor(user: User): string {
  if (user.role === "professional") return "/professional";
  if (user.role === "patient") return `/patient/${user.patient_id}`;
  return user.role === "pathology" ? "/pathology" : "/admin";
}
