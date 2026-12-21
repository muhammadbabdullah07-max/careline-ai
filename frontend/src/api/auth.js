import { apiRequest, setToken } from "./client";

// US-02: log in, log out and fetch the current user.

export async function login(email, password) {
  const data = await apiRequest("/auth/login", { method: "POST", body: { email, password } });
  setToken(data.access_token);
  return data; // { access_token, dashboard, user: { role, clinic_id, ... } }
}

export async function logout() {
  try {
    await apiRequest("/auth/logout", { method: "POST" });
  } finally {
    setToken(null);
  }
}

export function getCurrentUser() {
  return apiRequest("/auth/me");
}
