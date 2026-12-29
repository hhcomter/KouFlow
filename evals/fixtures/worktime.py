from datetime import datetime

def minutes(start, end):
    """Existing contract: total elapsed whole minutes; naive ISO datetimes."""
    a = datetime.fromisoformat(start)
    b = datetime.fromisoformat(end)
    if b < a:
        raise ValueError("end before start")
    return int((b-a).total_seconds() // 60)
