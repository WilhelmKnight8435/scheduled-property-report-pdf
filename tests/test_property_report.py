from src.property_report import (
    InspectionReminder,
    MaintenanceRequest,
    PropertyMonth,
    TenantDocument,
    report_markdown,
)


def test_report_keeps_open_work_and_expiring_documents():
    month = PropertyMonth(
        "Harbor View Apartments",
        "2026-10",
        (MaintenanceRequest("Tap", "open"), MaintenanceRequest("Lamp", "closed")),
        (TenantDocument("Insurance", "2026-11-05"), TenantDocument("ID", None)),
        (InspectionReminder("Fire doors", "2026-10-15"),),
    )
    rendered = report_markdown(month)
    assert "Tap: open" in rendered
    assert "Lamp: closed" not in rendered
    assert "Insurance: review by 2026-11-05" in rendered
    assert "ID: review" not in rendered
