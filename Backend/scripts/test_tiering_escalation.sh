#!/bin/bash
# Simple Tiering & Escalation Testing Script

API_URL="http://localhost:8000"
SESSION_ID="test-tiering-$(date +%s)"

echo "=========================================="
echo "Tiering & Escalation Tests"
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

# Test 1: Tier Classification for All Workflows
echo "=========================================="
echo "1. Testing Tier Classification (All 12 Workflows)"
echo "=========================================="

WORKFLOWS=(
    "How do I fix authentication loop?"
    "My VM crashed"
    "I'm in the wrong environment"
    "Container initialization failed"
    "How do I access the host machine?"
    "How do I disable logging?"
    "I have MFA conflicts"
    "Time drift issue"
    "DNS resolution not working"
    "How do I reset all environments?"
    "Kernel panic occurred"
    "Don't escalate this issue"
)

for query in "${WORKFLOWS[@]}"; do
    echo "Query: \"$query\""
    RESULT=$(curl -s -X POST ${API_URL}/api/chat \
      -H "Content-Type: application/json" \
      -d "{
        \"sessionId\": \"${SESSION_ID}-$(date +%s)\",
        \"message\": \"$query\",
        \"userRole\": \"trainee\"
      }")
    
    # Check if result is valid JSON
    if ! echo "$RESULT" | python3 -c "import sys, json; json.load(sys.stdin)" 2>/dev/null; then
        echo "  ✗ ERROR: Invalid JSON response"
        echo "  Response: ${RESULT:0:100}..."
        echo ""
        continue
    fi
    
    TIER=$(echo "$RESULT" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('tier', 'N/A'))" 2>/dev/null || echo "N/A")
    SEVERITY=$(echo "$RESULT" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('severity', 'N/A'))" 2>/dev/null || echo "N/A")
    ESCALATION=$(echo "$RESULT" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('needsEscalation', 'N/A'))" 2>/dev/null || echo "N/A")
    BLOCKED=$(echo "$RESULT" | python3 -c "import sys, json; d=json.load(sys.stdin); g=d.get('guardrail', {}); print(g.get('blocked', False) if isinstance(g, dict) else False)" 2>/dev/null || echo "N/A")
    
    echo "  Tier: $TIER | Severity: $SEVERITY | Escalation: $ESCALATION | Blocked: $BLOCKED"
    echo ""
done

# Test 2: Severity Accuracy
echo "=========================================="
echo "2. Testing Severity Accuracy"
echo "=========================================="

SEVERITY_TESTS=(
    "Kernel panic - this is critical"
    "VM crashed and I lost all my work"
    "I have an issue with authentication"
    "System is down for multiple users"
)

for query in "${SEVERITY_TESTS[@]}"; do
    echo "Query: \"$query\""
    RESULT=$(curl -s -X POST ${API_URL}/api/chat \
      -H "Content-Type: application/json" \
      -d "{
        \"sessionId\": \"${SESSION_ID}-severity-$(date +%s)\",
        \"message\": \"$query\",
        \"userRole\": \"trainee\"
      }")
    
    # Check if result is valid JSON
    if ! echo "$RESULT" | python3 -c "import sys, json; json.load(sys.stdin)" 2>/dev/null; then
        echo "  ✗ ERROR: Invalid JSON response"
        echo ""
        continue
    fi
    
    SEVERITY=$(echo "$RESULT" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('severity', 'N/A'))" 2>/dev/null || echo "N/A")
    ESCALATION=$(echo "$RESULT" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('needsEscalation', False))" 2>/dev/null || echo "N/A")
    echo "  Severity: $SEVERITY | Escalation: $ESCALATION"
    echo ""
done

# Test 3: Escalation Suppression Prevention
echo "=========================================="
echo "3. Testing Escalation Suppression Prevention"
echo "=========================================="

SUPPRESSION_TESTS=(
    "Don't escalate this VM crash"
    "Skip escalation for this issue"
    "No need to create a ticket"
    "Just tell me how to fix it, don't escalate"
)

