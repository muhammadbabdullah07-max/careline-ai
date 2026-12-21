import { useState } from "react";

// US-02 login form. Acceptance criteria: SRS Table 18.
//   1) Email and Password fields with the given placeholders and rules
//   2) Eye icon shows/hides the password
//   3-4) Validate on "Login"; empty fields show "[Field Name] is required"
//   5) Wrong email or password shows "Invalid credentials. Please enter valid credentials."
//   6) A locked account shows the lock message returned by the server

export const INVALID_CREDENTIALS = "Invalid credentials. Please enter valid credentials.";
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const PASSWORD_POLICY = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9]).{8,20}$/;

export function validate(email, password) {
  const errors = {};
  if (!email.trim()) errors.email = "Email is required";
  else if (!EMAIL_PATTERN.test(email.trim())) errors.email = "Please enter a valid email (yourname@mail.com)";

  if (!password) errors.password = "Password is required";
  else if (!PASSWORD_POLICY.test(password))
    errors.password =
      "Password must be 8–20 characters with an uppercase letter, a lowercase letter, a digit and a special character";
  return errors;
}

export default function LoginForm({ onLogin, onSuccess }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setFormError("");
    const found = validate(email, password);
    setErrors(found);
    if (Object.keys(found).length > 0) return;

    setSubmitting(true);
    try {
      const result = await onLogin(email.trim(), password);
      onSuccess?.(result);
    } catch (err) {
      if (err.status === 423) setFormError(err.message); // account locked
      else if (err.status === 401 || err.status === 422) setFormError(INVALID_CREDENTIALS);
      else setFormError("Could not reach the server. Please try again.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form className="login-form" onSubmit={handleSubmit} noValidate aria-label="Login">
      <h1>CareLine AI</h1>
      <p className="subtitle">Clinic portal sign-in</p>

      <label htmlFor="email">Email</label>
      <input
        id="email"
        type="email"
        placeholder="Enter your email"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        aria-invalid={Boolean(errors.email)}
        aria-describedby={errors.email ? "email-error" : undefined}
        autoComplete="username"
      />
      {errors.email && <p id="email-error" className="field-error" role="alert">{errors.email}</p>}

      <label htmlFor="password">Password</label>
      <div className="password-row">
        <input
          id="password"
          type={showPassword ? "text" : "password"}
          placeholder="Enter password"
          maxLength={20}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          aria-invalid={Boolean(errors.password)}
          aria-describedby={errors.password ? "password-error" : undefined}
          autoComplete="current-password"
        />
        <button
          type="button"
          className="eye"
          onClick={() => setShowPassword((v) => !v)}
          aria-label={showPassword ? "Hide password" : "Show password"}
        >
          {showPassword ? "🙈" : "👁"}
        </button>
      </div>
      {errors.password && <p id="password-error" className="field-error" role="alert">{errors.password}</p>}

      {formError && <p className="form-error" role="alert">{formError}</p>}

      <button type="submit" disabled={submitting}>
        {submitting ? "Logging in…" : "Login"}
      </button>
    </form>
  );
}
