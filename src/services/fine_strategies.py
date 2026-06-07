from abc import ABC, abstractmethod
from src.storage.interfaces import IFineCalculator


class FineStrategy(IFineCalculator):
    pass


class StandardFineStrategy(FineStrategy):
    DAILY_RATE = 0.50

    def calculate(self, loan) -> float:
        days = loan.days_overdue()
        return round(days * self.DAILY_RATE, 2)

    def get_name(self) -> str:
        return "Standard (0.50/day)"


class ProgressiveFineStrategy(FineStrategy):
    BASE_RATE = 0.50
    ESCALATION_THRESHOLD_DAYS = 7
    ESCALATION_MULTIPLIER = 2.0

    def calculate(self, loan) -> float:
        days = loan.days_overdue()
        if days <= 0:
            return 0.0
        if days <= self.ESCALATION_THRESHOLD_DAYS:
            return round(days * self.BASE_RATE, 2)
        base = self.ESCALATION_THRESHOLD_DAYS * self.BASE_RATE
        extra = (days - self.ESCALATION_THRESHOLD_DAYS) * self.BASE_RATE * self.ESCALATION_MULTIPLIER
        return round(base + extra, 2)

    def get_name(self) -> str:
        return "Progressive (escalates after 7 days)"


class FlatFineStrategy(FineStrategy):
    FLAT_FEE = 5.00

    def calculate(self, loan) -> float:
        return self.FLAT_FEE if loan.days_overdue() > 0 else 0.0

    def get_name(self) -> str:
        return "Flat (5.00 one-time)"


class WeeklyFineStrategy(FineStrategy):
    WEEKLY_RATE = 2.00

    def calculate(self, loan) -> float:
        days = loan.days_overdue()
        weeks = (days + 6) // 7
        return round(weeks * self.WEEKLY_RATE, 2)

    def get_name(self) -> str:
        return "Weekly (2.00/week)"


class GracePeriodFineStrategy(FineStrategy):
    GRACE_DAYS = 3
    DAILY_RATE = 0.75

    def calculate(self, loan) -> float:
        billable = max(0, loan.days_overdue() - self.GRACE_DAYS)
        return round(billable * self.DAILY_RATE, 2)

    def get_name(self) -> str:
        return f"Grace Period ({self.GRACE_DAYS} free days, then 0.75/day)"


class ZeroToleranceFineStrategy(FineStrategy):
    DAILY_RATE = 1.00

    def calculate(self, loan) -> float:
        return round(loan.days_overdue() * self.DAILY_RATE, 2)

    def get_name(self) -> str:
        return "Zero Tolerance (1.00/day)"
