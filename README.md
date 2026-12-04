[![Tests](https://github.com/Vyroxes/workforce-management-system/actions/workflows/tests.yml/badge.svg)](https://github.com/Vyroxes/workforce-management-system/actions/workflows/tests.yml)

🇵🇱 [Polish version](README_PL.md)

# Workforce Management System

A desktop application for managing employees, shift schedules, work time, tasks, and absences. Designed as a local application with a relational database and separate administrator and employee views.

---

## Features

- **Accounts and authentication:** individual accounts, `ADMIN` and `EMPLOYEE` roles, password changes and resets, account deactivation, and last login tracking.
- **Employee management:** contact details, birth and hire dates, departments, positions, and active status. Deactivation preserves historical records.
- **Shift schedules:** monthly schedules by position, selected weekdays and working hours, individual edits, bulk replacement and archiving, overnight shifts, and conflict detection.
- **Work time tracking:** clocking in and out, comparing planned and actual hours, and administrator corrections.
- **Tasks:** shared queues by position, descriptions, priorities, statuses, estimated duration, and deadlines. Employees claim available tasks; the current owner is visible to colleagues in the same position.
- **Task time tracking:** one active task per employee, live elapsed time, and confirmation of completion. The Completed tab shows all completed tasks to administrators and only their own to employees; cancellation preserves history.
- **Absences:** administrator-managed vacation, sick leave, and other absences, with scheduling conflict checks.
- **Dashboards and reports:** employee, work time, task, and absence statistics for administrators; personal schedules, hours, and tasks for employees.
- **Audit log:** records of important account, employee, scheduling, and time tracking operations.

Scheduled hours, actual work time, and task time are separate records. A monthly schedule assigns working hours to active employees in a selected position; tasks belong to the position's shared queue.

---

## Roles and Access

| Role | Access |
| --- | --- |
| `ADMIN` | Manage accounts, employees, departments, positions, shifts, schedules, tasks, and absences; correct work time entries and view reports across employees. |
| `EMPLOYEE` | View personal schedules and assigned tasks, record work and task time, and change their own password. |

Access checks are enforced in application logic. Passwords are stored as hashes. Validation prevents overlapping shifts, shifts during absences, duplicate active work sessions, and starting another employee's task or a task outside an active work session.

---

## Technology Stack

| Technology | Purpose |
| --- | --- |
| Python | Application code |
| PySide6 | Desktop interface |
| QtCharts (included in PySide6) | Dashboard charts |
| SQLAlchemy | ORM and database access |
| SQLite | Local relational database |

---

## Project Structure

```text
workforce-management-system/
├── main.py
├── requirements.txt
├── README.md
├── README_PL.md
├── LICENCE
├── .gitignore
├── app/
│   ├── __init__.py
│   ├── database/             # Database configuration and initial data
│   │   ├── __init__.py
│   │   ├── database.py
│   │   └── seed.py
│   ├── models/               # ORM models
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── employee.py
│   │   ├── department.py
│   │   ├── position.py
│   │   ├── shift.py
│   │   ├── schedule_entry.py
│   │   ├── work_time_entry.py
│   │   ├── task.py
│   │   ├── task_time_entry.py
│   │   ├── absence.py
│   │   └── audit_log.py
│   ├── logic/                # Authentication and business rules
│   ├── ui/
│   │   ├── __init__.py
│   │   ├── common.py
│   │   ├── login_window.py
│   │   ├── main_window.py
│   │   ├── pages/            # Dashboards and module pages
│   │   ├── dialogs/          # Add and edit forms
│   │   └── widgets/          # Shared interface elements
│   ├── security/             # Password hashing and verification
│   ├── utils/                # Validation and date/time helpers
│   └── resources/
│       ├── icons/
│       │   └── icon.ico
│       └── styles/
│           └── main.qss
├── data/
│   └── .gitkeep
└── tests/
    ├── conftest.py
    ├── test_auth.py
    ├── test_work_time.py
    ├── test_schedules.py
    ├── test_tasks.py
    └── test_ui.py
```

The data flow is **UI → business logic → SQLAlchemy models → SQLite**. Interface code calls functions in `app/logic/` to perform operations and validate business rules.

When running from source, the local SQLite database is stored at `data/workforce.db`. A packaged Windows application stores it at `%LOCALAPPDATA%/WorkforceManagement/workforce.db`. Database files, including WAL files, are excluded from version control. Close all application instances before copying the database for a backup.

---

## Future Improvements

---

## Requirements & Installation

### Demo mode

Double-click `demo.bat` or run `.\demo.bat` in a terminal, or `python main.py --demo`. The first run populates a separate database at `data/demo/workforce.db`; later runs preserve demo changes. Normal data, remembered login, and logs remain separate.

All demo accounts use **adminadminadmin**. Use `admin` for administration, `pracownik01` to start work and claim a task, `pracownik04` for an active task, `pracownik03` for sick leave, `pracownik11` for a forced password change, and `pracownik12` for an inactive account.

The demo contains 12 fictional employees, departments, positions, three months of schedules, absences, work history, a time correction, and tasks in all statuses, including overdue tasks. Dates are relative to the creation date. Employee01 and employee04 share a position.

Close all demo windows before resetting with `.\demo.bat reset` or `python main.py --demo --reset-demo`. Reset affects only demo data. Demo passwords are already confirmed except for employee11; normal mode retains the admin/admin bootstrap and mandatory password change.

### Python

Python 3.12 is recommended.

### Install dependencies

Install dependencies from `requirements.txt`:

```bash
pip install -r requirements.txt
```

### Run from source

```bash
python main.py
```

### First login and setup

The first launch creates the administrator account with database ID **1**, login **admin**, and password **admin**. A password change is required before accessing any module. Subsequent launches do not reset this account.

1. Sign in and set a password of 12–128 characters.
2. Add departments and positions, then create employees with initial passwords.
3. Open **Grafik** and generate a month's schedule for a position; enter absences in **Nieobecności**.
4. Create tasks for positions. Employees start work in **Czas pracy**, claim tasks in **Zadania**, and confirm completion before stopping work.

Employee accounts require a password change at first login and after every administrator password reset. Logout is in the upper right corner. Closing the window or logging out does not stop active work or task timers; sessions survive application restarts.

The visible page refreshes automatically every second, except while a modal dialog or popup is open. Employees can view their personal details in **Moje konto**. Archived positions and departments are excluded from assignment selectors; adding an archived name restores the existing entry and its history.

### Using the interface

- Use the top bar after signing in to choose the system, light, or dark theme. The app remembers your choice.
- Filter the dashboard by year and month. Administrators can also filter the summary cards and chart by employee, position, or department. Hover over a bar to see its value.
- Click a column header to sort. Search and filters apply across all pages. Choose 25, 50, 100, or 200 rows per page.
- In **Czas pracy**, year and month select the table period. The day field selects the date used for the daily total.

### Text logs

The application writes UTF-8 text logs to `data/logs/workforce.log` when running from source, or `%LOCALAPPDATA%/WorkforceManagement/logs/workforce.log` in a packaged Windows application. Logs rotate at 2 MB, keeping three backups. They contain startup/shutdown events, technical errors, and committed audit event types with account IDs. Passwords, form contents, and exception messages are excluded. Detailed audit records remain in SQLite.

### Time and absence rules

- Work can start outside scheduled hours, but not before the hire date or during an absence.
- Absences reduce the planned monthly hours. Existing schedule entries remain visible and are marked as affected by an absence; bulk generation skips absent employees.
- The monthly balance compares actual hours against the entire month's plan. A separate balance compares them against scheduled hours elapsed so far. This is an operational balance, not a payroll calculation.
- Night shifts and sessions spanning midnight are split across calendar days and months for reports. Times are stored in UTC and displayed in the computer's local time zone.
- Stopping work requires finishing the active task first. An administrator can cancel a task and correct work entries with a mandatory reason. Deactivation closes active sessions and returns an unfinished task to its queue.

### Security

Passwords use PBKDF2-HMAC-SHA256 with 600,000 iterations and a random salt. Five failed login attempts lock an account for 30 seconds. Password resets and account deactivation invalidate existing sessions. Every business operation checks the current account and permissions; employees cannot query other employees' private records. Database transactions and unique indexes prevent duplicate active sessions and concurrent claims of the same task.

This is a local desktop application. SQLite files are not encrypted, and application-level permissions do not protect against someone who can directly edit the database or Python source. Use operating-system permissions to protect the data directory. The audit log records application operations; it is not tamper-proof against direct database access.

---

## Building the Windows Application

PyInstaller can be used to create the Windows application.

Example build command:

```bash
python -m pip install pyinstaller
python -m PyInstaller --windowed --icon="app/resources/icons/icon.ico" --name "Workforce Management System" --add-data "app/resources;app/resources" main.py
```

---

## Tests

The `tests/` directory groups tests for authentication and access restrictions, starting and finishing work, schedule conflicts and absences, and task ownership and time tracking.

```bash
python -m pip install pytest
python -m pytest -q
```

Tests use temporary databases, including concurrency checks and offscreen PySide6 interface checks. They do not modify the application's working database.

---

## License

Copyright © 2026 Michał Rusek (Vyroxes), Kacper Kwiatek (vitalyi11), and Aleksandra Tworek (abelxoo). All rights reserved.

Except where otherwise noted, the source code is publicly available for
personal, non-commercial, and educational purposes only.

Commercial use, redistribution, sublicensing, and distribution of modified
versions are not permitted without prior written permission.

Third-party components remain subject to their respective licenses.

See [LICENCE](LICENCE) for the project license.

---

**Authors:**

- Michał Rusek ([Vyroxes](https://github.com/Vyroxes))
- Kacper Kwiatek ([vitalyi11](https://github.com/vitalyi11))
- Aleksandra Tworek ([abelxoo](https://github.com/abelxoo))
