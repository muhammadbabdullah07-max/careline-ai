// US-03: <ClinicProfile /> component, Jest + React Testing Library with a mocked API.
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import ClinicProfile from "../components/ClinicProfile";

const SAVED = {
  clinic_id: "clinic-a",
  specialties: ["DENTAL"],
  slot_length_minutes: 15,
  emergency_slots_per_day: 2,
  opening_hours: [{ day: "mon", start: "09:00", end: "17:00" }],
  doctors: [],
};

function mockApi(profile = SAVED) {
  return {
    getProfile: jest.fn().mockResolvedValue(profile),
    saveProfile: jest.fn().mockResolvedValue(profile),
    addDoctor: jest.fn().mockImplementation(async (d) => ({ id: "d1", ...d })),
    removeDoctor: jest.fn().mockResolvedValue(null),
  };
}

test("loads and shows the saved profile", async () => {
  render(<ClinicProfile canEdit api={mockApi()} />);
  const settings = await screen.findByRole("form", { name: "Clinic settings" });
  expect(within(settings).getByLabelText("Dental")).toBeChecked();
  expect(within(settings).getByLabelText("General Physician")).not.toBeChecked();
  expect(within(settings).getByLabelText("Monday")).toBeChecked();
});

test("saves the profile in the API format", async () => {
  const api = mockApi();
  const user = userEvent.setup();
  render(<ClinicProfile canEdit api={api} />);
  const settings = await screen.findByRole("form", { name: "Clinic settings" });
  await user.click(within(settings).getByLabelText("General Physician"));
  await user.click(within(settings).getByLabelText("Tuesday"));
  await user.click(screen.getByRole("button", { name: "Save clinic profile" }));
  expect(api.saveProfile).toHaveBeenCalledWith({
    specialties: ["DENTAL", "GENERAL_PHYSICIAN"],
    slot_length_minutes: 15,
    emergency_slots_per_day: 2,
    opening_hours: [
      { day: "mon", start: "09:00", end: "17:00" },
      { day: "tue", start: "09:00", end: "17:00" },
    ],
  });
  expect(await screen.findByText("Clinic profile saved.")).toBeInTheDocument();
});

test("does not save without a specialty", async () => {
  const api = mockApi();
  const user = userEvent.setup();
  render(<ClinicProfile canEdit api={api} />);
  await user.click(await screen.findByLabelText("Dental"));
  await user.click(screen.getByRole("button", { name: "Save clinic profile" }));
  expect(screen.getByText("Select at least one specialty")).toBeInTheDocument();
  expect(api.saveProfile).not.toHaveBeenCalled();
});

test("adds a doctor", async () => {
  const api = mockApi();
  const user = userEvent.setup();
  render(<ClinicProfile canEdit api={api} />);
  const form = await screen.findByRole("form", { name: "Add doctor" });
  await user.type(within(form).getByLabelText("Doctor name"), "Dr. Ayesha Khan");
  await user.selectOptions(within(form).getByLabelText("Specialty"), "DENTAL");
  await user.click(within(form).getByLabelText("Monday"));
  await user.click(within(form).getByRole("button", { name: "Add doctor" }));
  expect(api.addDoctor).toHaveBeenCalledWith({
    full_name: "Dr. Ayesha Khan",
    specialty: "DENTAL",
    working_hours: [{ day: "mon", start: "09:00", end: "17:00" }],
  });
  expect(await screen.findByText("Dr. Ayesha Khan")).toBeInTheDocument();
});

test("read-only for staff who are not clinic admins", async () => {
  render(<ClinicProfile canEdit={false} api={mockApi()} />);
  expect(await screen.findByText("Only the clinic admin can change these settings.")).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Save clinic profile" })).not.toBeInTheDocument();
  expect(screen.queryByRole("form", { name: "Add doctor" })).not.toBeInTheDocument();
  expect(screen.getByLabelText("Dental")).toBeDisabled();
});
