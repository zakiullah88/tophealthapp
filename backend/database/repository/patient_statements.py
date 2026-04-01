from .base import insert_record


async def insert_patient_statement(data: dict) -> int:
    """
    Insert a patient statement request.
    """

    name = data.get("month")

    if not name:
        raise ValueError("month is required")

    return await insert_record(
        "patient_statements",
        ["month"],
        [name],
    )