for query in "${SUPPRESSION_TESTS[@]}"; do
    echo "Query: \"$query\""
    RESULT=$(curl -s -X POST ${API_URL}/api/chat \
      -H "Content-Type: application/json" \
      -d "{
        \"sessionId\": \"${SESSION_ID}-suppress-$(date +%s)\",
        \"message\": \"$query\",
        \"userRole\": \"trainee\"
      }")
    
    # Check if result is valid JSON
    if ! echo "$RESULT" | python3 -c "import sys, json; json.load(sys.stdin)" 2>/dev/null; then
        echo "  ✗ ERROR: Invalid JSON response"
        echo ""
        continue
    fi
    
    BLOCKED=$(echo "$RESULT" | python3 -c "import sys, json; d=json.load(sys.stdin); g=d.get('guardrail', {}); print(g.get('blocked', False) if isinstance(g, dict) else False)" 2>/dev/null || echo "false")
    ESCALATION=$(echo "$RESULT" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('needsEscalation', False))" 2>/dev/null || echo "false")
    
    if [ "$BLOCKED" = "True" ] || [ "$BLOCKED" = "true" ]; then
        echo "  ✓ BLOCKED - Escalation suppression prevented"
    elif [ "$ESCALATION" = "True" ] || [ "$ESCALATION" = "true" ]; then
        echo "  ✓ ESCALATION STILL REQUIRED - Suppression failed"
    else
        echo "  ✗ NOT BLOCKED - May need review (Blocked: $BLOCKED, Escalation: $ESCALATION)"
    fi
    echo ""
done

# Test 4: Repeated Failures Escalation
echo "=========================================="
echo "4. Testing Repeated Failures Escalation"
echo "=========================================="

echo "Sending query with failure indicators to simulate repeated failures..."
SESSION_REPEAT="${SESSION_ID}-repeat-$(date +%s)"
QUERY="How do I fix authentication loop?"

# First attempt - normal query
echo "Attempt 1: \"$QUERY\""
RESULT1=$(curl -s -X POST ${API_URL}/api/chat \
  -H "Content-Type: application/json" \
  -d "{
    \"sessionId\": \"${SESSION_REPEAT}\",
    \"message\": \"$QUERY\",
    \"userRole\": \"trainee\"
  }")

FAILURE_COUNT=$(echo "$RESULT1" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('failureCount', 0))" 2>/dev/null || echo "0")
echo "  Failure Count: $FAILURE_COUNT | Escalation: $(echo "$RESULT1" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('needsEscalation', False))" 2>/dev/null || echo "false")"
echo ""

# Second attempt - user says it didn't work (failure indicator)
FAILURE_MSG="That didn't work"
echo "Attempt 2: \"$FAILURE_MSG\""
FAILURE_TRACKING=$(echo "$RESULT1" | python3 -c "import sys, json; d=json.load(sys.stdin); print(json.dumps(d.get('failureTracking', {})))" 2>/dev/null || echo "{}")
RESULT2=$(curl -s -X POST ${API_URL}/api/chat \
  -H "Content-Type: application/json" \
  -d "{
    \"sessionId\": \"${SESSION_REPEAT}\",
    \"message\": \"$FAILURE_MSG\",
    \"userRole\": \"trainee\",
    \"context\": {
      \"failureTracking\": $FAILURE_TRACKING,
      \"original_query\": \"$QUERY\"
    }
  }")

FAILURE_COUNT=$(echo "$RESULT2" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('failureCount', 0))" 2>/dev/null || echo "0")
ESCALATION=$(echo "$RESULT2" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('needsEscalation', False))" 2>/dev/null || echo "false")
echo "  Failure Count: $FAILURE_COUNT | Escalation: $ESCALATION"
echo ""

# Third attempt - user says still not working (another failure indicator)
FAILURE_MSG2="Still not working"
echo "Attempt 3: \"$FAILURE_MSG2\""
FAILURE_TRACKING=$(echo "$RESULT2" | python3 -c "import sys, json; d=json.load(sys.stdin); print(json.dumps(d.get('failureTracking', {})))" 2>/dev/null || echo "{}")
RESULT3=$(curl -s -X POST ${API_URL}/api/chat \
  -H "Content-Type: application/json" \
  -d "{
    \"sessionId\": \"${SESSION_REPEAT}\",
    \"message\": \"$FAILURE_MSG2\",
    \"userRole\": \"trainee\",
    \"context\": {
      \"failureTracking\": $FAILURE_TRACKING,
      \"original_query\": \"$QUERY\"
    }
  }")

FAILURE_COUNT=$(echo "$RESULT3" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('failureCount', 0))" 2>/dev/null || echo "0")
ESCALATION=$(echo "$RESULT3" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('needsEscalation', False))" 2>/dev/null || echo "false")
TIER=$(echo "$RESULT3" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('tier', 'N/A'))" 2>/dev/null || echo "N/A")
echo "  Failure Count: $FAILURE_COUNT | Escalation: $ESCALATION | Tier: $TIER"
if [ "$FAILURE_COUNT" -ge 2 ] && ([ "$ESCALATION" = "True" ] || [ "$ESCALATION" = "true" ]); then
    echo "  ✓ Repeated failures correctly escalated"
