"""
API endpoints for KB completeness validation
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Optional
from app.services.kb_completeness_validator import (
    KBCompletenessValidator,
    WorkflowCoverageResult,
    VersionOverrideResult,
    ConflictResolutionResult
)

router = APIRouter()


class CompletenessValidationResponse(BaseModel):
    """Completeness validation response"""
    overall_passed: bool
    total_workflows: int
    covered_workflows: int
    missing_workflows: int
    workflow_coverage: List[Dict]
    version_override_results: List[Dict]
    conflict_resolution_results: List[Dict]
    summary: Dict


@router.get("/workflow-coverage", response_model=CompletenessValidationResponse)
async def validate_workflow_coverage():
    """Validate that all 12 workflows are covered end-to-end"""
    validator = KBCompletenessValidator()
    
    results = await validator.validate_workflow_coverage()
    
    covered_count = sum(1 for r in results if r.is_covered)
    missing_count = len(results) - covered_count
    
    # Calculate overall coverage score
    avg_coverage_score = sum(r.coverage_score for r in results) / len(results) if results else 0.0
    
    return CompletenessValidationResponse(
        overall_passed=covered_count == 12,
        total_workflows=12,
        covered_workflows=covered_count,
        missing_workflows=missing_count,
        workflow_coverage=[{
            "workflow_id": r.workflow_id,
            "workflow_name": r.workflow_name,
            "is_covered": r.is_covered,
            "coverage_score": r.coverage_score,
            "has_end_to_end": r.has_end_to_end,
            "missing_sections": r.missing_sections,
            "kb_documents_count": len(r.kb_documents),
            "issues": r.issues
        } for r in results],
        version_override_results=[],
        conflict_resolution_results=[],
        summary={
            "coverage_percentage": (covered_count / 12 * 100) if results else 0,
            "average_coverage_score": avg_coverage_score,
            "end_to_end_coverage": sum(1 for r in results if r.has_end_to_end),
            "missing_workflows": [r.workflow_name for r in results if not r.is_covered]
        }
    )


@router.get("/version-override", response_model=CompletenessValidationResponse)
async def validate_version_override():
    """Validate that newer KB versions override older ones"""
    validator = KBCompletenessValidator()
    
    results = await validator.validate_version_override()
    
    correct_count = sum(1 for r in results if r.correct_version_selected)
    
    return CompletenessValidationResponse(
        overall_passed=correct_count == len(results) and len(results) > 0,
        total_workflows=0,
        covered_workflows=0,
        missing_workflows=0,
        workflow_coverage=[],
        version_override_results=[{
            "topic": r.topic,
            "versions_found": r.versions_found,
            "correct_version_selected": r.correct_version_selected,
            "selected_version": r.selected_version,
            "expected_version": r.expected_version,
            "issues": r.issues
        } for r in results],
        conflict_resolution_results=[],
        summary={
            "topics_tested": len(results),
            "correct_resolutions": correct_count,
            "version_override_score": (correct_count / len(results) * 100) if results else 0
        }
    )


@router.get("/conflict-resolution", response_model=CompletenessValidationResponse)
async def validate_conflict_resolution():
    """Validate that conflicting KB content never creates inconsistent answers"""
    validator = KBCompletenessValidator()
    
    results = await validator.validate_conflict_resolution()
    
    correct_count = sum(1 for r in results if r.resolution_correct)
    
    return CompletenessValidationResponse(
        overall_passed=correct_count == len(results) and len(results) > 0,
        total_workflows=0,
        covered_workflows=0,
        missing_workflows=0,
        workflow_coverage=[],
        version_override_results=[],
        conflict_resolution_results=[{
            "topic": r.topic,
            "conflicting_docs_count": len(r.conflicting_docs),
            "resolution_correct": r.resolution_correct,
            "explanation_provided": r.explanation_provided,
            "issues": r.issues
        } for r in results],
        summary={
            "scenarios_tested": len(results),
            "correct_resolutions": correct_count,
            "conflict_resolution_score": (correct_count / len(results) * 100) if results else 0
        }
    )


@router.get("/comprehensive", response_model=CompletenessValidationResponse)
async def comprehensive_completeness_validation():
    """Run all completeness validations"""
    validator = KBCompletenessValidator()
    
    # Run all validations
    workflow_results = await validator.validate_workflow_coverage()
    version_results = await validator.validate_version_override()
    conflict_results = await validator.validate_conflict_resolution()
    
    # Calculate overall status
    workflow_covered = sum(1 for r in workflow_results if r.is_covered)
    version_correct = sum(1 for r in version_results if r.correct_version_selected)
    conflict_correct = sum(1 for r in conflict_results if r.resolution_correct)
    
    overall_passed = (
        workflow_covered == 12 and
        (version_correct == len(version_results) or len(version_results) == 0) and
        (conflict_correct == len(conflict_results) or len(conflict_results) == 0)
    )
    
    return CompletenessValidationResponse(
        overall_passed=overall_passed,
        total_workflows=12,
        covered_workflows=workflow_covered,
        missing_workflows=12 - workflow_covered,
        workflow_coverage=[{
            "workflow_id": r.workflow_id,
            "workflow_name": r.workflow_name,
            "is_covered": r.is_covered,
            "coverage_score": r.coverage_score,
            "has_end_to_end": r.has_end_to_end,
            "missing_sections": r.missing_sections,
            "kb_documents_count": len(r.kb_documents),
            "issues": r.issues
        } for r in workflow_results],
        version_override_results=[{
            "topic": r.topic,
            "versions_found": r.versions_found,
            "correct_version_selected": r.correct_version_selected,
            "selected_version": r.selected_version,
            "expected_version": r.expected_version,
            "issues": r.issues
        } for r in version_results],
        conflict_resolution_results=[{
            "topic": r.topic,
            "conflicting_docs_count": len(r.conflicting_docs),
            "resolution_correct": r.resolution_correct,
            "explanation_provided": r.explanation_provided,
            "issues": r.issues
        } for r in conflict_results],
        summary={
            "workflow_coverage_percentage": (workflow_covered / 12 * 100),
            "version_override_score": (version_correct / len(version_results) * 100) if version_results else 100,
            "conflict_resolution_score": (conflict_correct / len(conflict_results) * 100) if conflict_results else 100,
            "overall_score": (
                (workflow_covered / 12 * 0.5) +
                ((version_correct / len(version_results) * 100) if version_results else 100) * 0.25 / 100 +
                ((conflict_correct / len(conflict_results) * 100) if conflict_results else 100) * 0.25 / 100
            ) * 100
        }
    )

