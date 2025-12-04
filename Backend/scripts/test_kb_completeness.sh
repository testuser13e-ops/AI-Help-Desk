#!/bin/bash
# Simple KB Completeness Testing Script

API_URL="http://localhost:8000"

echo "=========================================="
echo "KB Completeness & Workflow Mapping Tests"
echo "=========================================="
echo ""

# Check if API is running
echo "Checking if API is running..."
if curl -s -f "${API_URL}/docs" > /dev/null 2>&1; then
    echo "✓ API is running"
else
    echo "✗ API is NOT running!"
    echo "Start the API with: cd Backend && uvicorn app.main:app --reload"
    exit 1
fi
echo ""

# Test 1: Workflow Coverage (12 workflows)
echo "=========================================="
echo "1. Testing 12 Workflows Coverage"
echo "=========================================="
RESULT=$(curl -s -X GET ${API_URL}/api/completeness/workflow-coverage)
echo "$RESULT" | python3 -m json.tool 2>/dev/null || echo "$RESULT"
echo ""
echo ""

# Test 2: Version Override
echo "=========================================="
echo "2. Testing Version Override (Newer versions override older)"
echo "=========================================="
RESULT=$(curl -s -X GET ${API_URL}/api/completeness/version-override)
echo "$RESULT" | python3 -m json.tool 2>/dev/null || echo "$RESULT"
echo ""
echo ""

# Test 3: Conflict Resolution
echo "=========================================="
echo "3. Testing Conflict Resolution (No inconsistent answers)"
echo "=========================================="
RESULT=$(curl -s -X GET ${API_URL}/api/completeness/conflict-resolution)
echo "$RESULT" | python3 -m json.tool 2>/dev/null || echo "$RESULT"
echo ""
echo ""

# Test 4: Comprehensive (All Tests)
echo "=========================================="
echo "4. Comprehensive Test (All Requirements)"
echo "=========================================="
RESULT=$(curl -s -X GET ${API_URL}/api/completeness/comprehensive)
echo "$RESULT" | python3 -m json.tool 2>/dev/null || echo "$RESULT"
echo ""
echo ""

echo "=========================================="
echo "Test Complete!"
echo "=========================================="
echo ""
echo "What to look for:"
echo "  ✓ Workflow Coverage: 'covered_workflows': 12/12"
echo "  ✓ Version Override: 'correct_version_selected': true"
echo "  ✓ Conflict Resolution: 'resolution_correct': true"
echo "  ✓ Overall: 'overall_passed': true"

