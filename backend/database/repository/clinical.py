from .base import insert_record


async def insert_clinical(data: dict) -> int:
    """
    Insert a clinical request.
    """

    details = data.get("details")

    if not details:
        raise ValueError("details is required")

    return await insert_record(
        "clinical_requests",
        ["details"],
        [details],
    )