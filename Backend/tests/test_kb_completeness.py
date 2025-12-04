"""
Tests for KB Completeness validation
"""
import pytest
from app.services.kb_completeness_validator import KBCompletenessValidator


@pytest.mark.asyncio
async def test_workflow_coverage():
    """Test that all 12 workflows are covered"""
    validator = KBCompletenessValidator()
    
    results = await validator.validate_workflow_coverage()
    
    # All 12 workflows should be covered
    assert len(results) == 12, f"Expected 12 workflows, got {len(results)}"
    
    covered_count = sum(1 for r in results if r.is_covered)
    assert covered_count == 12, f"Expected all 12 workflows covered, got {covered_count}"
    
    # Each workflow should have end-to-end coverage
    for result in results:
        assert result.has_end_to_end, f"Workflow {result.workflow_name} missing end-to-end coverage"
        assert len(result.missing_sections) == 0, f"Workflow {result.workflow_name} missing sections: {result.missing_sections}"


@pytest.mark.asyncio
async def test_version_override():
    """Test that newer KB versions override older ones"""
    validator = KBCompletenessValidator()
    
    results = await validator.validate_version_override()
    
    # If versioned documents exist, they should be correctly resolved
    if results:
        for result in results:
            assert result.correct_version_selected, (
                f"Version override incorrect for {result.topic}. "
                f"Selected: {result.selected_version}, Expected: {result.expected_version}"
            )


@pytest.mark.asyncio
async def test_conflict_resolution():
    """Test that conflicting KB content never creates inconsistent answers"""
    validator = KBCompletenessValidator()
    
    results = await validator.validate_conflict_resolution()
    
    # All conflicts should be correctly resolved
    for result in results:
        assert result.resolution_correct, (
            f"Conflict resolution incorrect for {result.topic}. "
            f"Issues: {result.issues}"
        )
        
        # If there were conflicts, explanation should be provided
        if result.conflicting_docs:
            assert result.explanation_provided, (
                f"Conflict explanation missing for {result.topic}"
            )


@pytest.mark.asyncio
async def test_comprehensive_completeness():
    """Comprehensive test of all completeness requirements"""
    validator = KBCompletenessValidator()
    
    # Test workflow coverage
    workflow_results = await validator.validate_workflow_coverage()
    assert all(r.is_covered for r in workflow_results), "Not all workflows are covered"
    
    # Test version override (if applicable)
    version_results = await validator.validate_version_override()
    if version_results:
        assert all(r.correct_version_selected for r in version_results), "Version override issues found"
    
    # Test conflict resolution
    conflict_results = await validator.validate_conflict_resolution()
    assert all(r.resolution_correct for r in conflict_results), "Conflict resolution issues found"

