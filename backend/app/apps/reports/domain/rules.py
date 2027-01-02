"""Which reasons each side can give. Pure data, no framework."""

from app.shared_kernel.enums import ReportReasonEnum

ABOUT_WORKER = frozenset(
    {
        ReportReasonEnum.DIDNT_COME,
        ReportReasonEnum.TOOK_MONEY,
        ReportReasonEnum.CHANGED_PRICE,
        ReportReasonEnum.UNSAFE,
        ReportReasonEnum.OTHER,
    }
)
ABOUT_CONTENT = frozenset(
    {
        ReportReasonEnum.OFFENSIVE,
        ReportReasonEnum.SCAM,
        ReportReasonEnum.UNSAFE,
        ReportReasonEnum.OTHER,
    }
)
ABOUT_CLIENT = frozenset(
    {
        ReportReasonEnum.DIDNT_PAY,
        ReportReasonEnum.PAID_LESS,
        ReportReasonEnum.NOT_THERE,
        ReportReasonEnum.UNSAFE,
        ReportReasonEnum.OTHER,
    }
)
