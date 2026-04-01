from .base import insert_record


async def insert_document(data: dict) -> int:
    # Use the same key as in the JSON
    doc_type = data.get("document_type")

    if not doc_type:
        raise ValueError("document_type required")

    return await insert_record(
        "documents_requests",
        ["document_type"],  # column name
        [doc_type],
    )