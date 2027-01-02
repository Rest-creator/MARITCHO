"""Routes only Maritcho staff may call (ADR-014).

Each app keeps its own staff routes in `interface_adapters/ops_router.py`,
next to the rules they use. The role check below covers all of them, so a
staff route can't be left open by forgetting it on the endpoint.
"""

from typing import Any

from fastapi import APIRouter, Depends

from app.apps.accounts.domain.entities import Person
from app.apps.accounts.interface_adapters.dependencies import RequireRole
from app.apps.admin.interface_adapters.router import router as admin_router
from app.apps.billing.interface_adapters.ops_router import router as billing_router
from app.apps.crews.interface_adapters.ops_router import router as crew_orders_router
from app.apps.jobs.interface_adapters.ops_router import jobs_router as staff_jobs_router
from app.apps.jobs.interface_adapters.ops_router import router as disputes_router
from app.apps.payments.interface_adapters.ops_router import router as payment_settings_router
from app.apps.reports.interface_adapters.ops_router import router as reports_router
from app.apps.reviews.interface_adapters.ops_router import router as reviews_router
from app.apps.workers.interface_adapters.ops_router import router as vetting_router
from app.shared_kernel.enums import RoleEnum

require_staff = RequireRole([RoleEnum.OPS])

router = APIRouter(dependencies=[Depends(require_staff)])
for _router in (
    admin_router,
    vetting_router,
    reviews_router,
    reports_router,
    billing_router,
    disputes_router,
    staff_jobs_router,
    crew_orders_router,
    payment_settings_router,
):
    router.include_router(_router)


@router.get("/ops/dashboard", tags=["ops"])
async def read_ops_dashboard(current_user: Person = Depends(require_staff)) -> dict[str, Any]:
    """Protected endpoint requiring OPS role."""
    return {"message": f"Welcome to Ops Dashboard, {current_user.phone}!"}
