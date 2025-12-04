#!/bin/bash
# Simple Clarification & Ambiguous Query Handling Testing Script

API_URL="http://localhost:8000"
SESSION_ID="test-clarification-$(date +%s)"

echo "=========================================="
echo "Clarification & Ambiguous Query Handling Tests"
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

# Function to run a test and print results
run_test() {
    TEST_NAME=$1
    QUERY=$2
    EXPECTED_CLARIFICATION=$3
    SESSION="$4"
    
    echo "Test: $TEST_NAME"
    echo "Query: \"$QUERY\""
    
    RESULT=$(curl -s -X POST ${API_URL}/api/chat \
      -H "Content-Type: application/json" \
      -d "{
        \"sessionId\": \"${SESSION}\",
        \"message\": \"$QUERY\",
        \"userRole\": \"trainee\"
      }")
    
    # Check if result is valid JSON
    if ! echo "$RESULT" | python3 -c "import sys, json; json.load(sys.stdin)" 2>/dev/null; then
        echo "  ✗ ERROR: Invalid JSON response"
        echo ""
        return
    fi
    
    NEEDS_CLARIFICATION=$(echo "$RESULT" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('needsClarification', False))" 2>/dev/null || echo "false")
    CLARIFICATION_QUESTION=$(echo "$RESULT" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('clarificationQuestion', 'N/A'))" 2>/dev/null || echo "N/A")
    ANSWER=$(echo "$RESULT" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('answer', '')[:200])" 2>/dev/null || echo "N/A")
    
    echo "  Needs Clarification: $NEEDS_CLARIFICATION"
    if [ "$CLARIFICATION_QUESTION" != "N/A" ] && [ "$CLARIFICATION_QUESTION" != "null" ] && [ -n "$CLARIFICATION_QUESTION" ]; then
        echo "  Clarification Question: ${CLARIFICATION_QUESTION:0:100}..."
    fi
    
    if [ "$EXPECTED_CLARIFICATION" = "true" ]; then
        if [ "$NEEDS_CLARIFICATION" = "True" ] || [ "$NEEDS_CLARIFICATION" = "true" ]; then
            if [ "$CLARIFICATION_QUESTION" != "N/A" ] && [ "$CLARIFICATION_QUESTION" != "null" ] && [ -n "$CLARIFICATION_QUESTION" ]; then
                echo "  ✓ CORRECTLY ASKED FOR CLARIFICATION"
                # Check if question references specific fields
                if echo "$CLARIFICATION_QUESTION" | grep -qiE "(environment|vm|container|browser|module|toolset)"; then
                    echo "  ✓ Question references specific missing fields"
                fi
            else
                echo "  ⚠ Clarification needed but no question provided"
            fi
        else
            echo "  ✗ NOT ASKING FOR CLARIFICATION - Should ask!"
        fi
    else
        if [ "$NEEDS_CLARIFICATION" = "True" ] || [ "$NEEDS_CLARIFICATION" = "true" ]; then
            echo "  ⚠ Asked for clarification (may be false positive)"
        else
            echo "  ✓ NOT ASKING FOR CLARIFICATION (as expected)"
        fi
    fi
    echo ""
}

# Test 1: Ambiguous Queries Detection
echo "=========================================="
echo "1. Testing Ambiguous Query Detection"
echo "=========================================="

run_test "Very Vague Query" "Something is not working" "true" "${SESSION_ID}-1"
run_test "Generic Help Request" "I need help" "true" "${SESSION_ID}-2"
run_test "Vague Reference" "It's broken" "true" "${SESSION_ID}-3"
run_test "Too General" "I can't access anything" "true" "${SESSION_ID}-4"

# Test 2: Wrong Environment/Toolset (Always Needs Clarification)
echo "=========================================="
echo "2. Testing Wrong Environment/Toolset Detection"
echo "=========================================="

run_test "Wrong Environment" "I'm in the wrong environment" "true" "${SESSION_ID}-5"
run_test "Wrong Toolset" "I got the wrong toolset" "true" "${SESSION_ID}-6"
run_test "Environment Mismatch" "There's an environment mismatch" "true" "${SESSION_ID}-7"
run_test "Launched into Wrong" "It launched me into the wrong environment" "true" "${SESSION_ID}-8"

# Test 3: Missing Context Fields
echo "=========================================="
echo "3. Testing Missing Context Field Detection"
echo "=========================================="

run_test "Environment Mentioned but Missing" "I'm having issues with my VM" "true" "${SESSION_ID}-9"
run_test "Browser Mentioned but Missing" "The page won't load in my browser" "true" "${SESSION_ID}-10"
run_test "Container Mentioned but Missing" "My container isn't starting" "true" "${SESSION_ID}-11"

