from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.accounts.infrastructure.repositories import SqlAlchemyPersonRepository
from app.apps.billing.domain.services import (
    AddPremiumUseCase,
    CancelPremiumUseCase,
    GetBillingOverviewUseCase,
    GetBillingSettingsUseCase,
    GetMyBillingUseCase,
    GetPersonBillingUseCase,
    GetSpendingReportUseCase,
    ListMyCommissionUseCase,
    RecordCommissionUseCase,
    SaveBillingSettingsUseCase,
)
from app.apps.billing.infrastructure.adapters import CommissionAdapter, PremiumAdapter
from app.apps.billing.infrastructure.repositories import (
    SqlAlchemyBillingSettingsRepository,
    SqlAlchemyCommissionRepository,
    SqlAlchemyPremiumRepository,
)
from app.apps.billing.infrastructure.spending import SqlAlchemySpendingRepository
from app.core.database import get_db_session
from app.core.unit_of_work import SqlAlchemyUnitOfWork, get_unit_of_work


def get_commission_port(db: AsyncSession = Depends(get_db_session)) -> CommissionAdapter:
    return CommissionAdapter(db)


def get_premium_port(db: AsyncSession = Depends(get_db_session)) -> PremiumAdapter:
    return PremiumAdapter(db)


def get_my_billing_use_case(db: AsyncSession = Depends(get_db_session)) -> GetMyBillingUseCase:
    return GetMyBillingUseCase(
        SqlAlchemyBillingSettingsRepository(db),
        SqlAlchemyCommissionRepository(db),
        SqlAlchemyPremiumRepository(db),
    )


def get_list_my_commission_use_case(
    db: AsyncSession = Depends(get_db_session),
) -> ListMyCommissionUseCase:
    return ListMyCommissionUseCase(SqlAlchemyCommissionRepository(db))


def get_spending_report_use_case(
    db: AsyncSession = Depends(get_db_session),
    premium: PremiumAdapter = Depends(get_premium_port),
) -> GetSpendingReportUseCase:
    return GetSpendingReportUseCase(SqlAlchemySpendingRepository(db), premium)


def get_billing_settings_use_case(
    db: AsyncSession = Depends(get_db_session),
) -> GetBillingSettingsUseCase:
    return GetBillingSettingsUseCase(SqlAlchemyBillingSettingsRepository(db))


def get_save_billing_settings_use_case(
    db: AsyncSession = Depends(get_db_session),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> SaveBillingSettingsUseCase:
    return SaveBillingSettingsUseCase(SqlAlchemyBillingSettingsRepository(db), uow)


def get_billing_overview_use_case(
    db: AsyncSession = Depends(get_db_session),
) -> GetBillingOverviewUseCase:
    return GetBillingOverviewUseCase(
        SqlAlchemyBillingSettingsRepository(db),
        SqlAlchemyCommissionRepository(db),
        SqlAlchemyPremiumRepository(db),
    )


def get_person_billing_use_case(
    db: AsyncSession = Depends(get_db_session),
) -> GetPersonBillingUseCase:
    return GetPersonBillingUseCase(
        SqlAlchemyBillingSettingsRepository(db),
        SqlAlchemyCommissionRepository(db),
        SqlAlchemyPremiumRepository(db),
    )


def get_record_commission_use_case(
    db: AsyncSession = Depends(get_db_session),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> RecordCommissionUseCase:
    return RecordCommissionUseCase(
        SqlAlchemyCommissionRepository(db), SqlAlchemyPersonRepository(db), uow
    )


def get_add_premium_use_case(
    db: AsyncSession = Depends(get_db_session),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> AddPremiumUseCase:
    return AddPremiumUseCase(
        SqlAlchemyBillingSettingsRepository(db),
        SqlAlchemyPremiumRepository(db),
        SqlAlchemyPersonRepository(db),
        uow,
    )


def get_cancel_premium_use_case(
    db: AsyncSession = Depends(get_db_session),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> CancelPremiumUseCase:
    return CancelPremiumUseCase(SqlAlchemyPremiumRepository(db), uow)
