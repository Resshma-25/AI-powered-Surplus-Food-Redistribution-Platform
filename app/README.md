# FoodRescue

Food providers, NGOs and volunteers can register at /register and sign in at /login. The service check is at /status. Organization applications start pending. See the [operating and deployment guide](docs/deployment.md) for verification, food listings, pickups, reports, optional AI and testing.

## Start from CMD after setup

The homepage loads aggregate totals from GET /api/impact. Confirmed quantities stay in their original units. Meals include only donations recorded in meals. Successful deliveries count volunteer deliveries confirmed by NGOs. Active NGO counts use approved organizations with active owner accounts. Set VITE_CONTACT_EMAIL in frontend/.env.local before building to display a public support address.

The public assistant shows examples only. Open the floating assistant on a signed-in dashboard for live queries. The chat stays in the current dashboard tab until you leave or reload. Include a donation ID like #12 for matching or volunteer queries. Expiry checks cover upcoming pickup deadlines in the next 24 hours. Monthly totals use the database calendar.

Install backend/requirements-ai.txt for LangGraph and Gemini. Configure GEMINI_API_KEY and GEMINI_MODEL in backend/.env for optional response phrasing. Only the tool topic and whether it has supporting rows are sent for phrasing. Authoritative figures and matching explanations are inserted locally. Without Gemini the same database answers are available. Administrators and approved providers can ask for matching and volunteers. Approved NGOs can look up nearby listings. Volunteers see deadlines for their accepted tasks. All signed-in users can ask for the monthly meal count.

For a confirmed donation, open **Requests** and choose **Download bill (PDF)**. The provider, receiving NGO and administrator can download a zero-payment receipt for each confirmed handover. The receipt uses the handover ID, stored confirmation time and current organization names. No tax or sale amount is calculated.

Run in two terminals. Stop older development servers first.

```cmd
cd /d D:\APP\app\backend
.venv\Scripts\python.exe -m uvicorn main:app --reload
```

```cmd
cd /d D:\APP\app\frontend
npm.cmd run dev
```

Use the Vite URL for all browser actions. Create an administrator only from a trusted backend terminal with `.venv\Scripts\python.exe create_admin.py`. Enter a new email and a 12–128 character password at the prompts. The command never grants privileges to an existing user.

FastAPI expects the header `X-FoodRescue: web` on POST requests. Registration accepts multipart form data with a JSON profile field and one document for organizations. Use PDF, JPEG or PNG up to 5 MiB. Downloads require the owner or an admin. Documents remain in uploads outside the frontend. Back up that directory with MySQL.

The HTTP-only session cookie expires in one hour. Logout clears the cookie. For deployment use HTTPS, set COOKIE_SECURE=true, keep the API on the same origin, enforce an upload limit at the proxy, and add rate limiting and malware scanning. PDF validation checks the format markers only.

For developer tests install httpx and playwright into the backend environment. Use a fresh disposable MySQL 8 database named foodrescue_db at 127.0.0.1 port 33791. Set DB_HOST, DB_PORT, DB_USER and DB_PASSWORD in the test process. Run test_accounts.py and test_browser.py from backend as standalone scripts. Tests write accounts. The browser test needs Edge and a frontend production build.

## Windows PowerShell

Use Node 24, Python 3.14 via the Windows launcher and MySQL Server 8.0.16+ or 8.4. The example uses the standard 8.0 installation path. Run from VS Code.

```powershell
Set-Location D:\APP\app\backend
py -3.14 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

Set DB_USER and DB_PASSWORD locally. Quote values containing spaces or #. Use a MySQL account with migration privileges for this setup. For fresh installs generate JWT_SECRET with `& $py -c "import secrets; print(secrets.token_urlsafe(48))"` and save it in .env. Keep secrets out of source control.

```powershell
$mysql = "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"
& $mysql -h localhost -P 3306 -u root -p --execute="source D:/APP/app/database/init.sql"
& $py db.py
```

After a successful check, run the following in the same terminal.

```powershell
& $py -m alembic upgrade head
& $py -m alembic check
& $py -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

In a second terminal run

```powershell
Set-Location D:\APP\app\frontend
npm.cmd ci
npm.cmd run build
Invoke-RestMethod http://127.0.0.1:8000/api/health
npm.cmd run dev
```

Open the Vite URL printed in the terminal. API documentation is at http://127.0.0.1:8000/docs. The API returns 503 if MySQL is unavailable or application tables are missing.

For optional development data only, run ` .\.venv\Scripts\python.exe seed.py` from backend. This adds one volunteer with a random discarded password once. Startup never seeds records.

Error 1045 indicates a rejected account or password. Check the local .env and any DB_* process overrides. Error 1049 means the database needs initialization. For 2003 check the service and port.

See [architecture](docs/architecture.md).
