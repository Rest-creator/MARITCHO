from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.accounts.infrastructure.repositories import SqlAlchemyPersonRepository
from app.apps.accounts.interface_adapters.dependencies import get_person_repository
from app.apps.billing.infrastructure.adapters import CommissionAdapter, PremiumAdapter
from app.apps.billing.interface_adapters.dependencies import (
    get_commission_port,
    get_premium_port,
)
from app.apps.blocks.infrastructure.repositories import SqlAlchemyBlockRepository
from app.apps.blocks.interface_adapters.dependencies import get_block_repository
from app.apps.crews.domain.matching import CrewMatchingService
from app.apps.crews.domain.services import (
    AcceptInvitationUseCase,
    AddCrewMemberUseCase,
    BookCrewOrderUseCase,
    CancelCrewOrderUseCase,
    CloseCrewOrderByStaffUseCase,
    CompleteCrewOrderUseCase,
    CreateCrewOrderUseCase,
    CreateCrewUseCase,
    CrewViewBuilder,
    DeclineCrewOrderUseCase,
    GetCrewOrderLedgerUseCase,
    GetCrewOrderMatchesUseCase,
    GetCrewOrderUseCase,
    GetOwnCrewUseCase,
    LeaveCrewUseCase,
    ListAssignedCrewOrdersUseCase,
    ListCrewOrdersForStaffUseCase,
    ListMyCrewOrdersUseCase,
    ListMyMembershipsUseCase,
    RemoveCrewMemberUseCase,
    SubmitCrewOrderQuoteUseCase,
)
from app.apps.crews.infrastructure.repositories import (
    SqlAlchemyCrewMemberRepository,
    SqlAlchemyCrewOrderLedgerEntryRepository,
    SqlAlchemyCrewOrderRepository,
    SqlAlchemyCrewRepository,
)
from app.apps.jobs.interface_adapters.dependencies import get_job_repository
from app.apps.suburbs.infrastructure.repositories import SqlAlchemySuburbRepository
from app.apps.suburbs.interface_adapters.dependencies import get_suburb_repository
from app.apps.workers.infrastructure.matching_profile_adapter import WorkerMatchingProfileAdapter
from app.core.database import get_db_session
from app.core.unit_of_work import SqlAlchemyUnitOfWork, get_unit_of_work


def get_crew_repository(db: AsyncSession = Depends(get_db_session)) -> SqlAlchemyCrewRepository:
    return SqlAlchemyCrewRepository(db)


def get_crew_member_repository(
    db: AsyncSession = Depends(get_db_session),
) -> SqlAlchemyCrewMemberRepository:
    return SqlAlchemyCrewMemberRepository(db)


def get_crew_order_repository(
    db: AsyncSession = Depends(get_db_session),
) -> SqlAlchemyCrewOrderRepository:
    return SqlAlchemyCrewOrderRepository(db)


def get_crew_order_ledger_entry_repository(
    db: AsyncSession = Depends(get_db_session),
) -> SqlAlchemyCrewOrderLedgerEntryRepository:
    return SqlAlchemyCrewOrderLedgerEntryRepository(db)


def get_worker_matching_profile_port(
    db: AsyncSession = Depends(get_db_session),
) -> WorkerMatchingProfileAdapter:
    return WorkerMatchingProfileAdapter(db)


def get_crew_matching_service(
    crews: SqlAlchemyCrewRepository = Depends(get_crew_repository),
    crew_members: SqlAlchemyCrewMemberRepository = Depends(get_crew_member_repository),
    crew_orders: SqlAlchemyCrewOrderRepository = Depends(get_crew_order_repository),
    worker_profiles: WorkerMatchingProfileAdapter = Depends(get_worker_matching_profile_port),
    db: AsyncSession = Depends(get_db_session),
    suburbs: SqlAlchemySuburbRepository = Depends(get_suburb_repository),
    commission: CommissionAdapter = Depends(get_commission_port),
    blocks: SqlAlchemyBlockRepository = Depends(get_block_repository),
) -> CrewMatchingService:
    worker_availability = get_job_repository(db)
    return CrewMatchingService(
        crews,
        crew_members,
        crew_orders,
        worker_profiles,
        worker_availability,
        suburbs,
        commission,
        blocks,
    )


