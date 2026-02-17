# Sumble Advanced Query API

A FastAPI service that accepts advanced boolean queries (AND, OR, NOT) over job posts, filtering by `organization`, `tech`, and `job_function`.

## Running

```bash
docker compose up --build
```

The API will be available at `http://localhost:8000`.

## Query Format

Queries are AST-style JSON objects. Supported operators: `AND`, `OR`, `NOT`. Supported filter fields: `organization`, `tech`, `job_function`.

**Simple filter:**
```json
{"tech": "python"}
```

**AND:**
```json
{"AND": [{"organization": "apple"}, {"tech": "net"}]}
```

**OR:**
```json
{"OR": [{"job_function": "statistician"}, {"tech": "psql"}]}
```

**NOT:**
```json
{"NOT": {"organization": "apple"}}
```

**Nested:**
```json
{
  "AND": [
    {"NOT": {"organization": "apple"}},
    {"OR": [{"job_function": "statistician"}, {"tech": "psql"}]}
  ]
}
```

## Test Queries

### Query A — `organization: apple AND tech: .net`

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"AND": [{"organization": "apple"}, {"tech": "net"}]}'
```

### Query B — `NOT organization: apple AND (job_function: statistician OR tech: psql)`

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"AND": [{"NOT": {"organization": "apple"}}, {"OR": [{"job_function": "statistician"}, {"tech": "psql"}]}]}'
```

## Response Format

Each query returns up to 10 matching jobs:

```json
[
  {
    "id": 553333,
    "organization": "Apple",
    "technologies": ["net", "python", "sql"],
    "job_functions": ["software-engineer"],
    "datetime_pulled": "2022-11-07T12:08:51.573364Z"
  }
]
```