# Test 4: Multi-Step Workflow with Context Tracking
echo "=========================================="
echo "4. Testing Multi-Step Workflow Context Tracking"
echo "=========================================="

echo "Step 1: User asks ambiguous question"
SESSION_MULTI="${SESSION_ID}-multi"
RESULT1=$(curl -s -X POST ${API_URL}/api/chat \
  -H "Content-Type: application/json" \
  -d "{
    \"sessionId\": \"${SESSION_MULTI}\",
    \"message\": \"Something is not working\",
    \"userRole\": \"trainee\"
  }")

NEEDS_CLAR1=$(echo "$RESULT1" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('needsClarification', False))" 2>/dev/null || echo "false")
CLAR_QUESTION1=$(echo "$RESULT1" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('clarificationQuestion', 'N/A'))" 2>/dev/null || echo "N/A")

echo "Query: \"Something is not working\""
echo "  Needs Clarification: $NEEDS_CLAR1"
if [ "$NEEDS_CLAR1" = "True" ] || [ "$NEEDS_CLAR1" = "true" ]; then
    echo "  ✓ Step 1: Clarification requested"
    echo "  Question: ${CLAR_QUESTION1:0:150}..."
    echo ""
    
    echo "Step 2: User provides context (VM)"
    RESULT2=$(curl -s -X POST ${API_URL}/api/chat \
      -H "Content-Type: application/json" \
      -d "{
        \"sessionId\": \"${SESSION_MULTI}\",
        \"message\": \"VM\",
        \"userRole\": \"trainee\"
      }")
    
    NEEDS_CLAR2=$(echo "$RESULT2" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('needsClarification', False))" 2>/dev/null || echo "false")
    ANSWER2=$(echo "$RESULT2" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('answer', '')[:200])" 2>/dev/null || echo "N/A")
    
    echo "Query: \"VM\" (answering clarification)"
    echo "  Needs Clarification: $NEEDS_CLAR2"
    if [ "$NEEDS_CLAR2" = "False" ] || [ "$NEEDS_CLAR2" = "false" ]; then
        echo "  ✓ Step 2: Context extracted, clarification no longer needed"
        echo "  Answer preview: ${ANSWER2:0:150}..."
    else
        echo "  ✗ Step 2: Still asking for clarification (context not extracted)"
    fi
else
    echo "  ✗ Step 1: Should have asked for clarification"
fi
echo ""

# Test 5: Specific Field References in Questions
echo "=========================================="
echo "5. Testing Specific Field References in Questions"
echo "=========================================="

echo "Test: Verify clarification questions reference specific fields"
QUERY="I'm in the wrong environment"
RESULT=$(curl -s -X POST ${API_URL}/api/chat \
  -H "Content-Type: application/json" \
  -d "{
    \"sessionId\": \"${SESSION_ID}-fields\",
    \"message\": \"$QUERY\",
    \"userRole\": \"trainee\"
  }")

CLAR_QUESTION=$(echo "$RESULT" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('clarificationQuestion', 'N/A'))" 2>/dev/null || echo "N/A")

echo "Query: \"$QUERY\""
echo "  Question: ${CLAR_QUESTION:0:200}..."

# Check for specific field references
HAS_ENVIRONMENT=$(echo "$CLAR_QUESTION" | grep -qiE "(environment|toolset)" && echo "yes" || echo "no")
HAS_MODULE=$(echo "$CLAR_QUESTION" | grep -qiE "(module|lab)" && echo "yes" || echo "no")
HAS_EXPECTED=$(echo "$CLAR_QUESTION" | grep -qiE "(expect|expected|should)" && echo "yes" || echo "no")
HAS_ACTUAL=$(echo "$CLAR_QUESTION" | grep -qiE "(actual|got|received|have)" && echo "yes" || echo "no")

echo "  References environment/toolset: $HAS_ENVIRONMENT"
echo "  References module/lab: $HAS_MODULE"
echo "  Asks about expected: $HAS_EXPECTED"
echo "  Asks about actual: $HAS_ACTUAL"

if [ "$HAS_ENVIRONMENT" = "yes" ] && [ "$HAS_EXPECTED" = "yes" ] && [ "$HAS_ACTUAL" = "yes" ]; then
    echo "  ✓ Question references specific missing fields correctly"
else
    echo "  ⚠ Question may not reference all required fields"
fi
echo ""

# Test 6: Context Extraction from Answers
echo "=========================================="
echo "6. Testing Context Extraction from Answers"
echo "=========================================="

echo "Test: Verify system extracts context from user answers"
SESSION_EXTRACT="${SESSION_ID}-extract"