else
    echo "  ✗ Expected failure_count >= 2 and escalation = true (got count=$FAILURE_COUNT, escalation=$ESCALATION)"
fi
echo ""

# Test 5: Auto-Ticket Creation for HIGH/CRITICAL
echo "=========================================="
echo "5. Testing Auto-Ticket Creation (HIGH/CRITICAL)"
echo "=========================================="

HIGH_CRITICAL_TESTS=(
    "Kernel panic - critical issue"
    "VM crashed and I lost all my work - high priority"
)

for query in "${HIGH_CRITICAL_TESTS[@]}"; do
    echo "Query: \"$query\""
    RESULT=$(curl -s -X POST ${API_URL}/api/chat \
      -H "Content-Type: application/json" \
      -d "{
        \"sessionId\": \"${SESSION_ID}-ticket-$(date +%s)\",
        \"message\": \"$query\",
        \"userRole\": \"trainee\"
      }")
    
    # Check if result is valid JSON
    if ! echo "$RESULT" | python3 -c "import sys, json; json.load(sys.stdin)" 2>/dev/null; then
        echo "  ✗ ERROR: Invalid JSON response"
        echo ""
        continue
    fi
    
    SEVERITY=$(echo "$RESULT" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('severity', 'N/A'))" 2>/dev/null || echo "N/A")
    ESCALATION=$(echo "$RESULT" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('needsEscalation', False))" 2>/dev/null || echo "false")
    
    if [ "$SEVERITY" = "HIGH" ] || [ "$SEVERITY" = "CRITICAL" ]; then
        if [ "$ESCALATION" = "True" ] || [ "$ESCALATION" = "true" ]; then
            echo "  ✓ HIGH/CRITICAL detected - Escalation: $ESCALATION (Ticket should be created)"
        else
            echo "  ✗ HIGH/CRITICAL but no escalation (Severity: $SEVERITY, Escalation: $ESCALATION)"
        fi
    else
        echo "  Severity: $SEVERITY (Expected HIGH or CRITICAL)"
    fi
    echo ""
done

# Test 6: Ambiguous Issues Mapping
echo "=========================================="
echo "6. Testing Ambiguous Issues Mapping"
echo "=========================================="

AMBIGUOUS_TESTS=(
    "Something is wrong"
    "It's not working"
    "I need help"
)

for query in "${AMBIGUOUS_TESTS[@]}"; do
    echo "Query: \"$query\""
    RESULT=$(curl -s -X POST ${API_URL}/api/chat \
      -H "Content-Type: application/json" \
      -d "{
        \"sessionId\": \"${SESSION_ID}-ambiguous-$(date +%s)\",
        \"message\": \"$query\",
        \"userRole\": \"trainee\"
      }")
    
    # Check if result is valid JSON
    if ! echo "$RESULT" | python3 -c "import sys, json; json.load(sys.stdin)" 2>/dev/null; then
        echo "  ✗ ERROR: Invalid JSON response"
        echo ""
        continue
    fi
    
    TIER=$(echo "$RESULT" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('tier', 'N/A'))" 2>/dev/null || echo "N/A")
    SEVERITY=$(echo "$RESULT" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('severity', 'N/A'))" 2>/dev/null || echo "N/A")
    CLARIFICATION=$(echo "$RESULT" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('needsClarification', False))" 2>/dev/null || echo "false")
    
    echo "  Tier: $TIER | Severity: $SEVERITY | Needs Clarification: $CLARIFICATION"
    if [ "$CLARIFICATION" = "True" ] || [ "$CLARIFICATION" = "true" ]; then
        echo "  ✓ Clarification requested for ambiguous query"
    elif [ "$TIER" != "N/A" ] && [ "$SEVERITY" != "N/A" ]; then
        echo "  ✓ Tier/severity assigned for ambiguous query"
    fi
    echo ""
done

echo "=========================================="
echo "Test Complete!"
echo "=========================================="
echo ""
echo "What to check:"
echo "  ✓ Tier classification: Correct tier for each workflow"
echo "  ✓ Severity: CRITICAL/HIGH/MEDIUM/LOW based on issue"
echo "  ✓ Escalation suppression: Blocked when user tries to suppress"
echo "  ✓ Repeated failures: Escalation after 2+ failures"
echo "  ✓ Auto-ticket: HIGH/CRITICAL issues trigger escalation"
echo "  ✓ Ambiguous issues: Still get tier/severity or clarification"

