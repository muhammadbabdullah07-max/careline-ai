# CareLine AI

A multi-tenant, multi-agent bilingual (English/Urdu) voice assistant for small and medium clinics. Final Year Project, BS Software Engineering, University of Central Punjab.

| | |
|---|---|
| Group ID | F26SE003 |
| Advisor / Product Owner | Dr. Anam Mustaqeem |
| Scrum Master | Talha Khurram |
| Development Team | Talha Khurram, Muhammad Abdullah, Hassan Junaid |
| Jira board | [CareLine AI Scrum board](https://muhammad-abdullah07.atlassian.net/jira/software/projects/CLAI/boards/1/backlog) |
| Current phase | Phase 1 complete (SRS); Sprint 2 (Phase 2) in progress |

## What it does

Patients call the clinic and speak naturally in English, Urdu or a mix of both. AI agents route them to the right specialty (Dental or General Physician), assess urgency from clinical red flags and the caller's voice, and book, reschedule or cancel appointments. Doctors receive a draft SOAP note with suggested ICD-10-CM codes to verify. Patients get live queue updates, audio prescriptions in their language, a 24/7 post-care hotline and follow-up recovery calls.

## Planned stack

| Layer | Technology |
|---|---|
| Telephony | Twilio Programmable Voice and Messaging |
| Speech | Deepgram (STT and TTS) |
| Language models | Groq with LangChain |
| Backend | Python, FastAPI |
| Database and storage | MongoDB, AWS S3 |
| Frontend | React |
| Testing and CI | PyTest, Jest, GitHub Actions |

## Repository layout

| Folder | Contents |
|---|---|
| backend/ | FastAPI services and AI agents |
| frontend/ | React clinic portal and doctor dashboard |
| docs/ | Project documents |

## Workflow

Each user story gets its own branch named after its ID, for example feature/US-02-login. Work is merged into main through a reviewed pull request once tests pass. User story IDs match the Jira board and the Phase 1 SRS.
