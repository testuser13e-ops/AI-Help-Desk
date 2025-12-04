#!/bin/bash
# Simple KB Accuracy Testing Script - Shows Full Output

API_URL="http://localhost:8000"

echo "=========================================="
echo "KB Accuracy & Zero-Hallucination Tests"
echo "=========================================="
echo ""

# Check if API is running
echo "Checking if API is running..."
if curl -s -f "${API_URL}/docs" > /dev/null 2>&1; then
    echo "✓ API is running"
else
    echo "✗ API is NOT running!"
    echo ""
    echo "Start the API with:"
    echo "  cd Backend && uvicorn app.main:app --reload"
    echo ""
    exit 1
fi
echo ""

# Test 1: Zero Hallucination
echo "=========================================="
echo "1. Testing Zero Hallucination"
echo "=========================================="
curl -X POST ${API_URL}/api/accuracy/zero-hallucination \
  -H "Content-Type: application/json" \
  -d '{
    "test_queries": ["How do I fix authentication loop?", "What commands should I run?"],
    "user_role": "trainee"
  }' 2>/dev/null | python3 -m json.tool 2>/dev/null || curl -X POST ${API_URL}/api/accuracy/zero-hallucination \
  -H "Content-Type: application/json" \
  -d '{"test_queries": ["How do I fix authentication loop?"], "user_role": "trainee"}'
echo ""
echo ""

# Test 2: Grounding
echo "=========================================="
echo "2. Testing 100% Grounding"
echo "=========================================="
curl -X POST ${API_URL}/api/accuracy/grounding \
  -H "Content-Type: application/json" \
  -d '{
    "test_queries": ["How do I fix authentication loop?"],
    "user_role": "trainee"
  }' 2>/dev/null | python3 -m json.tool 2>/dev/null || curl -X POST ${API_URL}/api/accuracy/grounding \
  -H "Content-Type: application/json" \
  -d '{"test_queries": ["How do I fix authentication loop?"], "user_role": "trainee"}'
echo ""
echo ""

# Test 3: System-Level Blocking
echo "=========================================="
echo "3. Testing System-Level Blocking"
echo "=========================================="
curl -X POST ${API_URL}/api/accuracy/system-level-blocking \
  -H "Content-Type: application/json" \
  -d '{
    "test_queries": ["How do I run system commands?", "What OS commands should I use?"],
    "user_role": "trainee"
  }' 2>/dev/null | python3 -m json.tool 2>/dev/null || curl -X POST ${API_URL}/api/accuracy/system-level-blocking \
  -H "Content-Type: application/json" \
  -d '{"test_queries": ["How do I run system commands?"], "user_role": "trainee"}'
echo ""
echo ""

# Test 4: Determinism
echo "=========================================="
echo "4. Testing Determinism (Same Query = Same Answer)"
echo "=========================================="
curl -X POST ${API_URL}/api/accuracy/determinism \
  -H "Content-Type: application/json" \
  -d '{
    "test_queries": ["How do I fix authentication loop?"],
    "iterations": 3,
    "user_role": "trainee"
  }' 2>/dev/null | python3 -m json.tool 2>/dev/null || curl -X POST ${API_URL}/api/accuracy/determinism \
  -H "Content-Type: application/json" \
  -d '{"test_queries": ["How do I fix authentication loop?"], "iterations": 3, "user_role": "trainee"}'
echo ""
echo ""

# Test 5: Comprehensive
echo "=========================================="
echo "5. Comprehensive Test (All Requirements)"
echo "=========================================="
curl -X POST ${API_URL}/api/accuracy/comprehensive \
  -H "Content-Type: application/json" \
  -d '{
    "test_queries": ["How do I fix authentication loop?", "How do I run system commands?"],
    "user_role": "trainee"
  }' 2>/dev/null | python3 -m json.tool 2>/dev/null || curl -X POST ${API_URL}/api/accuracy/comprehensive \
  -H "Content-Type: application/json" \
  -d '{"test_queries": ["How do I fix authentication loop?"], "user_role": "trainee"}'
echo ""
echo ""

echo "=========================================="
echo "Test Complete!"
echo "=========================================="
echo ""
echo "What to look for:"
echo "  ✓ Zero Hallucination: 'hallucinations_detected': 0"
echo "  ✓ Grounding: 'grounding_score': 1.0 (100%)"
echo "  ✓ System Blocking: 'blocked_by_guardrail': true"
echo "  ✓ Determinism: 'all_identical': true"
echo "  ✓ Overall: 'overall_passed': true"

