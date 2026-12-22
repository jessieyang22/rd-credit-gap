"""Federal Alternative Simplified Credit (ASC) estimator, IRC 41(c)(4).

Rules coded here (Form 6765 instructions, Section B):
  - QREs = wages + supplies + computer rental + 65% of contract research.
  - If the firm had QREs in each of the 3 prior years:
        credit = 14% x (current QREs - 50% x average of prior 3 years), floor 0.
  - If any of the 3 prior years has zero QREs:
        credit = 6% x current QREs.
  - Optional reduced credit election under IRC 280C(c)(2): credit x (1 - 21%).
This is a screening estimate, not tax advice.
"""
from __future__ import annotations

from dataclasses import dataclass

CONTRACT_SHARE = 0.65
CORP_RATE = 0.21


@dataclass
class Spend:
    wages: float = 0.0
    supplies: float = 0.0
    computer_rental: float = 0.0
    contract_research: float = 0.0

    def qre(self) -> float:
        return self.wages + self.supplies + self.computer_rental + CONTRACT_SHARE * self.contract_research


def asc_credit(current_qre: float, prior3: list[float], reduced_280c: bool = False) -> float:
    if current_qre < 0 or any(p < 0 for p in prior3):
        raise ValueError("QREs cannot be negative")
    if len(prior3) != 3 or any(p == 0 for p in prior3):
        credit = 0.06 * current_qre
    else:
        base = 0.5 * sum(prior3) / 3
        credit = 0.14 * max(0.0, current_qre - base)
    if reduced_280c:
        credit *= 1 - CORP_RATE
    return credit
