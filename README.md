
# DarkAtlas-Asset-Management
=======
# DarkAtlas Asset Management — Track B (AI Applications)

A self-contained Asset Management API and LangChain-powered analysis layer built with FastAPI, PostgreSQL, and Gemini for the Buguard internship task. The implementation follows the Track B requirement for a minimal API with an import endpoint and a single `/analyze` endpoint using modes for the four required AI capabilities.

## Overview

This project models internet-facing assets such as domains, subdomains, services, certificates, and technologies, stores them in PostgreSQL, and exposes AI-driven analysis over that dataset. The analysis layer supports natural-language querying, risk scoring and summarization, automated enrichment and categorization, and natural-language report generation as required by Track B.

## Features

- Bulk asset import into PostgreSQL through `POST /import`.
- Minimal analysis API through `POST /analyze` with mode-based routing, which matches the task's allowed API shape.
- Natural-language asset query that translates user requests into structured filtering and returns grounded matches from the database.
- Risk assessment and concise summarization for a single asset or a group of assets.
- Automated enrichment that classifies assets by environment, category, and criticality while enriching metadata.
- Natural-language report generation over provided assets or subsets.
- Relationship-aware querying support for certificate-to-subdomain cases using the stored asset graph.

## Tech Stack

- Python
- FastAPI
- PostgreSQL
- SQLAlchemy
- LangChain
- Google Gemini
- Docker Compose

## API Design

The API is intentionally kept small because Track B asks for persistence in PostgreSQL with a minimal API surface.This implementation uses two main endpoints: `POST /import` for seeding the database and `POST /analyze` for all four AI capabilities through a `mode` field.

### Endpoints

| Endpoint | Method | Purpose |
|---------|--------|---------|
| `/import` | POST | Bulk import sample assets into PostgreSQL . |
| `/analyze` | POST | Run one of the four AI capabilities using a `mode` value. |

### Analyze Modes

| Mode | Purpose |
|------|---------|
| `query` | Translate natural language into structured asset filtering and return database-backed matches. |
| `risk` | Produce a risk assessment and a concise summary for an asset or group. |
| `enrich` | Classify a raw or imported asset by environment, category, and criticality and enrich metadata. |
| `report` | Generate a readable inventory and risk report over provided data. |

## Data Model

Track B shares the same domain model as the backend track, including assets and the relationships graph between them. Assets are stored in the `assets` table, and graph links such as `parent` and `covers` are stored in the `relationships` table so queries can reason over linked entities like certificates and subdomains.

### Asset fields

Each asset stores the core required fields from the task: `id`, `type`, `value`, `status`, `first_seen`, `last_seen`, `source`, `tags`, and `metadata`. The implementation uses PostgreSQL `ARRAY` for tags and `JSONB` for metadata to support flexible filtering and storage of type-specific details such as certificate expiry dates and service banners.

### Relationships

The relationship model stores `source_asset_id`, `target_asset_id`, and `rel_type`, which supports the task's graph-oriented domain such as subdomain-to-domain and certificate-to-subdomain links. This is used directly in relationship-aware query handling for cases like expired certificates on production subdomains.

## Setup

### Prerequisites

- Docker
- Docker Compose
- A Google Gemini API key

### Environment variables

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_google_gemini_api_key
DATABASE_URL=postgresql://postgres:postgres@db:5432/assets_db
```

A `.env.example` file should be committed, while real secrets must stay out of the repository.

### Run with Docker Compose

```bash
docker-compose up -d --build
```

After startup:

- FastAPI docs: `http://localhost:8080/docs`
- API root: `http://localhost:8080`

## How to Use

### 1. Import sample data

Example request to `POST /import`:

