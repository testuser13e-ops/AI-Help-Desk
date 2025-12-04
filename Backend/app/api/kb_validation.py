"""
KB Validation API endpoints
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from app.services.kb_validation_service import KBValidationService

router = APIRouter()


class KBValidationResponse(BaseModel):
    """KB validation response"""
    is_valid: bool
    missing_workflows: List[str]
    coverage_percentage: float
    issues: List[str]


@router.get("/validate", response_model=KBValidationResponse)
async def validate_kb():
    """
    Validate KB completeness and workflow coverage
    
    Checks that all 12 required Army workflows are covered in the KB
    """
    try:
        validation_service = KBValidationService()
        result = await validation_service.validate_workflow_coverage()
        
        return KBValidationResponse(
            is_valid=result.is_valid,
            missing_workflows=result.missing_workflows,
            coverage_percentage=result.coverage_percentage,
            issues=result.issues
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error validating KB: {str(e)}")


@router.get("/consistency", response_model=List[str])
async def validate_kb_consistency():
    """
    Validate KB consistency (no conflicting information)
    
    Returns list of consistency issues found
    """
    try:
        validation_service = KBValidationService()
        issues = await validation_service.validate_kb_consistency()
        return issues
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error checking KB consistency: {str(e)}")

