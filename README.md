# AI-Powered IT Asset Management System

A production-ready AI-powered IT Asset Management System (EASM & ITAM) built with Python 3.12, FastAPI, PostgreSQL, SQLAlchemy 2.0, Alembic, Pydantic v2, and LangChain.

---

## Clean Architecture Overview

The project is structured according to Clean Architecture and SOLID principles.

```mermaid
graph TD
    User([User / Client])
    Router[API Routers / Controllers]
    Service[Business Services]
    Repo[Database Repositories]
    DB[(PostgreSQL Database)]
    AI[LangChain / OpenAI]

    User -->|HTTP Request| Router
    Router -->|Calls| Service
    Service -->|Uses| Repo
    Service -->|Configures & Invokes| AI
    Repo -->|Executes SQL| DB
```

### Folder Explanations

```
asset-management-ai/
├── app/
│   ├── ai/                  # LangChain model wrappers, prompt templates, and LCEL chains
│   │   ├── llm.py           # ChatOpenAI wrapper initialization
│   │   ├── prompts.py       # Centralized PromptTemplates for all AI features
│   │   └── chains.py        # Executable RunnableSequence definitions (LCEL)
│   │
│   ├── api/                 # FastAPI controllers and route mapping
│   │   ├── import_router.py # Bulk ingestion endpoints (accepts body / file uploads)
│   │   ├── query_router.py  # Natural language search endpoint
│   │   ├── risk_router.py   # Security vulnerability assessment endpoint
│   │   ├── categorize_router.py # Asset metadata and tag enrichment endpoint
│   │   └── report_router.py # Executive Markdown & JSON summary report endpoint
│   │
│   ├── core/                # System settings and global dependencies
│   │   ├── config.py        # Pydantic Settings env loader
│   │   └── logging.py       # Structured terminal logger setup
│   │
│   ├── database/            # Database engine and sessions
│   │   ├── database.py      # SQLAlchemy connection pool definition
│   │   └── session.py       # Dependency session providers (get_db)
│   │
│   ├── models/              # Declarative SQLAlchemy domain mapping models
│   │   ├── base.py          # Unified metadata Base
│   │   ├── asset.py         # Asset & Tag models (with indexes & check constraints)
│   │   └── relationship.py  # Self-referencing directional connection mapping
│   │
│   ├── repositories/        # Database access layer (CRUD queries encapsulation)
│   │   ├── asset_repository.py
│   │   └── relationship_repository.py
│   │
│   ├── schemas/             # Pydantic v2 data validation schemas
│   │   ├── asset.py
│   │   ├── relationship.py
│   │   ├── import_schema.py
│   │   └── ai_schema.py
│   │
│   └── services/            # Pure Business logic and transactional pipelines
│       ├── asset_service.py
│       ├── import_service.py
│       ├── relationship_service.py
│       └── ai_service.py
```

## Dataset

> [!NOTE]
> Since the sample dataset was not provided, I created a representative dataset based on the schema and examples in the assessment document.

