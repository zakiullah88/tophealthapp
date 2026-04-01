from database.repository.appointments import insert_appointment
from database.repository.monitoring import insert_monitoring
from database.repository.lab_orders import insert_lab_order
from database.repository.refills import insert_medicine_refill
from database.repository.referrals import insert_referral
from database.repository.documents import insert_document
from database.repository.patient_statements import insert_patient_statement
from database.repository.clinical import insert_clinical


INSERT_FN = {
    "appointments": insert_appointment,
    "monitoring_requests": insert_monitoring,
    "lab_orders": insert_lab_order,
    "patient_statements": insert_patient_statement,
    "medicine_refills": insert_medicine_refill,
    "referrals": insert_referral,
    "clinical_requests": insert_clinical,
    "documents_requests": insert_document,
}


async def insert_request(table: str, data: dict) -> int:
    fn = INSERT_FN.get(table)

    if not fn:
        raise ValueError(f"Unknown table: {table}")

    return await fn(data)