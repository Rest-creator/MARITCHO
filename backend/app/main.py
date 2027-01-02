from fastapi import FastAPI

from app.api import customer, health, staff
from app.core.exceptions import register_exception_handlers
from app.core.telemetry import setup_telemetry

app = FastAPI(title="Maritcho Backend API")

setup_telemetry(app, "maricho-api")
register_exception_handlers(app)

app.include_router(health.router)
app.include_router(customer.router)
app.include_router(staff.router)
