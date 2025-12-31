"""Card action tools for fraud agent."""

from datetime import datetime
import random
import string


def generate_reference() -> str:
    """Generate a random reference number."""
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=8))


def unblock_card(customer_id: str, card_last_four: str, reason: str) -> dict:
    """
    Unblock a customer's card after verification.

    Args:
        customer_id: The customer's unique ID
        card_last_four: Last 4 digits of the card to unblock
        reason: Reason for unblocking (e.g., "Transaction verified as genuine")

    Returns:
        Result of the unblock operation
    """
    reference = generate_reference()

    return {
        "success": True,
        "action": "card_unblocked",
        "customer_id": customer_id,
        "card_last_four": card_last_four,
        "reference": reference,
        "timestamp": datetime.utcnow().isoformat(),
        "reason": reason,
        "message": f"Your card ending in {card_last_four} has been successfully unblocked. "
                   f"Your reference number is {reference}. You can now use your card as normal. "
                   "If you notice any further suspicious activity, please contact us immediately."
    }


def raise_fraud_case(
    customer_id: str,
    transaction_id: str,
    fraud_type: str,
    description: str
) -> dict:
    """
    Raise a fraud investigation case.

    Args:
        customer_id: The customer's unique ID
        transaction_id: The ID of the fraudulent transaction
        fraud_type: Type of fraud (e.g., "unauthorized_transaction", "scam", "card_theft")
        description: Description of the fraud

    Returns:
        Fraud case details
    """
    case_reference = f"FRD-{generate_reference()}"

    return {
        "success": True,
        "action": "fraud_case_raised",
        "case_reference": case_reference,
        "customer_id": customer_id,
        "transaction_id": transaction_id,
        "fraud_type": fraud_type,
        "description": description,
        "timestamp": datetime.utcnow().isoformat(),
        "status": "under_investigation",
        "estimated_resolution": "5-10 working days",
        "message": f"A fraud case has been raised with reference {case_reference}. "
                   "Our fraud team will investigate this matter. "
                   "You should receive a provisional refund within 24-48 hours while we investigate."
    }


def cancel_card(customer_id: str, card_last_four: str, reason: str) -> dict:
    """
    Cancel a customer's card due to fraud or compromise.

    Args:
        customer_id: The customer's unique ID
        card_last_four: Last 4 digits of the card to cancel
        reason: Reason for cancellation

    Returns:
        Result of the cancellation
    """
    return {
        "success": True,
        "action": "card_cancelled",
        "customer_id": customer_id,
        "card_last_four": card_last_four,
        "timestamp": datetime.utcnow().isoformat(),
        "reason": reason,
        "message": f"Your card ending in {card_last_four} has been permanently cancelled "
                   "and can no longer be used for any transactions."
    }


def issue_new_card(
    customer_id: str,
    delivery_address: str = "registered address",
    express_delivery: bool = True
) -> dict:
    """
    Issue a new replacement card to the customer.

    Args:
        customer_id: The customer's unique ID
        delivery_address: Where to send the new card (default: registered address)
        express_delivery: If True, use express delivery (1-2 days), else standard (5-7 days)

    Returns:
        New card issuance details
    """
    new_card_last_four = "".join(random.choices(string.digits, k=4))
    delivery_days = "1-2 working days" if express_delivery else "5-7 working days"

    return {
        "success": True,
        "action": "new_card_issued",
        "customer_id": customer_id,
        "new_card_last_four": new_card_last_four,
        "delivery_address": delivery_address,
        "express_delivery": express_delivery,
        "estimated_delivery": delivery_days,
        "timestamp": datetime.utcnow().isoformat(),
        "message": f"A new card ending in {new_card_last_four} has been ordered and will be "
                   f"delivered to your {delivery_address} within {delivery_days}. "
                   "You will need to activate it when it arrives. "
                   "Your PIN will remain the same unless you request a new one."
    }


def process_fraud_resolution(
    customer_id: str,
    card_last_four: str,
    transaction_id: str,
    is_fraud: bool,
    fraud_type: str = None,
    description: str = None
) -> dict:
    """
    Complete fraud resolution - either unblock card or raise case + cancel + reissue.

    Args:
        customer_id: The customer's unique ID
        card_last_four: Last 4 digits of the affected card
        transaction_id: The flagged transaction ID
        is_fraud: True if fraud confirmed, False if transaction is genuine
        fraud_type: Type of fraud if is_fraud is True
        description: Description of the situation

    Returns:
        Complete resolution details
    """
    if not is_fraud:
        # Transaction is genuine - just unblock the card
        unblock_result = unblock_card(
            customer_id=customer_id,
            card_last_four=card_last_four,
            reason=description or "Transaction verified as genuine by customer"
        )
        return {
            "resolution_type": "card_unblocked",
            "actions_taken": [unblock_result],
            "summary": "The transaction has been verified as genuine. Your card has been unblocked "
                      "and you can continue using it normally.",
            "reference": unblock_result["reference"]
        }
    else:
        # Fraud confirmed - raise case, cancel card, issue new one
        fraud_result = raise_fraud_case(
            customer_id=customer_id,
            transaction_id=transaction_id,
            fraud_type=fraud_type or "unauthorized_transaction",
            description=description or "Customer confirmed transaction as fraudulent"
        )

        cancel_result = cancel_card(
            customer_id=customer_id,
            card_last_four=card_last_four,
            reason="Fraud confirmed - card compromised"
        )

        new_card_result = issue_new_card(
            customer_id=customer_id,
            express_delivery=True
        )

        return {
            "resolution_type": "fraud_confirmed",
            "actions_taken": [fraud_result, cancel_result, new_card_result],
            "summary": f"We have raised a fraud case ({fraud_result['case_reference']}), "
                      f"cancelled your compromised card ending in {card_last_four}, "
                      f"and ordered a new card ending in {new_card_result['new_card_last_four']} "
                      "which will arrive within 1-2 working days. "
                      "You should receive a provisional refund within 24-48 hours.",
            "case_reference": fraud_result["case_reference"],
            "new_card_last_four": new_card_result["new_card_last_four"]
        }

