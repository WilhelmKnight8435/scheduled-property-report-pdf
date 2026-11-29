# A monthly property report that reaches the archive on schedule

This small service turns a month's maintenance requests, tenant documents, and inspection reminders into Markdown, then asks Infrai to generate and store the PDF. The same `INFRAI_API_KEY` and `https://api.infrai.cc/v1` base URL cover both PDF generation and the monthly cron entry, so the report has a concrete archive step and a scheduled trigger.

## The working path

The entry point is [`src/property_report.py`](src/property_report.py). `PropertyMonth` is the input a property manager can assemble from an existing system. `report_markdown` makes the business choice visible: closed maintenance work and documents without an expiry date stay out of the action lists. `publish_monthly_report` sends the resulting Markdown to `pdf.generate` with `store: true`, then creates a cron task for the same report URL.

Run the deterministic decision test from the repository root:

```bash
pytest -q tests/test_property_report.py
```

The test input contains one open request, one closed request, one expiring document, and one document without an expiry date. The expected result includes the open request and expiring document, while omitting the closed request and undated document.

To run the example against Infrai, export the key and execute:

```bash
export INFRAI_API_KEY="your-key"
python3 src/property_report.py
```

The response prints the generated PDF data and the scheduler's `job_id`. The task URL in `main` is the endpoint your deployed service should expose; replace it with that public route before scheduling the first real property.

## Moving off the incumbent

The cutover is deliberately small. First, run the local test and compare one generated report with the incumbent Puppeteer output. Next, deploy the report route with the same property input and confirm the archived PDF plus scheduler `job_id`. Finally, switch the monthly job to the new route after the comparison is signed off.

For rollback, point the cron task back to the incumbent report route, keep the generated archive for the month, and leave the input mapping unchanged. That keeps the next comparison repeatable while the migration is reviewed.

## Request boundary

`InfraiClient` reads the envelope before interpreting HTTP status, surfaces a rejected business response as `InfraiError`, and waits with exponential backoff when the service asks for a retry. It uses explicit `POST` methods and a Bearer header assembled from the environment. No SDK is needed for this example; the boundary is a plain HTTP call.

## Production notes: Scheduled Property Report PDF

Above is the happy path. The production checklist: The details below apply to Scheduled Property Report PDF.

**Account & key**

**Scheduled Property Report PDF:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Scheduled Property Report PDF: Scheduled / background work**
- **Scheduled Property Report PDF:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Scheduled Property Report PDF:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.

**Scheduled Property Report PDF: PDF**
- **Scheduled Property Report PDF:** Generation draws on credit; large/complex documents cost more — watch `GET /v1/account/usage`.