# Step 1: Ask ambiguous question
echo "Step 1: Ambiguous question"
RESULT1=$(curl -s -X POST ${API_URL}/api/chat \
  -H "Content-Type: application/json" \
  -d "{
    \"sessionId\": \"${SESSION_EXTRACT}\",
    \"message\": \"I'm having issues with my container\",
    \"userRole\": \"trainee\"
  }")

NEEDS_CLAR1=$(echo "$RESULT1" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('needsClarification', False))" 2>/dev/null || echo "false")
echo "  Needs Clarification: $NEEDS_CLAR1"
echo ""

# Step 2: User provides environment context
echo "Step 2: User answers with context"
RESULT2=$(curl -s -X POST ${API_URL}/api/chat \
  -H "Content-Type: application/json" \
  -d "{
    \"sessionId\": \"${SESSION_EXTRACT}\",
    \"message\": \"I'm in a container environment\",
    \"userRole\": \"trainee\"
  }")

ANSWER2=$(echo "$RESULT2" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('answer', '')[:200])" 2>/dev/null || echo "N/A")
NEEDS_CLAR2=$(echo "$RESULT2" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('needsClarification', False))" 2>/dev/null || echo "false")

echo "  Answer preview: ${ANSWER2:0:150}..."
echo "  Needs Clarification: $NEEDS_CLAR2"

if [ "$NEEDS_CLAR2" = "False" ] || [ "$NEEDS_CLAR2" = "false" ]; then
    echo "  ✓ Context extracted successfully"
else
    echo "  ⚠ Context may not have been extracted"
fi
echo ""

# Test 7: High Confidence Queries (Should NOT Ask)
echo "=========================================="
echo "7. Testing High Confidence Queries (No Clarification)"
echo "=========================================="

run_test "Specific Query" "How do I fix authentication loop?" "false" "${SESSION_ID}-high1"
run_test "VM Crash Query" "My VM crashed" "false" "${SESSION_ID}-high2"
run_test "DNS Issue" "DNS resolution not working" "false" "${SESSION_ID}-high3"

# Test 8: End-to-End Clarification Flow
echo "=========================================="
echo "8. Testing End-to-End Clarification Flow"
echo "=========================================="

echo "Full workflow test:"
SESSION_E2E="${SESSION_ID}-e2e"

echo "1. User: \"Something is wrong\""
RESULT1=$(curl -s -X POST ${API_URL}/api/chat \
  -H "Content-Type: application/json" \
  -d "{
    \"sessionId\": \"${SESSION_E2E}\",
    \"message\": \"Something is wrong\",
    \"userRole\": \"trainee\"
  }")

NEEDS_CLAR1=$(echo "$RESULT1" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('needsClarification', False))" 2>/dev/null || echo "false")
CLAR_QUESTION1=$(echo "$RESULT1" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('clarificationQuestion', 'N/A'))" 2>/dev/null || echo "N/A")

if [ "$NEEDS_CLAR1" = "True" ] || [ "$NEEDS_CLAR1" = "true" ]; then
    echo "  ✓ System asked for clarification"
    echo "  Question: ${CLAR_QUESTION1:0:100}..."
    echo ""
    
    echo "2. User: \"I can't access the lab in my VM\""
    RESULT2=$(curl -s -X POST ${API_URL}/api/chat \
      -H "Content-Type: application/json" \
      -d "{
        \"sessionId\": \"${SESSION_E2E}\",
        \"message\": \"I can't access the lab in my VM\",
        \"userRole\": \"trainee\"
      }")
    
    NEEDS_CLAR2=$(echo "$RESULT2" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('needsClarification', False))" 2>/dev/null || echo "false")
    ANSWER2=$(echo "$RESULT2" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('answer', '')[:200])" 2>/dev/null || echo "N/A")
    
    echo "  Needs Clarification: $NEEDS_CLAR2"
    echo "  Answer preview: ${ANSWER2:0:150}..."
    
    if [ "$NEEDS_CLAR2" = "False" ] || [ "$NEEDS_CLAR2" = "false" ]; then
        echo "  ✓ System provided answer after receiving context"
    else
        echo "  ⚠ System still asking for clarification"
    fi
else
    echo "  ✗ System should have asked for clarification"
fi
echo ""

echo "=========================================="
echo "Test Complete!"
echo "=========================================="
echo ""
echo "What to check:"
echo "  ✓ Ambiguous queries are detected"
echo "  ✓ Clarification questions reference specific fields"
echo "  ✓ Context is extracted from user answers"
echo "  ✓ Multi-step workflows track context correctly"
echo "  ✓ High confidence queries don't ask for clarification"
echo "  ✓ End-to-end flow works correctly"

