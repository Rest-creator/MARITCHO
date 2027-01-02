"""Routes for clients and workers, plus callbacks from outside services."""

from fastapi import APIRouter

from app.apps.accounts.interface_adapters.router import router as accounts_router
from app.apps.billing.interface_adapters.router import router as billing_router
from app.apps.blocks.interface_adapters.router import router as blocks_router
from app.apps.crews.interface_adapters.router import (
    crew_orders_router,
    crews_router,
    memberships_router,
)
from app.apps.jobs.interface_adapters.router import router as jobs_router
from app.apps.media.interface_adapters.router import router as media_router
from app.apps.messaging.interface_adapters.router import inbox_router
from app.apps.messaging.interface_adapters.router import router as messaging_router
from app.apps.payments.interface_adapters.router import router as payments_router
from app.apps.reports.interface_adapters.router import router as reports_router
from app.apps.reviews.interface_adapters.router import router as reviews_router
from app.apps.suburbs.interface_adapters.router import router as suburbs_router
from app.apps.workers.interface_adapters.router import directory_router
from app.apps.workers.interface_adapters.router import router as workers_router

router = APIRouter()
for _router in (
    accounts_router,
    jobs_router,
    messaging_router,
    inbox_router,
    workers_router,
    directory_router,
    reviews_router,
    reports_router,
    blocks_router,
    billing_router,
    suburbs_router,
    crews_router,
    memberships_router,
    crew_orders_router,
    payments_router,
    media_router,
):
    router.include_router(_router)
