# Architecture

The Vite dev server proxies API and documentation requests to FastAPI. The status page reads live schema information without exposing server credentials. Production hosting will need equivalent proxy rules.

backend/db.py builds a PyMySQL URL from validated settings. Session.begin commits on success and rolls back exceptions. Alembic owns schema changes after database/init.sql creates the database. Use UTC for DATETIME values.

Users own organizations. Documents and NGO preferences reference organizations. Donations reference providers. Each NGO has at most one request per donation. Each request can have one pickup task and one handover. Notifications target users and verification audit entries can link an actor and organization.

Database checks bound remaining quantities and enforce positive requests. Future approval handlers must lock the donation and NGO capacity records within a single transaction, recheck eligibility and expiry, and update allocations before committing.

uploads is private and is never mounted by FastAPI. ai_modules is reserved for optional services.
