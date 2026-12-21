import { useEffect, useState } from "react";
import LoginForm from "./components/LoginForm";
import ClinicProfile from "./components/ClinicProfile";
import { getCurrentUser, login, logout } from "./api/auth";
import { getToken } from "./api/client";

const ROLE_LABELS = {
  super_admin: "Super Admin",
  clinic_admin: "Clinic Admin",
  receptionist: "Receptionist",
  doctor: "Doctor",
};

export default function App() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(Boolean(getToken()));

  // Restore the session if a valid token is still in sessionStorage.
  useEffect(() => {
    if (!getToken()) return;
    getCurrentUser()
      .then(setUser)
      .catch(() => setUser(null))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p className="centered">Loading…</p>;

  if (!user) {
    return (
      <main className="centered">
        <LoginForm onLogin={login} onSuccess={(res) => setUser(res.user)} />
      </main>
    );
  }

  // Each role gets its own dashboard (US-02 AC 7). The dashboards themselves come in later stories.
  return (
    <main className="dashboard">
      <header>
        <strong>CareLine AI</strong> · {ROLE_LABELS[user.role]} dashboard
        {user.clinic_id && <span> · Clinic {user.clinic_id}</span>}
        <button
          onClick={async () => {
            await logout();
            setUser(null);
          }}
        >
          Log out
        </button>
      </header>
      <p>Signed in as {user.full_name || user.email}.</p>
      {user.clinic_id && (
        <div className="content">
          <ClinicProfile canEdit={user.role === "clinic_admin"} />
        </div>
      )}
    </main>
  );
}
