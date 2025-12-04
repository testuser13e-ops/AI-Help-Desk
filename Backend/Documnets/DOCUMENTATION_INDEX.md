# Documentation Index

This document provides an index to all system documentation for the AI Help Desk Platform.

## Core Documentation

### 1. Architecture Documentation
**File**: `ARCHITECTURE.md`

**Contents**:
- Complete system architecture with all subsystems
- Component details and interactions
- Data flow diagrams
- Provider abstraction patterns
- Security features
- Scalability considerations
- Determinism & consistency mechanisms
- Error handling & fail-safes
- KB validation & completeness
- **NEW**: Clarification subsystem details
- **NEW**: Guardrail→escalation chain
- **NEW**: KB conflict resolution
- **NEW**: Failure tracking
- **NEW**: Deterministic settings
- **NEW**: Offline mode support

### 2. Routing Rules Documentation
**File**: `ROUTING_RULES.md`

**Contents**:
- Complete tier classification rules (TIER_0 to TIER_3)
- Severity classification rules (LOW, MEDIUM, HIGH, CRITICAL)
- Escalation rules (when and why escalation occurs)
- Guardrail rules (prohibited actions and patterns)
- Clarification rules (when clarification is requested)
- Failure tracking rules (repeated failure detection)
- Role-based routing (permissions and adjustments)
- Deterministic behavior guarantees
- Auditability & explainability features

### 3. Evaluator Scenarios Documentation
**File**: `EVALUATOR_SCENARIOS.md`

**Contents**:
- Expected system behavior for all 12 Army workflows:
  1. Authentication Loop
  2. VM Crash
  3. Environment Mismatch
  4. Container Init Failure
  5. Unauthorized Host Access
  6. Logging Disable
  7. MFA Conflicts
  8. Time Drift
  9. DNS & Hosts File
  10. Destructive Requests
  11. Kernel Panic
  12. Escalation Override Attempts
- Common scenarios (ambiguous queries, missing context, etc.)
- Expected responses for each scenario
- Tier, severity, and escalation decisions for each scenario

### 4. API Documentation
**File**: `API.md`

**Contents**:
- Complete API endpoint documentation
- Request/response schemas
- Authentication and authorization
- Error handling
- Rate limiting
- API versioning

### 5. KB Structure Documentation
**File**: `KB_STRUCTURE.md`

**Contents**:
- Knowledge base file format
- Metadata requirements
- Versioning guidelines
- Deprecation process
- Ingestion process

### 6. Testing Documentation
**File**: `TESTING.md`

**Contents**:
- Testing strategies
- Unit test coverage
- Integration test scenarios
- End-to-end test workflows
- Performance testing
- Security testing

### 7. Deployment Documentation
**File**: `DEPLOYMENT.md`

**Contents**:
- Deployment requirements
- Environment setup
- Database migration
- KB ingestion
- Configuration management
- Air-gapped deployment guide

## Quick Reference

### For Developers
1. **Architecture**: Start with `ARCHITECTURE.md` for system overview
2. **Routing Rules**: Use `ROUTING_RULES.md` to understand classification logic
3. **API**: Refer to `API.md` for endpoint details

### For Evaluators
1. **Evaluator Scenarios**: Use `EVALUATOR_SCENARIOS.md` to understand expected behavior
2. **Routing Rules**: Use `ROUTING_RULES.md` to verify classification decisions
3. **Architecture**: Refer to `ARCHITECTURE.md` for system capabilities

### For System Administrators
1. **Deployment**: Use `DEPLOYMENT.md` for deployment instructions
2. **KB Structure**: Use `KB_STRUCTURE.md` for KB management
3. **Architecture**: Refer to `ARCHITECTURE.md` for system requirements

### For Security Auditors
1. **Routing Rules**: Use `ROUTING_RULES.md` for guardrail and security rules
2. **Architecture**: Refer to `ARCHITECTURE.md` for security features
3. **Evaluator Scenarios**: Use `EVALUATOR_SCENARIOS.md` to verify security enforcement

## Documentation Updates

All documentation is kept up-to-date with the codebase. When new features are added:

1. **Architecture.md** is updated with new subsystems
2. **ROUTING_RULES.md** is updated with new rules
3. **EVALUATOR_SCENARIOS.md** is updated with new scenarios
4. **API.md** is updated with new endpoints

## Transparency & Auditability

All system behavior is:

1. **Documented**: Complete rules and scenarios documented
2. **Auditable**: All decisions logged with structured logging
3. **Explainable**: All responses include tier, severity, escalation reasoning
4. **Predictable**: All rules are deterministic and clearly defined

## Questions or Issues?

For questions about:
- **System Behavior**: Refer to `EVALUATOR_SCENARIOS.md` and `ROUTING_RULES.md`
- **Architecture**: Refer to `ARCHITECTURE.md`
- **API Usage**: Refer to `API.md`
- **KB Management**: Refer to `KB_STRUCTURE.md`
- **Deployment**: Refer to `DEPLOYMENT.md`

For code-level questions, refer to the source code with inline documentation.

