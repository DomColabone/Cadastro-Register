# Cadastro — Registration & Medical Appointment System

🌎 **English** | [Português (BR)](README.pt-BR.md)

A desktop application built with **Python + Tkinter** and **SQLite** to register people (with documents attached) and to manage doctors, their working hours, accepted health insurance plans and appointments. It can be packaged as a single Windows `.exe` with PyInstaller.

## Features

### Registrations
- Personal data: name, CPF, RG, e-mail, country, state, city, neighborhood, ZIP code (CEP), house number and housing type (house / apartment).
- Required fields: **name** and **e-mail**.
- **CPF validation** (check digits) with automatic formatting (`123.456.789-09`) and duplicate detection.
- **CEP validation** (8 digits) with automatic formatting (`12345-678`).
- Attach a **personal ID** (RG/CNH) and a **proof of address**; files are copied into the `anexos/` folder and can be opened from the app.
- Edit existing registrations.
- **Hide / restore** registrations (a separate "Hidden registrations" tab keeps a live counter).
- Automatic import of the legacy `cadastros.json` into the database on first run (the old file is kept as `cadastros_importado.json`).

### Doctors & appointments
- Register doctors with CRM, specialty and the health insurance plans they accept.
- Define weekly working hours per doctor.
- Book and cancel appointments for registered patients:
  - date/time validation and no past dates;
  - warning when booking outside the doctor's working hours;
  - one appointment per doctor/date/time (no double booking);
  - optional notes and a toggle to show past appointments.
- Deleting a doctor also removes their hours and appointments (`ON DELETE CASCADE`).

## Interface

| Tab | Purpose |
|---|---|
| **Cadastro** | Form to register a new person |
| **Visualizar Cadastros** | List, edit, hide and open attachments |
| **Cadastros Ocultos** | Hidden registrations (restore / edit) |
| **Médicos** | Doctors, working hours and appointments |

## Tech stack

- Python 3 (standard library only)
- Tkinter / ttk for the GUI
- SQLite (`sqlite3`) for storage
- PyInstaller to build the executable

## Project structure

```
.
├── Cadastro.py              # Main application (single file)
├── gerar_exe_cadastro.bat   # Windows script that builds the .exe
├── Cadastro.spec            # PyInstaller spec (generated)
├── cadastros.db             # SQLite database (created at runtime)
└── anexos/                  # Attached documents (created at runtime)
```

## Database

| Table | Description |
|---|---|
| `cadastros` | People (unique CPF, hidden flag, attachment file names) |
| `medicos` | Doctors (name, unique CRM, specialty) |
| `convenios` | Health insurance plans (case-insensitive unique name) |
| `medico_convenio` | Doctor ↔ insurance plan (many-to-many) |
| `horarios` | Weekly working hours per doctor |
| `consultas` | Appointments (unique per doctor + date + time) |

## Running from source

Requires Python 3 with Tkinter (included in the standard Windows/macOS installers).

```bash
python Cadastro.py
```

## Building the executable (Windows)

Double-click `gerar_exe_cadastro.bat`, or run:

```bash
python -m pip install pyinstaller
python -m PyInstaller --onefile --noconsole --name Cadastro Cadastro.py
```

The result is `dist\Cadastro.exe`. When running as an `.exe`, the database and attachments are stored **next to the executable**.

## Privacy note

`cadastros.db` and the `anexos/` folder contain personal data (CPF, RG, documents). **Do not commit them to a public repository** — add them to `.gitignore`:

```
cadastros.db
cadastros.json
cadastros_importado.json
anexos/
build/
dist/
```
