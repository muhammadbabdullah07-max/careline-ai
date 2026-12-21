import { useEffect, useState } from "react";
import * as defaultApi from "../api/clinicProfile";

// US-03: the clinic admin sets specialties, opening hours, slot length, emergency slots and doctors.
// Receptionists and doctors see the same screen read-only.

export const DAYS = [
  ["mon", "Monday"], ["tue", "Tuesday"], ["wed", "Wednesday"], ["thu", "Thursday"],
  ["fri", "Friday"], ["sat", "Saturday"], ["sun", "Sunday"],
];
const SPECIALTIES = [["DENTAL", "Dental"], ["GENERAL_PHYSICIAN", "General Physician"]];
const SLOT_LENGTHS = [10, 15, 20, 30, 45, 60];

function emptyWeek() {
  return Object.fromEntries(DAYS.map(([d]) => [d, { open: false, start: "09:00", end: "17:00" }]));
}

function toWeek(list) {
  const week = emptyWeek();
  for (const { day, start, end } of list) week[day] = { open: true, start, end };
  return week;
}

function fromWeek(week) {
  return DAYS.filter(([d]) => week[d].open).map(([d]) => ({ day: d, start: week[d].start, end: week[d].end }));
}

function WeekEditor({ week, onChange, disabled, idPrefix }) {
  return (
    <table className="week">
      <tbody>
        {DAYS.map(([d, label]) => (
          <tr key={d}>
            <td>
              <label>
                <input
                  type="checkbox"
                  checked={week[d].open}
                  disabled={disabled}
                  onChange={(e) => onChange({ ...week, [d]: { ...week[d], open: e.target.checked } })}
                />{" "}
                {label}
              </label>
            </td>
            <td>
              <input
                type="time"
                aria-label={`${idPrefix} ${label} start`}
                value={week[d].start}
                disabled={disabled || !week[d].open}
                onChange={(e) => onChange({ ...week, [d]: { ...week[d], start: e.target.value } })}
              />
              {" – "}
              <input
                type="time"
                aria-label={`${idPrefix} ${label} end`}
                value={week[d].end}
                disabled={disabled || !week[d].open}
                onChange={(e) => onChange({ ...week, [d]: { ...week[d], end: e.target.value } })}
              />
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function validateProfile({ specialties, week }) {
  const errors = [];
  if (specialties.length === 0) errors.push("Select at least one specialty");
  const open = DAYS.filter(([d]) => week[d].open);
  if (open.length === 0) errors.push("Select at least one opening day");
  for (const [d, label] of open) {
    if (week[d].start >= week[d].end) errors.push(`${label}: opening time must be before closing time`);
  }
  return errors;
}

export default function ClinicProfile({ canEdit, api = defaultApi }) {
  const [loading, setLoading] = useState(true);
  const [specialties, setSpecialties] = useState([]);
  const [slotLength, setSlotLength] = useState(15);
  const [emergencySlots, setEmergencySlots] = useState(0);
  const [week, setWeek] = useState(emptyWeek());
  const [doctors, setDoctors] = useState([]);
  const [errors, setErrors] = useState([]);
  const [message, setMessage] = useState("");

  const [docName, setDocName] = useState("");
  const [docSpecialty, setDocSpecialty] = useState("");
  const [docWeek, setDocWeek] = useState(emptyWeek());

  useEffect(() => {
    api.getProfile()
      .then((p) => {
        setSpecialties(p.specialties);
        setSlotLength(p.slot_length_minutes);
        setEmergencySlots(p.emergency_slots_per_day);
        setWeek(toWeek(p.opening_hours));
        setDoctors(p.doctors);
      })
      .catch((e) => setErrors([e.message]))
      .finally(() => setLoading(false));
  }, [api]);

  async function handleSave(e) {
    e.preventDefault();
    setMessage("");
    const found = validateProfile({ specialties, week });
    setErrors(found);
    if (found.length) return;
    try {
      await api.saveProfile({
        specialties,
        slot_length_minutes: Number(slotLength),
        emergency_slots_per_day: Number(emergencySlots),
        opening_hours: fromWeek(week),
      });
      setMessage("Clinic profile saved.");
    } catch (err) {
      setErrors([err.message]);
    }
  }

  async function handleAddDoctor(e) {
    e.preventDefault();
    setMessage("");
    const found = [];
    if (docName.trim().length < 2) found.push("Doctor name is required");
    if (!docSpecialty) found.push("Doctor specialty is required");
    if (fromWeek(docWeek).length === 0) found.push("Select at least one working day for the doctor");
    setErrors(found);
    if (found.length) return;
    try {
      const doctor = await api.addDoctor({ full_name: docName.trim(), specialty: docSpecialty, working_hours: fromWeek(docWeek) });
      setDoctors((list) => [...list, doctor]);
      setDocName("");
      setDocSpecialty("");
      setDocWeek(emptyWeek());
      setMessage(`${doctor.full_name} added.`);
    } catch (err) {
      setErrors([err.message]);
    }
  }

  async function handleRemove(id) {
    try {
      await api.removeDoctor(id);
      setDoctors((list) => list.filter((d) => d.id !== id));
    } catch (err) {
      setErrors([err.message]);
    }
  }

  if (loading) return <p>Loading clinic profile…</p>;

  return (
    <section className="clinic-profile">
      <h2>Clinic profile</h2>
      {!canEdit && <p className="hint">Only the clinic admin can change these settings.</p>}
      {errors.length > 0 && (
        <ul className="form-error" role="alert">
          {errors.map((m) => <li key={m}>{m}</li>)}
        </ul>
      )}
      {message && <p className="success" role="status">{message}</p>}

      <form onSubmit={handleSave} aria-label="Clinic settings">
        <fieldset disabled={!canEdit}>
          <legend>Specialties</legend>
          {SPECIALTIES.map(([value, label]) => (
            <label key={value}>
              <input
                type="checkbox"
                checked={specialties.includes(value)}
                onChange={(e) =>
                  setSpecialties((s) => (e.target.checked ? [...s, value] : s.filter((x) => x !== value)))
                }
              />{" "}
              {label}
            </label>
          ))}
        </fieldset>

        <fieldset disabled={!canEdit}>
          <legend>Appointments</legend>
          <label>
            Slot length{" "}
            <select value={slotLength} onChange={(e) => setSlotLength(e.target.value)}>
              {SLOT_LENGTHS.map((n) => <option key={n} value={n}>{n} minutes</option>)}
            </select>
          </label>
          <label>
            Emergency slots per day{" "}
            <input type="number" min={0} max={10} value={emergencySlots}
              onChange={(e) => setEmergencySlots(e.target.value)} />
          </label>
        </fieldset>

        <fieldset disabled={!canEdit}>
          <legend>Opening hours</legend>
          <WeekEditor week={week} onChange={setWeek} disabled={!canEdit} idPrefix="Clinic" />
        </fieldset>

        {canEdit && <button type="submit">Save clinic profile</button>}
      </form>

      <h3>Doctors</h3>
      {doctors.length === 0 ? (
        <p className="hint">No doctors added yet.</p>
      ) : (
        <ul className="doctors">
          {doctors.map((d) => (
            <li key={d.id}>
              <strong>{d.full_name}</strong> · {d.specialty === "DENTAL" ? "Dental" : "General Physician"} ·{" "}
              {d.working_hours.map((w) => `${w.day} ${w.start}–${w.end}`).join(", ")}
              {canEdit && (
                <button type="button" onClick={() => handleRemove(d.id)} aria-label={`Remove ${d.full_name}`}>
                  Remove
                </button>
              )}
            </li>
          ))}
        </ul>
      )}

      {canEdit && (
        <form onSubmit={handleAddDoctor} aria-label="Add doctor">
          <fieldset>
            <legend>Add a doctor</legend>
            <label>
              Doctor name <input value={docName} onChange={(e) => setDocName(e.target.value)} />
            </label>
            <label>
              Specialty{" "}
              <select value={docSpecialty} onChange={(e) => setDocSpecialty(e.target.value)}>
                <option value="">Select…</option>
                {SPECIALTIES.filter(([v]) => specialties.includes(v)).map(([v, l]) => (
                  <option key={v} value={v}>{l}</option>
                ))}
              </select>
            </label>
            <WeekEditor week={docWeek} onChange={setDocWeek} idPrefix="Doctor" />
            <button type="submit">Add doctor</button>
          </fieldset>
        </form>
      )}
    </section>
  );
}
