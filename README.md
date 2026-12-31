# RevenueOS AI

RevenueOS is a sales workspace built with Next.js, React, TypeScript, FastAPI and SQLAlchemy. It combines lead research, qualification, outreach drafts and human approvals. You can run it locally with synthetic data or connect a search provider to discover public websites.

## Quick start

Install Git and Docker with Compose. Start Docker, then run these commands in a terminal.

```sh
git clone https://github.com/AzamAbbasi123889/RevenueOS-AI.git
cd RevenueOS-AI
docker compose up -d --build web
```

Compose starts PostgreSQL, Redis, the API and the web app. The first build downloads dependencies. Start the optional Celery worker and scheduler with `docker compose up -d --build worker scheduler`. Check progress with `docker compose logs -f api web`.

- [Dashboard](http://localhost:3000/app/dashboard) opens the seeded workspace directly.
- [Command Center](http://localhost:3000/app/command) creates research plans.
- [Approvals](http://localhost:3000/app/approvals) lets you review proposed actions.
- [Leads](http://localhost:3000/app/leads) shows scores, contacts and source links.
- [API documentation](http://localhost:8000/api/docs) lists request bodies and response formats.
- [Readiness check](http://localhost:8000/health/ready) checks backend availability.

Use `docker compose down` to stop the services while retaining the database volume. Development defaults grant local visitors owner access. Run on a trusted machine.

## Features

| Area | What you can do |
| --- | --- |
| Dashboard | Track leads, research, deals and activity across reporting periods. |
| Research | Submit a natural-language objective, inspect the proposed plan and approve or reject it. |
| Companies and contacts | Browse company profiles, source URLs, linked contacts and email verification status. |
| Leads | Search, filter by minimum score, import records, rescore leads and change stages. |
| Qualification | Inspect weighted scoring factors, evidence coverage, confidence and suggested next actions. |
| Sales pipeline | Create deals, change stages, track tasks and review meetings. |
| Outreach | Generate a first-touch draft for a linked email, review approvals and track messages. |
| Knowledge base | Upload documents and inspect indexed content. |
| Operations | Review activities, notifications, workflow executions, integration status, agent definitions and cost reporting. |

Some workspace pages are read-only views. The agent and automation catalogs describe available workflows. Provider-specific execution requires additional integration work.

## Run a research workflow

1. Enter a request such as `Find 5 SaaS companies in the United Kingdom` in Command Center.
2. Check the proposed scope in Approvals and approve the request.
3. Follow the result links to Leads. Review the evidence and rescore a lead if needed.
4. Use the draft action when a contact email is available. Review the message separately before any delivery.

Without a Tavily key, searches use stored companies. The demo labels synthetic records and can rescore existing leads without increasing the total.

With a Tavily key, new commands search the web after approval. The current implementation returns up to 20 candidate domains. Verify each company's location, industry and hiring activity against its source. Results can include directories and job boards. The app links a public role mailbox only when a matching address appears in the search excerpt. It does not verify deliverability.

## Configuration

Copy [.env.example](.env.example) to a private local `.env` for Compose. Replace sample passwords and secrets. Keep the PostgreSQL password and connection URL consistent. Never put provider secrets in browser configuration.

| Setting | Purpose |
| --- | --- |
| `APP_ENV=development`, `APP_MODE=demo` | Local access without login. |
| `DEMO_SEED_ON_START=true` | Initialize the demo workspace. |
| `DATABASE_URL` | SQLAlchemy connection string for direct API startup. Compose builds its own PostgreSQL URL. |
| `FRONTEND_ORIGIN` | Browser origin allowed by the API. |
| `NEXT_PUBLIC_API_BASE_URL` | Browser-facing API base URL. Rebuild the frontend after changing it. |
| `TAVILY_API_KEY` | Enable live discovery for newly submitted commands. |
| `GEMINI_API_KEY`, `GROQ_API_KEY` | Configure optional model adapters. The default research flow uses rule-based scoring. |
| `FIRECRAWL_API_KEY` | Report integration configuration. Website scraping is separate from discovery. |
| `REVENUEOS_AUTOMATION_KEY` | Authenticate automation callbacks. |
| `SMTP_ENABLED` | Enable sandbox delivery through Mailpit in Compose. |

After changing provider settings, run `docker compose up -d api`. Submit a fresh command because existing approvals retain their original operation.

## Development without Docker

Use Python 3.12 or 3.13 and Node.js 22. From the repository root, create and activate a Python environment.

```sh
python -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1` instead of the source command.

```sh
cd apps/api
python -m pip install -e ".[dev,documents]"
python -m uvicorn app.main:app --reload --port 8000
```

Direct startup uses SQLite in the API directory by default. Set environment variables in the process before starting Uvicorn. The API does not automatically load the root dotenv file.

In a second terminal, from the repository root, run

```sh
cd apps/web
npm install
npm run dev -- --hostname 127.0.0.1
```

## Database and deployment

The API creates missing tables at startup. The [PostgreSQL schema](database/supabase-schema.sql) provides the same structure for a fresh Supabase project. Run it once in the SQL Editor before importing records. It enables row-level security. Use a server-side PostgreSQL connection with appropriate permissions.

For a standalone API deployment, build [the API Dockerfile](apps/api/Dockerfile) with `apps/api` as the build context. Set `DATABASE_URL` to the PostgreSQL connection string using the `postgresql+psycopg://` scheme. Set `FRONTEND_ORIGIN` to the deployed web origin and configure the public API URL at frontend build time. The container listens on port 8000.

Production mode requires authentication. The bundled web client currently targets local demo access. Implement a signed-in client before publishing a shared dashboard. Keep demo access private. Set unique signing and automation secrets and disable demo seeding for production.

## Neo4j Aura

Configure `NEO4J_URI` with the secure Aura URI, plus `NEO4J_USERNAME`, `NEO4J_PASSWORD` and `NEO4J_DATABASE`. The API syncs non-synthetic leads at startup and after research approvals. It stores company domains, scores and contact IDs. The relational database holds the full records.

Run this query in Aura to inspect the graph.

```cypher
MATCH (l:Lead)-[r:FOR_COMPANY]->(c:Company)
OPTIONAL MATCH (l)-[s:HAS_CONTACT]->(p:Contact)
RETURN l, r, c, s, p
```

## n8n callbacks

The [workflow templates](automation/n8n/workflows) cover 25 triggers for research, outreach, approvals, CRM, reporting and maintenance. They send event receipts to the API. Add provider nodes to perform external actions.

1. Import a template into n8n. Leave it unpublished while testing.
2. Configure the callback URL using the API base address and the template's endpoint path. For n8n Cloud, use a reachable HTTPS hostname.
3. Configure an HTTP header credential named `X-Automation-Key` with the same secret as the backend. Replace local environment expressions when using cloud credentials.
4. For webhook workflows, listen for a test event and post a JSON payload containing the workspace ID. Check the callback response and workflow execution history.
5. Protect the trigger, publish the workflow and use the production webhook URL.

## Tests and contribution

Run `python -m pytest` inside `apps/api` with development dependencies installed and live provider keys unset. Run `npm run typecheck`, `npm run lint` and `npm run build` inside `apps/web`.

Open an issue with steps to reproduce a problem or submit a pull request with a focused change and verification notes. Use synthetic examples in public reports.

## License

Released under the [MIT License](LICENSE).
