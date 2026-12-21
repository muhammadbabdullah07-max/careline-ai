# Backend

FastAPI services and AI agents for CareLine AI (Python 3.11+, MongoDB).

## Run locally

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp env.example .env        # then edit .env (MongoDB URI, a long random JWT_SECRET)
python -m scripts.create_user admin@clinica.pk "Clinic A Admin" clinic_admin clinic-a
uvicorn app.main:app --reload
```

API docs open at http://localhost:8000/docs

## Tests

```bash
pytest
```

Tests use an in-memory MongoDB (mongomock), so no database is needed to run them.

## Implemented stories

| Story | Endpoints | Tests |
|---|---|---|
| US-02 Secure login and logout with roles | `POST /auth/login`, `POST /auth/logout`, `GET /auth/me` | `tests/test_security.py`, `tests/test_auth.py` |
| US-03 Configure clinic profile | `GET/PUT /clinics/me/profile`, `POST /clinics/me/doctors`, `PUT/DELETE /clinics/me/doctors/{id}` | `tests/test_clinic_profile.py` |

US-02 rules (SRS Table 18): bcrypt password hashing, 60-minute JWT tokens, "Invalid credentials" for a wrong email or password, account locked for 15 minutes after 5 failed attempts, and a role-specific dashboard path returned on login.

US-03 rules: only the clinic admin can edit; receptionists and doctors can read; every query is scoped to the clinic in the user's token; a doctor's specialty must be one the clinic offers; slot length is 10/15/20/30/45/60 minutes; 0–10 emergency slots per day.
