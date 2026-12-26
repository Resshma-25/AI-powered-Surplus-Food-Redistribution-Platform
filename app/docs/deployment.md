# FoodRescue deployment

## Local Windows setup

Start in D:\APP\app\backend with a Python 3.14 virtual environment. Copy .env.example to .env only for a new install. Set MySQL credentials and a random JWT_SECRET (at least 32 characters). Run database/init.sql once on MySQL 8.0.16+ before migrations.

```cmd
.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-ai.txt
.venv\Scripts\python.exe db.py
.venv\Scripts\python.exe -m alembic upgrade head
.venv\Scripts\python.exe -m alembic check
.venv\Scripts\python.exe create_admin.py
.venv\Scripts\python.exe -m uvicorn main:app --reload
```

Skip create_admin.py for an existing administrator. Use a second CMD terminal.

```cmd
cd /d D:\APP\app\frontend
npm.cmd ci
npm.cmd run build
npm.cmd run dev
```

## Operating the service

1. Register each role in a separate browser profile or sign out between roles. Providers enter listings manually. Admins check the registration details and supporting files under Organizations. Record reasons for corrections, rejection and suspension.
2. After approval use New donation. Supply an accurate description, a pickup deadline earlier than use-by, and a storage plan. Keep physical labels with the food. The application does not check licences against a government registry, certify safety, or replace human inspections. Review the [FSSAI surplus food regulations](https://www.fssai.gov.in/docs/food-law/regulations/Gazette_Notification_Surplus_Food_06_08_2019.pdf) with qualified personnel before live operations.
3. NGOs select Find food. Requests must use the same unit as the NGO capacity. Pending, approved and received amounts count against the pickup deadline day in India. Only one request per NGO per listing is permitted. Provider approval reserves stock. Self-pickup requires NGO confirmation before the pickup deadline.
4. Volunteers set a service area and map location under Profile. Type Unavailable to pause. Accept open tasks, collect before the deadline and deliver before use-by. The NGO confirms receipt. Use Refresh to see updates. Expiry processing runs on workspace reads. A collected task may continue after pickup deadline until use-by.
5. Admins can print Impact reports. Volumes are separated by unit. Forecasting estimates future listing counts after 100 listings on 30 active dates. It does not predict individual food needs.

## External services

Leaflet requests public OpenStreetMap tiles. Directions open an external page with the selected coordinates. Review tile usage limits before deployment. Distances are straight-line estimates. Service area matching uses text from the address. Volunteer recommendations use self-reported availability and optional coordinates. Assignment occurs when a volunteer accepts the task.

Set GEMINI_API_KEY and GEMINI_MODEL in backend/.env to use a supported Gemini multimodal model. Only the optional suggestion button sends a photo and description to Google. Avoid personal information in images. Confirm the suggested category manually. Core donations work without an API key. LangGraph scores and ranks candidates with a deterministic fallback. The optional model and external map services require connectivity.

## Production checklist

Back up MySQL and private uploads together before upgrading. Revision 0002 adds nullable food labels and a self-pickup flag. Do not downgrade after entering data without a recovery plan. Use a dedicated migration account and restrict the runtime account to the required data operations. Use UTC for database and application clocks.

Serve frontend/dist behind HTTPS with SPA fallback to index.html. Forward /api/ to a private Uvicorn process on port 8000 on the same origin. Preserve cookies and X-FoodRescue. Set COOKIE_SECURE=true and a distinct random JWT_SECRET. Keep uploads on a persistent volume outside the public web root. Do not expose the dev server. Limit multipart bodies to 6 MiB at the reverse proxy and add request throttling, file scanning, monitoring and recovery tests. Review personal data access and retention before rollout. Do not log request bodies or secrets.

## Verification

Install requirements-test.txt in the development environment. Set DB_HOST=127.0.0.1, DB_PORT=33791, DB_NAME=foodrescue_db and a disposable MySQL user's credentials in a separate test process. Use a fresh empty database. Run test_workflow.py for registration, verification, food publication, requests, both pickup modes, handover and reporting. Run test_browser.py with Edge and the frontend build. These scripts insert test data. Never point them at production.
