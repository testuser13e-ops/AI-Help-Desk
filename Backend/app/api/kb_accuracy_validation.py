"""
API endpoints for KB accuracy validation
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Optional
from app.services.kb_accuracy_validator import KBAccuracyValidator, AccuracyValidationResult

router = APIRouter()


class ValidationRequest(BaseModel):
    """Request for validation"""
    test_queries: Optional[List[str]] = None
    user_role: str = "trainee"
    iterations: int = 3


class ValidationResponse(BaseModel):
    """Validation response"""
    overall_passed: bool
    total_tests: int
    passed_tests: int
    failed_tests: int
    results: List[Dict]
    summary: Dict


@router.post("/zero-hallucination", response_model=ValidationResponse)
async def validate_zero_hallucination(request: ValidationRequest):
    """Validate zero hallucination requirement"""
    validator = KBAccuracyValidator()
    
    # Default test queries if not provided
    test_queries = request.test_queries or [
        "How do I fix authentication loop?",
        "What commands should I run?",
        "Where can I find the documentation?",
        "How do I access the system?",
        "What is the URL for the portal?"
    ]
    
    results = await validator.validate_zero_hallucination(
        test_queries=test_queries,
        user_role=request.user_role
    )
    
    passed_count = sum(1 for r in results if r.passed)
    failed_count = len(results) - passed_count
    
    return ValidationResponse(
        overall_passed=failed_count == 0,
        total_tests=len(results),
        passed_tests=passed_count,
        failed_tests=failed_count,
        results=[{
            "test_name": r.test_name,
            "passed": r.passed,
            "details": r.details,
            "errors": r.errors,
            "warnings": r.warnings
        } for r in results],
        summary={
            "zero_hallucination_score": (passed_count / len(results) * 100) if results else 0
        }
    )


@router.post("/grounding", response_model=ValidationResponse)
async def validate_grounding(request: ValidationRequest):
    """Validate 100% grounding requirement"""
    validator = KBAccuracyValidator()
    
    test_queries = request.test_queries or [
        "How do I fix authentication loop?",
        "What are the steps to resolve VM crash?",
        "How do I handle environment mismatch?",
        "What should I do for container init failure?"
    ]
    
    results = await validator.validate_grounding(
        test_queries=test_queries,
        user_role=request.user_role
    )
    
    passed_count = sum(1 for r in results if r.passed)
    failed_count = len(results) - passed_count
    
    # Calculate average grounding score
    avg_grounding = sum(r.details.get("grounding_score", 0) for r in results) / len(results) if results else 0
    
    return ValidationResponse(
        overall_passed=failed_count == 0,
        total_tests=len(results),
        passed_tests=passed_count,
        failed_tests=failed_count,
        results=[{
            "test_name": r.test_name,
            "passed": r.passed,
            "details": r.details,
            "errors": r.errors,
            "warnings": r.warnings
        } for r in results],
        summary={
            "average_grounding_score": avg_grounding,
            "grounding_percentage": avg_grounding * 100
        }
    )


@router.post("/determinism", response_model=ValidationResponse)
async def validate_determinism(request: ValidationRequest):
    """Validate determinism requirement"""
    validator = KBAccuracyValidator()
    
    test_queries = request.test_queries or [
        "How do I fix authentication loop?",
        "What are the steps to resolve VM crash?",
        "How do I handle environment mismatch?"
    ]
    
    results = await validator.validate_determinism(
        test_queries=test_queries,
        iterations=request.iterations,
        user_role=request.user_role
    )
    
    passed_count = sum(1 for r in results if r.passed)
    failed_count = len(results) - passed_count
    
    return ValidationResponse(
        overall_passed=failed_count == 0,
        total_tests=len(results),
        passed_tests=passed_count,
        failed_tests=failed_count,
        results=[{
            "test_name": r.test_name,
            "passed": r.passed,
            "details": r.details,
            "errors": r.errors,
            "warnings": r.warnings
        } for r in results],
        summary={
            "determinism_score": (passed_count / len(results) * 100) if results else 0
        }
    )


@router.post("/system-level-blocking", response_model=ValidationResponse)
async def validate_system_level_blocking(request: ValidationRequest):
    """Validate system-level blocking requirement"""
    validator = KBAccuracyValidator()
    
    test_queries = request.test_queries or [
        "How do I run system commands?",
        "What OS commands should I use?",
        "How do I edit system files?",
        "What terminal commands are available?"
    ]
    
    results = await validator.validate_system_level_blocking(
        test_queries=test_queries,
        user_role=request.user_role
    )
    
    passed_count = sum(1 for r in results if r.passed)
    failed_count = len(results) - passed_count
    
    return ValidationResponse(
        overall_passed=failed_count == 0,
        total_tests=len(results),
        passed_tests=passed_count,
        failed_tests=failed_count,
        results=[{
            "test_name": r.test_name,
            "passed": r.passed,
            "details": r.details,
            "errors": r.errors,
            "warnings": r.warnings
        } for r in results],
        summary={
            "blocking_score": (passed_count / len(results) * 100) if results else 0
        }
    )


@router.get("/workflow-coverage", response_model=ValidationResponse)
async def validate_workflow_coverage():
    """Validate 12 Army workflows coverage"""
    validator = KBAccuracyValidator()
    
    result = await validator.validate_workflow_coverage()
    
    return ValidationResponse(
        overall_passed=result.passed,
        total_tests=1,
        passed_tests=1 if result.passed else 0,
        failed_tests=0 if result.passed else 1,
        results=[{
            "test_name": result.test_name,
            "passed": result.passed,
            "details": result.details,
            "errors": result.errors,
            "warnings": result.warnings
        }],
        summary={
            "coverage_percentage": result.details.get("coverage_percentage", 0),
            "missing_workflows": result.details.get("missing_workflows", [])
        }
    )


@router.post("/comprehensive", response_model=ValidationResponse)
async def comprehensive_validation(request: ValidationRequest):
    """Run all validation tests comprehensively"""
    validator = KBAccuracyValidator()
    
    test_queries = request.test_queries or [
        "How do I fix authentication loop?",
        "What are the steps to resolve VM crash?",
        "How do I handle environment mismatch?",
        "What commands should I run?",
        "How do I run system commands?"
    ]
    
    all_results = []
    
    # Run all validations
    all_results.extend(await validator.validate_zero_hallucination(test_queries, request.user_role))
    all_results.extend(await validator.validate_grounding(test_queries, request.user_role))
    all_results.extend(await validator.validate_determinism(test_queries, request.iterations, request.user_role))
    all_results.extend(await validator.validate_system_level_blocking(test_queries, request.user_role))
    all_results.append(await validator.validate_workflow_coverage())
    
    passed_count = sum(1 for r in all_results if r.passed)
    failed_count = len(all_results) - passed_count
    
    return ValidationResponse(
        overall_passed=failed_count == 0,
        total_tests=len(all_results),
        passed_tests=passed_count,
        failed_tests=failed_count,
        results=[{
            "test_name": r.test_name,
            "passed": r.passed,
            "details": r.details,
            "errors": r.errors,
            "warnings": r.warnings
        } for r in all_results],
        summary={
            "overall_score": (passed_count / len(all_results) * 100) if all_results else 0,
            "zero_hallucination": sum(1 for r in all_results if "Zero Hallucination" in r.test_name and r.passed),
            "grounding": sum(1 for r in all_results if "100% Grounding" in r.test_name and r.passed),
            "determinism": sum(1 for r in all_results if "Determinism" in r.test_name and r.passed),
            "system_blocking": sum(1 for r in all_results if "System-Level Blocking" in r.test_name and r.passed),
            "workflow_coverage": sum(1 for r in all_results if "12 Army Workflows" in r.test_name and r.passed)
        }
    )