```json
[
  {
    "id": "a1",
    "type": "domain",
    "value": "example.com",
    "status": "active",
    "source": "scan",
    "tags": ["root"],
    "metadata": {}
  },
  {
    "id": "a2",
    "type": "subdomain",
    "value": "api.example.com",
    "status": "active",
    "source": "scan",
    "tags": ["prod"],
    "metadata": {},
    "parent": "a1"
  },
  {
    "id": "a3",
    "type": "certificate",
    "value": "CN=api.example.com",
    "status": "active",
    "source": "scan",
    "tags": [],
    "metadata": {
      "issuer": "Let's Encrypt",
      "expires": "2020-01-02"
    },
    "covers": "a2"
  },
  {
    "id": "a4",
    "type": "service",
    "value": "3389/tcp",
    "status": "active",
    "source": "scan",
    "tags": ["prod", "windows"],
    "metadata": {
      "port": 3389,
      "protocol": "tcp",
      "banner": "Remote Desktop Protocol"
    }
  }
]
```

### 2. Run analysis

#### Query mode

```json
{
  "mode": "query",
  "question": "Show me all production subdomains"
}
```

#### Risk mode

```json
{
  "mode": "risk",
  "assets": [
    {
      "id": "a3",
      "type": "certificate",
      "value": "CN=api.example.com",
      "status": "active",
      "source": "scan",
      "tags": [],
      "metadata": {
        "issuer": "Let's Encrypt",
        "expires": "2020-01-02"
      }
    },
    {
      "id": "a4",
      "type": "service",
      "value": "3389/tcp",
      "status": "active",
      "source": "scan",
      "tags": ["prod"],
      "metadata": {
        "port": 3389,
        "protocol": "tcp",
        "banner": "RDP"
      }
    }
  ]
}
```

#### Enrich mode

```json
{
  "mode": "enrich",
  "asset": {
    "id": "a2",
    "type": "subdomain",
    "value": "api.example.com",
    "status": "active",
    "source": "scan",
    "tags": ["prod"],
    "metadata": {}
  }
}
```

#### Report mode

```json
{
  "mode": "report",
  "assets": [
    {
      "id": "a2",
      "type": "subdomain",
      "value": "api.example.com",
      "status": "active",
      "source": "scan",
      "tags": ["prod"],
      "metadata": {}
    },
    {
      "id": "a3",
      "type": "certificate",
      "value": "CN=api.example.com",
      "status": "active",
      "source": "scan",
      "tags": [],
      "metadata": {
        "issuer": "Let's Encrypt",
        "expires": "2020-01-02"
      }
    }
  ]
}
```

## Design Decisions

### 1. Single analyze endpoint

Track B explicitly allows either one endpoint per capability or a single analyze endpoint with a mode. The single-endpoint design was chosen to keep the API surface small and aligned with the minimal API expectation.

### 2. Grounded query execution

The query mode does not let the model fabricate final results; instead, it translates natural language into structured query intent and the application returns matches from PostgreSQL. This design directly addresses the task requirement to guard against hallucinated assets and keep answers grounded in real data.

### 3. Relationship-aware query handling

Some user questions cannot be answered by filtering a flat asset table alone because the task's domain model includes links between assets such as certificates and subdomains. For this reason, relationship-aware logic was added for compound queries such as expired certificates on production subdomains using the stored `covers` relationship.

### 4. Idempotent import

The import flow updates existing assets by `id` instead of inserting duplicates, refreshes `last_seen`, merges tags, and merges metadata, which aligns with the idempotent import requirement in the task.

## Edge Cases Handled

The implementation handles repeated imports without creating duplicate records, which is one of the explicit edge cases in the task. It also merges conflicting tags and metadata conservatively, reuses the same stable asset ID, and preserves the relationship graph when known links such as `parent` and `covers` are present.

Natural-language analysis is grounded in actual stored data rather than free-form model invention, which addresses the AI-track hallucination requirement. Query handling also includes specific support for certificate expiry questions and certificate-to-subdomain relationship queries because certificate lifecycle dates are explicitly called out as an evaluation edge case.


>>>>>>> 40a8a16 (Uploading Files)
