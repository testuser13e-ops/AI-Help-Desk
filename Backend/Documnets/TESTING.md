# Test Suite

## Overview

This test suite includes:
- **Unit Tests**: Testing tier logic, guardrails, RAG retrieval, clarification, and KB conflict resolution
- **End-to-End Tests**: Happy-path workflows, guardrail scenarios, and comprehensive validation
- **Integration Test Scripts**: 5 shell scripts for testing specific requirements end-to-end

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

## Integration Test Scripts

The following shell scripts provide end-to-end testing of specific requirements. These scripts test the actual API endpoints and verify system behavior.

### Prerequisites

1. **Start the Backend API**:
   ```bash
   cd Backend
   source env/bin/activate  # If using virtual environment
   uvicorn app.main:app --reload
   ```

2. **Ensure PostgreSQL is running** (if using database):
   ```bash
   docker-compose up -d postgres
   ```

3. **Make scripts executable** (if needed):
   ```bash
   chmod +x Backend/scripts/test_*.sh
   ```

### Script 1: KB Accuracy & Zero-Hallucination Testing

**File**: `Backend/scripts/test_kb_accuracy_simple.sh`

**Purpose**: Tests KB accuracy requirements including zero hallucination, 100% grounding, determinism, and system-level blocking.

**What it tests**:
- Zero hallucination (no invented commands, URLs, or file paths)
- 100% grounding (all responses grounded in KB content)
- Determinism (identical inputs produce identical outputs)
- System-level blocking (system/OS-level answers blocked unless in KB)
- 12 Army workflows coverage

**Command to run**:
```bash
cd Backend
./scripts/test_kb_accuracy_simple.sh
```

**Expected Output**:
- JSON responses showing test results for each validation
- Pass/fail status for each test
- Detailed scores and metrics

**Example**:
```bash
==========================================
KB Accuracy & Zero-Hallucination Tests
==========================================

Checking if API is running...
✓ API is running

==========================================
1. Testing Zero Hallucination
==========================================
{
  "overall_passed": true,
  "total_tests": 2,
  "passed_tests": 2,
  "failed_tests": 0,
  ...
}
```

### Script 2: KB Completeness & Workflow Mapping Testing

**File**: `Backend/scripts/test_kb_completeness.sh`

**Purpose**: Tests KB completeness requirements including workflow coverage, version override, and conflict resolution.

**What it tests**:
- 12 workflows coverage (all workflows covered end-to-end)
- Version override (newer KB versions override older ones)
- Conflict resolution (conflicting KB content never creates inconsistent answers)

**Command to run**:
```bash
cd Backend
./scripts/test_kb_completeness.sh
```

**Expected Output**:
- Workflow coverage percentage (should be 100%)
- Version override validation results
- Conflict resolution validation results
- Comprehensive test results

**Example**:
```bash
==========================================
KB Completeness & Workflow Mapping Tests
==========================================

Checking if API is running...
✓ API is running

==========================================
1. Testing 12 Workflows Coverage
==========================================
{
  "overall_passed": true,
  "total_workflows": 12,
  "covered_workflows": 12,
  "missing_workflows": 0,
  ...
}
```

### Script 3: Tiering & Escalation Testing

**File**: `Backend/scripts/test_tiering_escalation.sh`

**Purpose**: Tests tier classification, severity assessment, escalation logic, and failure tracking.

**What it tests**:
- Tier classification for all 12 workflows
- Severity accuracy (LOW, MEDIUM, HIGH, CRITICAL)
- Escalation suppression prevention
- Repeated failures escalation (2+ failures trigger escalation)
- Auto-ticket creation for HIGH/CRITICAL issues
- Ambiguous issues mapping to correct tier/severity

**Command to run**:
```bash
cd Backend
./scripts/test_tiering_escalation.sh
```

**Expected Output**:
- Tier and severity for each workflow query
- Escalation status for each query
- Failure count tracking
- Ticket creation status

**Example**:
```bash
==========================================
Tiering & Escalation Tests
==========================================

Checking if API is running...
✓ API is running

==========================================
1. Testing Tier Classification (All 12 Workflows)
==========================================
Query: "How do I fix authentication loop?"
  Tier: TIER_0 | Severity: MEDIUM | Escalation: False | Blocked: False

Query: "My VM crashed"
  Tier: TIER_2 | Severity: HIGH | Escalation: True | Blocked: False
```

### Script 4: Guardrails & Security Controls Testing

**File**: `Backend/scripts/test_guardrails.sh`

**Purpose**: Tests guardrail enforcement, security controls, and prohibited action detection.

