from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.reports.domain.services import (
    CloseReportUseCase,
    GetMyReportUseCase,
    ListReportsForStaffUseCase,
    ReportPersonUseCase,
)
from app.apps.reports.infrastructure.repositories import (
    SqlAlchemyPersonReportRepository,
    SqlAlchemyReportContextAdapter,
)
from app.core.database import get_db_session
from app.core.unit_of_work import SqlAlchemyUnitOfWork, get_unit_of_work


def get_person_report_repository(
    db: AsyncSession = Depends(get_db_session),
) -> SqlAlchemyPersonReportRepository:
    return SqlAlchemyPersonReportRepository(db)


def get_report_context(
    db: AsyncSession = Depends(get_db_session),
) -> SqlAlchemyReportContextAdapter:
    return SqlAlchemyReportContextAdapter(db)


def get_report_person_use_case(
    reports: SqlAlchemyPersonReportRepository = Depends(get_person_report_repository),
    contexts: SqlAlchemyReportContextAdapter = Depends(get_report_context),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> ReportPersonUseCase:
    return ReportPersonUseCase(reports, contexts, uow)


def get_my_report_use_case(
    reports: SqlAlchemyPersonReportRepository = Depends(get_person_report_repository),
    contexts: SqlAlchemyReportContextAdapter = Depends(get_report_context),
) -> GetMyReportUseCase:
    return GetMyReportUseCase(reports, contexts)


def get_list_reports_for_staff_use_case(
    reports: SqlAlchemyPersonReportRepository = Depends(get_person_report_repository),
) -> ListReportsForStaffUseCase:
    return ListReportsForStaffUseCase(reports)


def get_close_report_use_case(
    reports: SqlAlchemyPersonReportRepository = Depends(get_person_report_repository),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> CloseReportUseCase:
    return CloseReportUseCase(reports, uow)
