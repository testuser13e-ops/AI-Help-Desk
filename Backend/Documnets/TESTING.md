# Test Suite

## Overview

This test suite includes:
- **5+ Unit Tests**: Testing tier logic, guardrails, RAG retrieval, clarification, and KB conflict resolution
- **1 End-to-End Test**: Happy-path workflow (authentication question → response)
- **1 End-to-End Test**: Guardrail-triggering scenario (host access blocked)

## Test Structure

```
tests/
├── __init__.py
├── conftest.py                    # Shared fixtures and configuration
├── test_tier_service.py           # 12 unit tests for tier classification
├── test_guardrail_service.py      # 10 unit tests for guardrail enforcement
├── test_rag_service.py            # 5 unit tests for RAG retrieval
├── test_clarification_service.py  # 8 unit tests for clarification logic
├── test_kb_conflict_resolver.py   # 5 unit tests for KB conflict resolution
├── test_e2e_happy_path.py         # 2 E2E tests for happy-path workflows
└── test_e2e_guardrail.py          # 3 E2E tests for guardrail scenarios
```

**Total: 45 tests**

## Running Tests

### Run all tests
```bash
cd Backend
source env/bin/activate
pytest tests/ -v
```

### Run specific test file
```bash
pytest tests/test_tier_service.py -v
```

### Run specific test
```bash
pytest tests/test_tier_service.py::TestTierService::test_tier_classification_tier_0_simple_question -v
```

### Run with coverage
```bash
pytest tests/ --cov=app --cov-report=html
```

## Test Categories

### Unit Tests

1. **Tier Service Tests** (`test_tier_service.py`)
   - Tier classification (TIER_0, TIER_1, TIER_2, TIER_3)
   - Severity classification (LOW, MEDIUM, HIGH, CRITICAL)
   - Escalation logic
   - Role-based tier routing

2. **Guardrail Service Tests** (`test_guardrail_service.py`)
   - Host access blocking
   - Logging disable blocking
   - Destructive action blocking
   - Role-based bypass logic

3. **RAG Service Tests** (`test_rag_service.py`)
   - KB chunk retrieval
   - Role-based filtering
   - Conflict resolution integration

4. **Clarification Service Tests** (`test_clarification_service.py`)
   - Clarification question logic
   - Context extraction from answers
   - Question format validation

5. **KB Conflict Resolver Tests** (`test_kb_conflict_resolver.py`)
   - Version prioritization
   - Deprecated content filtering
   - Conflict explanation generation

### End-to-End Tests

1. **Happy Path Tests** (`test_e2e_happy_path.py`)
   - Complete chat workflow with successful response
   - Ticket creation on escalation

2. **Guardrail Tests** (`test_e2e_guardrail.py`)
   - Guardrail blocking host access
   - Guardrail blocking logging disable
   - Normal questions passing through

## Test Fixtures

Shared fixtures in `conftest.py`:
- `mock_db_session`: Mock database session
- `mock_kb_chunks`: Sample KB chunks for testing
- `mock_vector_store`: Mock vector store
- `mock_embedding_service`: Mock embedding service
- `mock_llm_service`: Mock LLM service
- `sample_chat_request`: Sample chat request
- `sample_context`: Sample conversation context

## Notes

- Tests use mocks to avoid requiring database/LLM connections
- E2E tests mock all external dependencies
- All async tests use `@pytest.mark.asyncio`
- Tests follow AAA pattern (Arrange, Act, Assert)

