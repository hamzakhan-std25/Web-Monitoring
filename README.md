# Uptime & SSL Monitor

> **Know when your websites go down—and when their certificates are about to expire.**

A Django dashboard for registering websites, checking their availability on demand, reviewing response-time and uptime stats, and tracking HTTPS certificate expiry.

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-6.1-092E20?logo=django&logoColor=white)
![Checks](https://img.shields.io/badge/checks-daily%20%2B%20on--demand-4C1)
![Styles](https://img.shields.io/badge/styles-Tailwind-06B6D4?logo=tailwindcss&logoColor=white)

## At a glance

| Monitor | What it shows |
| --- | --- |
| **Availability** | Latest check status and HTTP status code |
| **Performance** | Response latency in milliseconds |
| **Uptime** | Percentage of successful checks recorded |
| **SSL certificate** | Days remaining until the HTTPS certificate expires |
| **Alerts** | Email to the site owner when a check reports the site down |

Checks can be started manually from the dashboard or run once a day with the included Django management command and Windows Task Scheduler setup script.

## How it works

```mermaid
flowchart LR
    A[Create an account] --> B[Add websites]
    B --> C{Start a check}
    C -->|One site| D[Send HTTP request]
    C -->|All sites or daily run| D
    D --> E[Save status and latency]
    D --> F[Read HTTPS certificate expiry]
    E --> G[Dashboard metrics]
    D -->|Site is down| H[Attempt email alert]
```

Each check stores a `PingLog` record. The dashboard calculates uptime and average latency from the site's saved check history.

## Features

- Customer signup and login with an HTTP-only, seven-day JWT cookie.
- Per-customer website lists, with ownership enforced for checks.
- Manual single-site checks, a **Check All** action, and a daily scheduled check.
- HTTP status and response-latency history.
- HTTPS certificate expiry lookup during checks.
- Dashboard status, average latency, uptime percentage, and SSL days remaining.
- Django admin views for customers, sites, and check logs.
- Responsive interface styled with Tailwind CSS.

## Get started

### Requirements

- Python 3.13
- A database supported by Django and `dj-database-url`, with a database driver installed for the selected backend
- Network access from the running app to the websites you want to check

### 1. Create and activate a virtual environment

**Windows PowerShell**

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3.13 -m venv .venv
source .venv/bin/activate
```

### 2. Install the application dependencies

```bash
python -m pip install Django dj-database-url python-decouple PyJWT requests
```

Install the database driver required by your `DATABASE_URL` as well. For PostgreSQL, for example:

```bash
python -m pip install "psycopg[binary]"
```

### 3. Configure environment variables

Create a `.env` file beside `manage.py`:

```dotenv
SECRET_KEY=replace-with-a-long-random-secret
DATABASE_URL=postgresql://username:password@host:5432/uptime_monitor?sslmode=require
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.example.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-smtp-username
EMAIL_HOST_PASSWORD=your-smtp-password
EMAIL_USE_TLS=True
EMAIL_USE_SSL=False
DEFAULT_FROM_EMAIL=monitor@example.com
```

Use the connection string and SSL settings provided by your database service. Set the email values to those provided by your SMTP service; use either TLS or SSL, not both. Keep `.env` private; never commit real credentials or secret keys.

### 4. Prepare the database and launch

```bash
python manage.py migrate
python manage.py runserver
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/) and create an account. The Django admin is available at [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/); create a Django staff account with `python manage.py createsuperuser` if you need it.

### 5. Schedule daily checks on Windows

From the project directory, register the daily task:

```powershell
.\scripts\register_daily_check.ps1
```

By default, the task runs `python manage.py check_sites` every day at **9:00 AM local time**, using the project's `.venv` or `venv` Python interpreter. Choose another time with `-RunAt`, using 24-hour `HH:mm` format:

```powershell
.\scripts\register_daily_check.ps1 -RunAt "08:30"
```

The task runs as your current Windows user while that user is signed in. The script registers or updates the task named `UptimeMonitorDailyCheck`; you can review or remove it in Windows Task Scheduler.

The command checks all active sites, stores a `PingLog` for each one, and emails the owner of each site that is down. Email delivery requires the SMTP configuration above. If an alert email fails, the command continues checking the remaining sites, reports the failure, and exits with an error so Task Scheduler can show that the run was unsuccessful.

## Dashboard guide

1. **Create an account** with a name, email, and password.
2. **Add a website** using its name and full URL, including `https://` when applicable.
3. Use **Ping** or **Check All Now** to check sites immediately, or let the daily scheduled task run.
4. Review the latest status and the recorded uptime, latency, and SSL expiry information.

The initial uptime display is `100%` until a site has check history. SSL expiry appears after a successful certificate lookup; sites without a stored expiry show a dash.

## Routes

| Path | Method | Purpose |
| --- | --- | --- |
| `/` | `GET` | Customer dashboard |
| `/signup/` | `GET`, `POST` | Create an account |
| `/login/` | `GET`, `POST` | Sign in |
| `/logout/` | `POST` | Sign out |
| `/ping-all/` | `POST` | Check all active sites for the signed-in customer |
| `/site/<id>/ping/` | `POST` | Check one owned site |
| `/admin/` | Django admin | Manage project records |

Run the scheduled command manually at any time with:

```bash
python manage.py check_sites
```

## Project layout

```text
uptime_monitor/
├── config/                 # Django settings and URL configuration
├── monitor/
│   ├── templates/monitor/  # Dashboard, login, and signup pages
│   ├── management/commands/
│   │   └── check_sites.py  # Checks active sites and sends down alerts
│   ├── models.py           # Customer, TargetSite, and PingLog
│   ├── views.py            # Account, dashboard, and check views
│   ├── utils.py            # HTTP checks, SSL lookup, and alert attempt
│   └── jwt_utils.py        # JWT cookie token helpers
├── templates/
│   └── base.html           # Shared page layout
├── scripts/
│   └── register_daily_check.ps1
├── manage.py
└── README.md
```

## Configuration and deployment notes

- `SECRET_KEY` and `DATABASE_URL` are required by the Django settings.
- The database connection is configured with SSL required; make sure your selected database connection supports that setting.
- The current settings use `DEBUG = True` and an empty `ALLOWED_HOSTS`. Configure both appropriately before deployment.
- The app sets the auth cookie's `Secure` flag when `DEBUG` is disabled. Production should use HTTPS.
- Down-site alerts use Django's configured email backend. Configure working SMTP credentials to deliver emails; the scheduled command reports delivery failures.
- Site checks and SSL lookups make outbound network connections from the application server. Checks have a ten-second HTTP timeout.
- Tailwind is currently loaded from its browser CDN; the UI therefore needs internet access to load those styles.

## Current scope

Scheduled checks run once per day through the operating system's task scheduler. They are not continuous checks; there is no background worker, public status page, or alerting preferences yet.
