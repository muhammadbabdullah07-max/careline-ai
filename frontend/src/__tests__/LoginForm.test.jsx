// SRS Table 17: <LoginForm /> component (US-02), Jest + React Testing Library.
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import LoginForm, { INVALID_CREDENTIALS } from "../components/LoginForm";

function setup(onLogin = jest.fn().mockResolvedValue({ dashboard: "/clinic" })) {
  const onSuccess = jest.fn();
  const user = userEvent.setup();
  render(<LoginForm onLogin={onLogin} onSuccess={onSuccess} />);
  const email = screen.getByLabelText("Email");
  const password = screen.getByLabelText("Password");
  const submit = screen.getByRole("button", { name: "Login" });
  return { user, onLogin, onSuccess, email, password, submit };
}

test("shows the fields with the required placeholders", () => {
  setup();
  expect(screen.getByPlaceholderText("Enter your email")).toBeInTheDocument();
  expect(screen.getByPlaceholderText("Enter password")).toHaveAttribute("type", "password");
});

test("empty fields show '[Field Name] is required' and do not call the API", async () => {
  const { user, submit, onLogin } = setup();
  await user.click(submit);
  expect(screen.getByText("Email is required")).toBeInTheDocument();
  expect(screen.getByText("Password is required")).toBeInTheDocument();
  expect(onLogin).not.toHaveBeenCalled();
});

test("malformed email is rejected before calling the API", async () => {
  const { user, email, password, submit, onLogin } = setup();
  await user.type(email, "admin.clinic.pk");
  await user.type(password, "Clinic@2026");
  await user.click(submit);
  expect(screen.getByText(/valid email/i)).toBeInTheDocument();
  expect(onLogin).not.toHaveBeenCalled();
});

test("password exactly 8 characters is accepted and the API is called once", async () => {
  const { user, email, password, submit, onLogin, onSuccess } = setup();
  await user.type(email, "admin@clinica.pk");
  await user.type(password, "Abcde1!x");
  await user.click(submit);
  expect(onLogin).toHaveBeenCalledTimes(1);
  expect(onLogin).toHaveBeenCalledWith("admin@clinica.pk", "Abcde1!x");
  expect(onSuccess).toHaveBeenCalledWith({ dashboard: "/clinic" });
});

test("password that breaks the policy shows a message", async () => {
  const { user, email, password, submit, onLogin } = setup();
  await user.type(email, "admin@clinica.pk");
  await user.type(password, "password");
  await user.click(submit);
  expect(screen.getByText(/8–20 characters/)).toBeInTheDocument();
  expect(onLogin).not.toHaveBeenCalled();
});

test("a 401 from the server shows 'Invalid credentials'", async () => {
  const onLogin = jest.fn().mockRejectedValue(Object.assign(new Error("x"), { status: 401 }));
  const { user, email, password, submit } = setup(onLogin);
  await user.type(email, "admin@clinica.pk");
  await user.type(password, "Wrong@2026");
  await user.click(submit);
  expect(await screen.findByText(INVALID_CREDENTIALS)).toBeInTheDocument();
});

test("a locked account shows the server's lock message", async () => {
  const msg = "Account locked after 5 failed attempts. Try again in 15 minutes.";
  const onLogin = jest.fn().mockRejectedValue(Object.assign(new Error(msg), { status: 423 }));
  const { user, email, password, submit } = setup(onLogin);
  await user.type(email, "admin@clinica.pk");
  await user.type(password, "Wrong@2026");
  await user.click(submit);
  expect(await screen.findByText(msg)).toBeInTheDocument();
});

test("the eye icon shows and hides the password", async () => {
  const { user, password } = setup();
  await user.type(password, "Clinic@2026");
  await user.click(screen.getByRole("button", { name: "Show password" }));
  expect(password).toHaveAttribute("type", "text");
  await user.click(screen.getByRole("button", { name: "Hide password" }));
  expect(password).toHaveAttribute("type", "password");
});
