import { apiRequest } from "./client";

// US-03: clinic profile API. Every call is scoped to the logged-in user's clinic by the backend.

export const getProfile = () => apiRequest("/clinics/me/profile");
export const saveProfile = (profile) => apiRequest("/clinics/me/profile", { method: "PUT", body: profile });
export const addDoctor = (doctor) => apiRequest("/clinics/me/doctors", { method: "POST", body: doctor });
export const removeDoctor = (id) => apiRequest(`/clinics/me/doctors/${id}`, { method: "DELETE" });
