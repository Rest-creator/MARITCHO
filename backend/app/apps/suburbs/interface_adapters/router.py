from fastapi import APIRouter, Depends, Query

from app.apps.suburbs.domain.services import ListSuburbsUseCase
from app.apps.suburbs.interface_adapters.dependencies import get_list_suburbs_use_case
from app.apps.suburbs.interface_adapters.schemas import SuburbOut

router = APIRouter(prefix="/suburbs", tags=["suburbs"])

# Public static reference data (~2.1k rows nationwide), not user-scoped, meant
# to be fetched in full once and cached client-side for offline-first use
# (web/mobile both do their own fuzzy matching/nearest-suburb lookup locally
# rather than re-querying per keystroke) — so this endpoint gets its own,
# much higher limit cap instead of the shared `pagination_params` (le=200)
# used by per-user list endpoints.
_MAX_LIMIT = 3000


@router.get("", response_model=list[SuburbOut])
async def list_suburbs(
    limit: int = Query(_MAX_LIMIT, ge=1, le=_MAX_LIMIT, description="Maximum rows to return"),
    offset: int = Query(0, ge=0, description="Rows to skip before collecting the result set"),
    search: str | None = Query(None, description="Case-insensitive name contains-filter"),
    city: str | None = Query(None, description="Exact city/town match, e.g. 'Harare'"),
    use_case: ListSuburbsUseCase = Depends(get_list_suburbs_use_case),
) -> list[SuburbOut]:
    """Public reference data: known suburbs and their centroids, for building
    a suburb picker (icons/list) client-side rather than free-text entry.

    Nationwide coverage (~2.1k suburbs/towns across Zimbabwe, grouped by
    `city`/`province`). Clients can still filter via `search`/`city`, but the
    default limit is high enough to fetch the whole reference set in one
    request."""
    suburbs = await use_case.execute(limit=limit, offset=offset, search=search, city=city)
    return [SuburbOut.model_validate(suburb, from_attributes=True) for suburb in suburbs]
