"""Create and schedule a monthly property-management report."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


BASE_URL = "https://api.infrai.cc/v1"


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"Infrai request rejected ({status}): {code}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]

    def _request(self, method: str, path: str, body: dict[str, Any]) -> dict[str, Any]:
        payload = json.dumps(body).encode("utf-8")
        request = urllib.request.Request(
            BASE_URL + path,
            data=payload,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method=method,
        )
        for attempt in range(4):
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    status = response.status
                    headers = response.headers
                    raw = response.read()
            except urllib.error.HTTPError as error:
                status = error.code
                headers = error.headers
                raw = error.read()
            except urllib.error.URLError as error:
                if attempt == 3:
                    raise RuntimeError(f"Infrai transport failed: {error.reason}") from error
                time.sleep(2**attempt)
                continue

            envelope = json.loads(raw.decode("utf-8"))
            if status == 429 and attempt < 3:
                retry_after = headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 2**attempt
                time.sleep(delay)
                continue
            if not envelope.get("ok"):
                detail = envelope.get("error", {})
                raise InfraiError(detail.get("code", "request rejected"), detail, status)
            return envelope
        raise RuntimeError("Infrai request did not complete")

    def generate_pdf(self, markdown: str) -> dict[str, Any]:
        return self._request("POST", "/v1/pdf/generate", {
            "markdown": markdown,
            "page_size": "A4",
            "orientation": "portrait",
            "store": True,
        })

    def schedule_report(self, task_url: str, cron_expr: str = "0 7 1 * *") -> dict[str, Any]:
        return self._request("POST", "/v1/cron/create", {
            "cron_expr": cron_expr,
            "task": task_url,
        })


@dataclass(frozen=True)
class MaintenanceRequest:
    title: str
    status: str


@dataclass(frozen=True)
class TenantDocument:
    name: str
    expires_on: str | None


@dataclass(frozen=True)
class InspectionReminder:
    area: str
    due_on: str


@dataclass(frozen=True)
class PropertyMonth:
    property_name: str
    month: str
    requests: tuple[MaintenanceRequest, ...]
    documents: tuple[TenantDocument, ...]
    inspections: tuple[InspectionReminder, ...]


def report_markdown(month: PropertyMonth) -> str:
    open_requests = [item for item in month.requests if item.status != "closed"]
    expiring_docs = [item for item in month.documents if item.expires_on]
    lines = [f"# {month.property_name} - {month.month} report", "", "## Maintenance"]
    lines.extend(f"- {item.title}: {item.status}" for item in open_requests)
    lines.append("\n## Tenant documents")
    lines.extend(f"- {item.name}: review by {item.expires_on}" for item in expiring_docs)
    lines.append("\n## Inspection reminders")
    lines.extend(f"- {item.area}: due {item.due_on}" for item in month.inspections)
    return "\n".join(lines) + "\n"


def publish_monthly_report(month: PropertyMonth, client: InfraiClient, task_url: str) -> dict[str, Any]:
    pdf = client.generate_pdf(report_markdown(month))
    schedule = client.schedule_report(task_url)
    return {"pdf": pdf["data"], "schedule_job_id": schedule["data"]["job_id"]}


def main() -> None:
    month = PropertyMonth(
        property_name="Harbor View Apartments",
        month="2026-10",
        requests=(MaintenanceRequest("Leaking kitchen tap", "open"), MaintenanceRequest("Lobby light", "closed")),
        documents=(TenantDocument("Renter insurance", "2026-11-05"), TenantDocument("ID copy", None)),
        inspections=(InspectionReminder("Fire doors", "2026-10-15"),),
    )
    result = publish_monthly_report(month, InfraiClient(), "https://example.invalid/property-report")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
