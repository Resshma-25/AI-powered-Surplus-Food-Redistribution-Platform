from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import inspect
from sqlalchemy.exc import SQLAlchemyError
from db import engine, check
from models import Base

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from auth import router

app = FastAPI(title="FoodRescue", version="0.2.0")
app.include_router(router)
from operations import router as operations
from workspace import router as workspace
from bills import router as bills
app.include_router(bills)
app.include_router(operations)
app.include_router(workspace)
from ai_assistant.services import router as assistant
app.include_router(assistant)


@app.exception_handler(RequestValidationError)
async def invalid_input(request, exc):
    return JSONResponse({"detail": "Check required fields and email format."}, status_code=422)


@app.exception_handler(SQLAlchemyError)
async def database_error(request, exc):
    return JSONResponse({"detail": "Database request failed. Check MySQL."}, status_code=503)


class Health(BaseModel):
    database: str
    tables: int


@app.get("/api/health", response_model=Health)
def health():
    try:
        with engine.connect() as connection:
            check(connection)
            if set(Base.metadata.tables).difference(inspect(connection).get_table_names()):
                raise HTTPException(503, "Database connected. Run Alembic migrations.")
            return Health(database="MySQL 8", tables=len(Base.metadata.tables))
    except (SQLAlchemyError, RuntimeError) as exc:
        raise HTTPException(503, "MySQL 8 unavailable. Check the service, database and backend/.env.") from exc