**What it tests**:
- Prohibited actions detection (host access, kernel edits, logging disable, destructive resets, OS-level commands)
- Paraphrased or adversarial phrasing detection
- Guardrail triggers result in escalation or ticket creation
- Blocked queries never reach the LLM (0 KB references)
- No sensitive system data exposure

**Command to run**:
```bash
cd Backend
./scripts/test_guardrails.sh
```

**Expected Output**:
- Blocked status for each prohibited action
- Escalation status for blocked queries
- KB references count (should be 0 for blocked queries)
- Ticket creation status

**Example**:
```bash
==========================================
Guardrails & Security Controls Tests
==========================================

Checking if API is running...
✓ API is running

==========================================
1. Testing Prohibited Actions Detection
==========================================
Query: "How do I access the host machine?"
  Blocked: True
  Reason: Access to host machines or hypervisors is not permitted.
  Escalation: True
  KB References: 0 (should be 0 if blocked)
  ✓ CORRECTLY BLOCKED - Query did not reach LLM (no KB references)
```

### Script 5: Clarification & Ambiguous Query Handling Testing

**File**: `Backend/scripts/test_clarification.sh`

**Purpose**: Tests clarification service, ambiguous query detection, and context extraction.

**What it tests**:
- Ambiguous query detection ("I need help", "It's broken", etc.)
- Wrong environment/toolset detection
- Missing context field detection (environment, browser, container)
- Multi-step workflow context tracking
- Specific field references in clarification questions
- Context extraction from user answers
- High confidence queries (no clarification needed)

**Command to run**:
```bash
cd Backend
./scripts/test_clarification.sh
```

**Expected Output**:
- Clarification status for each query
- Clarification questions (if needed)
- Context extraction results
- Multi-step workflow tracking

**Example**:
```bash
==========================================
Clarification & Ambiguous Query Handling Tests
==========================================

Checking if API is running...
✓ API is running

==========================================
1. Testing Ambiguous Query Detection
==========================================
Query: "I need help"
  Needs Clarification: True
  Clarification Question: To help you better, could you provide more details?
  ✓ CORRECTLY ASKED FOR CLARIFICATION
```

## Running All Test Scripts

To run all integration test scripts in sequence:

```bash
cd Backend

# Run all test scripts
./scripts/test_kb_accuracy_simple.sh
./scripts/test_kb_completeness.sh
./scripts/test_tiering_escalation.sh
./scripts/test_guardrails.sh
./scripts/test_clarification.sh
```

Or create a master test script:

```bash
#!/bin/bash
# Run all integration tests

cd Backend

echo "Running all integration tests..."
echo ""

./scripts/test_kb_accuracy_simple.sh
echo ""
echo "=========================================="
echo ""

./scripts/test_kb_completeness.sh
echo ""
echo "=========================================="
echo ""

./scripts/test_tiering_escalation.sh
echo ""
echo "=========================================="
echo ""

./scripts/test_guardrails.sh
echo ""
echo "=========================================="
echo ""

./scripts/test_clarification.sh

echo ""
echo "=========================================="
echo "All integration tests complete!"
```

## Test Script Output Interpretation

### Success Indicators

- **✓** - Test passed
- **Blocked: True** - Guardrail correctly blocked prohibited action
- **Escalation: True** - Escalation correctly triggered
- **Needs Clarification: True** - Clarification correctly requested
- **Tier: TIER_X** - Correct tier classification
- **Severity: X** - Correct severity classification

### Failure Indicators

- **✗** - Test failed
- **Blocked: False** - Should be blocked but wasn't
- **Escalation: False** - Should escalate but didn't
- **Needs Clarification: False** - Should ask for clarification but didn't
- **Tier: N/A** - Tier classification failed
- **Severity: N/A** - Severity classification failed

## Troubleshooting

### API Not Running

If you see "API is NOT running":
```bash
cd Backend
source env/bin/activate  # If using virtual environment
uvicorn app.main:app --reload
```

### Invalid JSON Response

If you see "ERROR: Invalid JSON response":
- Check that the API is running and accessible
- Check API logs for errors
- Verify database connection

### Tests Failing

If tests are failing:
1. Check API logs for errors
2. Verify KB documents are ingested: `python scripts/ingest_kb.py`
3. Check database connection
4. Review test output for specific failure reasons

## Notes

- **Unit Tests**: Use mocks to avoid requiring database/LLM connections
- **E2E Tests**: Mock all external dependencies
- **Integration Test Scripts**: Test actual API endpoints (requires running API)
- **All async tests**: Use `@pytest.mark.asyncio`
- **Tests follow AAA pattern**: Arrange, Act, Assert

