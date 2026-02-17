# Advanced Query API Implementation Plan

**Following Cursor Rules**: This implementation adheres to the development.mdc rules including functional/declarative programming, minimal changes, early return error handling, and using 'uv add' for package management.

## Database Schema Understanding

The database has the following structure:

- **job_posts**: Main table (89,397 records) with `id`, `organization_id`, `datetime_pulled`
- **organizations**: Organization details with `id`, `name`, `slug`
- **tech**: Technology lookup table with `id`, `name`, `slug`
- **job_functions**: Job function lookup table with `id`, `name`, `slug`
- **job_posts_tech**: Many-to-many junction table linking job posts to technologies
- **job_posts_job_functions**: Many-to-many junction table linking job posts to job functions

Query matching will be done using:

- `organization`: Match against `organizations.name` (case-insensitive)
- `tech`: Match against `tech.slug` (case-insensitive)
- `job_function`: Match against `job_functions.slug` (case-insensitive)

## Query Format (AST-Style)

The API will accept queries in this format:

```json
{
  "AND": [{ "tech": "python" }, { "tech": "sql" }]
}
```

Other examples:

- Simple filter: `{"tech": "python"}`
- OR clause: `{"OR": [{"tech": "python"}, {"tech": "java"}]}`
- NOT clause: `{"NOT": {"organization": "apple"}}`
- Complex nested: `{"AND": [{"NOT": {"organization": "apple"}}, {"OR": [{"job_function": "statistician"}, {"tech": "psql"}]}]}`

## Implementation Architecture

### 1. Core Components

**[app/main.py](app/main.py)** - FastAPI application entry point

- Define `/query` POST endpoint
- Handle request/response models
- **Early return error handling** (validate input first, handle errors at function start)
- Limit results to 10 jobs
- Use descriptive variable names (e.g., `is_valid_query`, `has_results`)

**[app/query_parser.py](app/query_parser.py)** - Query parsing and SQL generation

- **Pure functions** for parsing AST-style query JSON into SQL WHERE clauses
- Recursive parser for nested AND/OR/NOT operations (functional approach)
- Generate optimized PostgreSQL queries with CTEs for better performance
- Early returns for invalid queries

**[app/database.py](app/database.py)** - Database connection management

- Use `asyncpg` for async PostgreSQL connections
- Connection pooling for performance
- Database client initialization from environment variables
- **Proper error handling with early returns**

**[app/models.py](app/models.py)** - Pydantic models

- Request schema validation
- Response schema for job results
- Type hints for all fields

### 2. SQL Query Strategy

For performance (< 30s requirement), the query will:

1. Create CTEs (Common Table Expressions) for each filter type:

- `tech_jobs`: Job post IDs matching tech filters
- `org_jobs`: Job post IDs matching organization filters
- `func_jobs`: Job post IDs matching job function filters

2. Use set operations (INTERSECT, UNION, EXCEPT) to combine filters based on AND/OR/NOT logic
3. Final SELECT joins filtered job post IDs with details:

- Job post ID
- Organization name
- Technologies (aggregated list)
- Job functions (aggregated list)
- Date pulled

4. Add indexes consideration in query design (use existing indexes on foreign keys)

### 3. Docker Configuration

**[Dockerfile](Dockerfile)** - Python 3.11 slim image

- Use `uv` for dependency management in Docker
- Copy application code
- Expose port 8000
- Run with uvicorn

**[docker-compose.yml](docker-compose.yml)** - Already provided structure

- Database service with health check
- Application service depending on database health
- Environment variables for PostgreSQL connection

**[pyproject.toml](pyproject.toml)** - Project configuration (uv format)

- FastAPI
- uvicorn[standard]
- asyncpg
- pydantic

### 4. Test Queries

The implementation must satisfy:

**Query A**: `organization: apple AND tech: .net`

```json
{
  "AND": [{ "organization": "apple" }, { "tech": "net" }]
}
```

**Query B**: `NOT organization: apple AND (job_function: statistician OR tech: psql)`

```json
{
  "AND": [
    { "NOT": { "organization": "apple" } },
    { "OR": [{ "job_function": "statistician" }, { "tech": "psql" }] }
  ]
}
```

### 5. Testing Approach

- Use `curl` commands to test both required queries
- Verify response time < 30s for query A
- Validate JSON response structure
- Check that results are correctly filtered

## Implementation Steps

1. ~~**Clarify approach and create structure**~~ ✅

- Use `uv` for Python package management
- Functional programming approach for parsers
- Early return pattern for error handling

2. ~~**Setup project with uv**~~ ✅

- Initialize Python project with uv
- Add FastAPI, asyncpg, uvicorn dependencies

3. ~~**Implement database module** (functional approach)~~ ✅

- Connection pooling with asyncpg
- Environment variable configuration

4. ~~**Build query parser** (pure functions, minimal changes)~~ ✅

- Recursive AST parsing
- SQL generation with CTEs

5. ~~**Create FastAPI endpoint** (early returns, descriptive names)~~ ✅

- Request validation at start
- Error handling with early returns
- Happy path last

6. **Docker configuration**

- Dockerfile with uv support
- docker-compose.yml update

7. **Test and validate**

- Both required curl commands
- Performance verification (< 30s)

8. **Documentation and packaging**

- README with curl examples
- Zip for submission

## Key Architectural Decisions (Aligned with Cursor Rules)

### Functional Programming Approach

- Use `def` for all functions with type hints
- Pure functions where possible (query_parser.py)
- Avoid unnecessary classes (only Pydantic models needed)

### Error Handling Pattern

```python
async def query_jobs(query: dict) -> list:
    # Handle errors and edge cases first
    if not query:
        return []

    if not is_valid_query_structure(query):
        raise ValueError("Invalid query structure")

    # Happy path last
    results = await execute_query(query)
    return results
```

### File Naming Convention

- Lowercase with underscores: `query_parser.py`, `database.py`
- Descriptive names: `is_valid_query`, `has_results`, `get_connection_pool`

## Performance Considerations

- Use asyncpg connection pooling (5-10 connections)
- Leverage PostgreSQL's query planner with CTEs
- Limit results to 10 to accelerate response
- Use EXPLAIN ANALYZE during development to optimize queries
- Consider case-insensitive matching with indexes
