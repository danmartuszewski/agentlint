NEXT_STATUS = {
    "requested": "insured",
    "insured": "packed",
    "packed": "shipped",
    "shipped": "returned",
}


def advance(status: str) -> str:
    """Move a loan one step on. See docs/loans.md for the reason behind the order."""
    if status not in NEXT_STATUS:
        raise ValueError(f"a loan that is {status} has no next step")
    return NEXT_STATUS[status]