- The generated dataset ([sample_assets.json](file:///home/anwar/Projects/asset-management-ai/sample_data/sample_assets.json)) strictly follows the official asset schema.
- It contains representative domains, subdomains, IP addresses, services, certificates, technologies, relationships, tags, and metadata.
- This dataset is intended only for demonstration and evaluation purposes.

---

## Environment Variables

Configure these settings inside your `.env` file at the root:

| Variable | Description | Default |
| :--- | :--- | :--- |
| `PROJECT_NAME` | The title displayed on Swagger docs | `AI Asset Management System` |
| `ENV` | Environment state (`development`, `production`, `test`) | `development` |
| `LOG_LEVEL` | Logging verbosity (`DEBUG`, `INFO`, `WARNING`, `ERROR`) | `INFO` |
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://postgres:postgres@db:5432/asset_management` |
| `OPENAI_API_KEY` | OpenAI API Auth Secret Key | `mock-key-for-skeleton` |
| `OPENAI_MODEL` | OpenAI Model version | `gpt-4o` |

---

## Docker Setup

Spin up the database and FastAPI server using Docker Compose:

```bash
docker compose up -d
```

Apply database migrations:

```bash
docker compose exec web alembic upgrade head
```

Run tests inside the container environment:

```bash
docker compose exec web sh -c "PYTHONPATH=. pytest"
```

---

## Example API Requests & Responses

### 1. Ingest Data (`POST /api/v1/import/`)

**Request Payload:**
```json
{
  "assets": [
    {
      "id": "11111111-1111-1111-1111-111111111111",
      "type": "domain",
      "value": "my-app.com",
      "status": "stale",
      "source": "manual",
      "metadata_json": {"owner": "Finance"},
      "tags": ["deprecated"]
    }
  ]
}
```

**Response Payload (Idempotency Audit):**
```json
{
  "total_records": 1,
  "imported": 1,
  "updated": 0,
  "skipped": 0,
  "validation_errors": []
}
```

---

### 2. Natural Language Query (`POST /api/v1/query/`)

**Request Payload:**
```json
{
  "query": "Show me active domains"
}
```

**Response Payload:**
```json
{
  "query": "Show me active domains",
  "result_summary": "Found 1 asset(s). Applied filters: Filter for active domains.",
  "matched_assets": [
    {
      "id": "11111111-1111-1111-1111-111111111111",
      "type": "domain",
      "value": "my-app.com",
      "status": "active",
      "source": "manual",
      "metadata_json": {"owner": "Finance"},
      "tags": [{"id": "...", "name": "deprecated"}]
    }
  ]
}
```

---

### 3. Risk Assessment (`POST /api/v1/risk/`)

**Request Payload:**
```json
{
  "asset_id": "11111111-1111-1111-1111-111111111111"
}
```

**Response Payload:**
```json
{
  "asset_id": "11111111-1111-1111-1111-111111111111",
  "risk_level": "Medium",
  "risk_score": 5.0,
  "explanation": "Asset has a deprecated tag and is currently configured as a stale resource.",
  "recommended_actions": [
    "Audit domain usage and archive if obsolete.",
    "Verify TLS configuration certificates."
  ]
}
```

---

### 4. Categorization & Enrichment (`POST /api/v1/categorize/`)

**Request Payload:**
```json
{
  "asset_id": "11111111-1111-1111-1111-111111111111"
}
```

**Response Payload:**
```json
{
  "asset_id": "11111111-1111-1111-1111-111111111111",
  "environment": "Production",
  "category": "DNS Domain",
  "criticality": "High",
  "suggested_metadata": {
    "provider": "Route53"
  },
  "reasoning": "Main business domain under active usage."
}
```
*(This triggers database updates, updating metadata and adding the environment tag `production` to the asset.)*

---

### 5. Reporting (`POST /api/v1/report/`)

**Request Payload:**
```json
{
  "type": "domain"
}
```

**Response Payload:**
```json
{
  "markdown": "# Executive Asset Summary Report\n\n## Executive Summary\n...",
  "json_data": {
    "total_assets": 1,
    "counts_by_type": {"domain": 1},
    "counts_by_status": {"active": 1},
    "total_relationships": 0,
    "relationships_by_type": {},
    "expired_certificates": [],
    "exposed_services": [],
    "outdated_technologies": [],
    "high_risk_assets_under_review": []
  }
}
```

---

## Example Prompt Templates

Prompts are designed to take advantage of Pydantic parsing features:

- **Categorization Prompt**: Takes the asset value, type, tags, and current metadata, instructing the LLM to output environment classification (`Production`, `Staging`, `Development`, `Unknown`), criticality levels, and inferred metadata.
- **Reporting Prompt**: Takes computed database statistics as a JSON block, forcing the LLM to synthesize Markdown reports and actionable recommendations strictly using the provided context. This guarantees counts and inventories are mathematically accurate.
