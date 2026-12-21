# Frontend

React clinic portal and doctor dashboard for CareLine AI (Vite + React 18).

## Run locally

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Requests to `/api/...` are forwarded to the backend on port 8000, so start the backend first.

## Tests

```bash
npm test
```

Jest + React Testing Library.

## Implemented stories

| Story | Component | Tests |
|---|---|---|
| US-02 Login | `src/components/LoginForm.jsx` | `src/__tests__/LoginForm.test.jsx` |
| US-03 Clinic profile | `src/components/ClinicProfile.jsx` | `src/__tests__/ClinicProfile.test.jsx` |
