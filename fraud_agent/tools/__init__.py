"""Tools package for fraud agent."""

from fraud_agent.tools.card_actions import (
    unblock_card,
    raise_fraud_case,
    cancel_card,
    issue_new_card,
)
from fraud_agent.tools.mock_data import (
    get_customer_by_phone,
    verify_customer_identity,
    get_flagged_transaction,
    check_scam_merchant,
)

__all__ = [
    "unblock_card",
    "raise_fraud_case",
    "cancel_card",
    "issue_new_card",
    "get_customer_by_phone",
    "verify_customer_identity",
    "get_flagged_transaction",
    "check_scam_merchant",
]