def get_crew_view_builder(
    members: SqlAlchemyCrewMemberRepository = Depends(get_crew_member_repository),
    worker_profiles: WorkerMatchingProfileAdapter = Depends(get_worker_matching_profile_port),
) -> CrewViewBuilder:
    return CrewViewBuilder(members, worker_profiles)


def get_create_crew_use_case(
    crews: SqlAlchemyCrewRepository = Depends(get_crew_repository),
    members: SqlAlchemyCrewMemberRepository = Depends(get_crew_member_repository),
    views: CrewViewBuilder = Depends(get_crew_view_builder),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> CreateCrewUseCase:
    return CreateCrewUseCase(crews, members, views, uow)


def get_get_own_crew_use_case(
    crews: SqlAlchemyCrewRepository = Depends(get_crew_repository),
    views: CrewViewBuilder = Depends(get_crew_view_builder),
) -> GetOwnCrewUseCase:
    return GetOwnCrewUseCase(crews, views)


def get_add_crew_member_use_case(
    crews: SqlAlchemyCrewRepository = Depends(get_crew_repository),
    members: SqlAlchemyCrewMemberRepository = Depends(get_crew_member_repository),
    persons: SqlAlchemyPersonRepository = Depends(get_person_repository),
    views: CrewViewBuilder = Depends(get_crew_view_builder),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
    blocks: SqlAlchemyBlockRepository = Depends(get_block_repository),
) -> AddCrewMemberUseCase:
    return AddCrewMemberUseCase(crews, members, persons, views, blocks, uow)


def get_remove_crew_member_use_case(
    crews: SqlAlchemyCrewRepository = Depends(get_crew_repository),
    members: SqlAlchemyCrewMemberRepository = Depends(get_crew_member_repository),
    views: CrewViewBuilder = Depends(get_crew_view_builder),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> RemoveCrewMemberUseCase:
    return RemoveCrewMemberUseCase(crews, members, views, uow)


def get_list_my_memberships_use_case(
    members: SqlAlchemyCrewMemberRepository = Depends(get_crew_member_repository),
) -> ListMyMembershipsUseCase:
    return ListMyMembershipsUseCase(members)


def get_accept_invitation_use_case(
    members: SqlAlchemyCrewMemberRepository = Depends(get_crew_member_repository),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> AcceptInvitationUseCase:
    return AcceptInvitationUseCase(members, uow)


def get_leave_crew_use_case(
    members: SqlAlchemyCrewMemberRepository = Depends(get_crew_member_repository),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> LeaveCrewUseCase:
    return LeaveCrewUseCase(members, uow)


def get_create_crew_order_use_case(
    orders: SqlAlchemyCrewOrderRepository = Depends(get_crew_order_repository),
    suburbs: SqlAlchemySuburbRepository = Depends(get_suburb_repository),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> CreateCrewOrderUseCase:
    return CreateCrewOrderUseCase(orders, suburbs, uow)


def get_get_crew_order_use_case(
    orders: SqlAlchemyCrewOrderRepository = Depends(get_crew_order_repository),
    crews: SqlAlchemyCrewRepository = Depends(get_crew_repository),
    persons: SqlAlchemyPersonRepository = Depends(get_person_repository),
) -> GetCrewOrderUseCase:
    return GetCrewOrderUseCase(orders, crews, persons)


def get_list_my_crew_orders_use_case(
    orders: SqlAlchemyCrewOrderRepository = Depends(get_crew_order_repository),
) -> ListMyCrewOrdersUseCase:
    return ListMyCrewOrdersUseCase(orders)


def get_list_assigned_crew_orders_use_case(
    orders: SqlAlchemyCrewOrderRepository = Depends(get_crew_order_repository),
    crews: SqlAlchemyCrewRepository = Depends(get_crew_repository),
) -> ListAssignedCrewOrdersUseCase:
    return ListAssignedCrewOrdersUseCase(orders, crews)


def get_list_crew_orders_for_staff_use_case(
    orders: SqlAlchemyCrewOrderRepository = Depends(get_crew_order_repository),
) -> ListCrewOrdersForStaffUseCase:
    return ListCrewOrdersForStaffUseCase(orders)


def get_cancel_crew_order_use_case(
    orders: SqlAlchemyCrewOrderRepository = Depends(get_crew_order_repository),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> CancelCrewOrderUseCase:
    return CancelCrewOrderUseCase(orders, uow)


def get_get_crew_order_matches_use_case(
    orders: SqlAlchemyCrewOrderRepository = Depends(get_crew_order_repository),
    matching: CrewMatchingService = Depends(get_crew_matching_service),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> GetCrewOrderMatchesUseCase:
    return GetCrewOrderMatchesUseCase(orders, matching, uow)


def get_book_crew_order_use_case(
    orders: SqlAlchemyCrewOrderRepository = Depends(get_crew_order_repository),
    crews: SqlAlchemyCrewRepository = Depends(get_crew_repository),
    matching: CrewMatchingService = Depends(get_crew_matching_service),
    commission: CommissionAdapter = Depends(get_commission_port),
    premium: PremiumAdapter = Depends(get_premium_port),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> BookCrewOrderUseCase:
    return BookCrewOrderUseCase(orders, crews, matching, commission, premium, uow)


def get_decline_crew_order_use_case(
    orders: SqlAlchemyCrewOrderRepository = Depends(get_crew_order_repository),
    crews: SqlAlchemyCrewRepository = Depends(get_crew_repository),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> DeclineCrewOrderUseCase:
    return DeclineCrewOrderUseCase(orders, crews, uow)


def get_submit_crew_order_quote_use_case(
    orders: SqlAlchemyCrewOrderRepository = Depends(get_crew_order_repository),
    crews: SqlAlchemyCrewRepository = Depends(get_crew_repository),
    ledger: SqlAlchemyCrewOrderLedgerEntryRepository = Depends(
        get_crew_order_ledger_entry_repository
    ),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> SubmitCrewOrderQuoteUseCase:
    return SubmitCrewOrderQuoteUseCase(orders, crews, ledger, uow)


def get_complete_crew_order_use_case(
    orders: SqlAlchemyCrewOrderRepository = Depends(get_crew_order_repository),
    crews: SqlAlchemyCrewRepository = Depends(get_crew_repository),
    commission: CommissionAdapter = Depends(get_commission_port),
    ledger: SqlAlchemyCrewOrderLedgerEntryRepository = Depends(
        get_crew_order_ledger_entry_repository
    ),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> CompleteCrewOrderUseCase:
    return CompleteCrewOrderUseCase(orders, crews, ledger, commission, uow)


def get_get_crew_order_ledger_use_case(
    orders: SqlAlchemyCrewOrderRepository = Depends(get_crew_order_repository),
    crews: SqlAlchemyCrewRepository = Depends(get_crew_repository),
    ledger: SqlAlchemyCrewOrderLedgerEntryRepository = Depends(
        get_crew_order_ledger_entry_repository
    ),
) -> GetCrewOrderLedgerUseCase:
    return GetCrewOrderLedgerUseCase(orders, crews, ledger)


def get_close_crew_order_by_staff_use_case(
    orders: SqlAlchemyCrewOrderRepository = Depends(get_crew_order_repository),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> CloseCrewOrderByStaffUseCase:
    return CloseCrewOrderByStaffUseCase(orders, uow)
