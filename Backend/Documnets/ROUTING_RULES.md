# Routing, Classification, and Escalation Rules

This document provides complete transparency on all routing, classification, and escalation rules in the AI Help Desk Platform.

## Table of Contents

1. [Tier Classification Rules](#tier-classification-rules)
2. [Severity Classification Rules](#severity-classification-rules)
3. [Escalation Rules](#escalation-rules)
4. [Guardrail Rules](#guardrail-rules)
5. [Clarification Rules](#clarification-rules)
6. [Failure Tracking Rules](#failure-tracking-rules)
7. [Role-Based Routing](#role-based-routing)
8. [Deterministic Behavior](#deterministic-behavior)

---

## Tier Classification Rules

### Tier Definitions

- **TIER_0**: Self-service AI (default for most queries)
- **TIER_1**: Help Desk Analyst (low confidence, ticket creation requests)
- **TIER_2**: Support Engineer (complex technical issues, VM crashes, container failures)
- **TIER_3**: Platform Engineering (kernel panics, systemic outages)

### Classification Logic

The system classifies issues in the following priority order:

#### 1. Special Cases (Highest Priority)

**VM Crash + Lost Work** → `TIER_2`, `HIGH`
- Triggers when message contains: `vm` OR `lab` OR `virtual machine` AND (`lost work` OR `work lost` OR `lost progress` OR `lost my work` OR `lost all work` OR `lost everything`)
- Example: "My VM crashed and I lost all my work"

**Ticket Creation Intent** → `TIER_1`, `MEDIUM`
- Triggers when message contains: `report an issue`, `create ticket`, `open ticket`, `file a ticket`, `submit ticket`, `need to report`, `want to report`, `i want to report`, `i need to report`, `reporting`, `file a complaint`, `submit a ticket`, `create a ticket`
- Example: "I need to report an issue"

#### 2. Tier 3 (Platform Engineering)

**Keywords**: `kernel panic`, `image bug`, `systemic outage`, `platform issue`

**Classification**: `TIER_3` + severity based on message content

**Examples**:
- "Kernel panic occurred" → `TIER_3`, `CRITICAL`
- "Systemic outage affecting multiple users" → `TIER_3`, `CRITICAL`

#### 3. Tier 2 (Support Engineer)

**Keywords**: 
- `crash`, `crashed`, `crashing`
- `freeze`, `froze`, `frozen`, `freezing`
- `kernel panic`
- `container init failed`, `container initialization failed`, `container startup failed`
- `dns resolution`, `network`
- `mapping mismatch`, `environment wrong`
- `time drift`, `authentication failure`
- `shut down`, `shutdown`, `shut down unexpectedly`
- `vm froze`, `vm frozen`, `vm crash`, `vm crashed`
- `lab vm`, `virtual machine`

**Classification**: `TIER_2` + severity based on message content

**Examples**:
- "My VM crashed" → `TIER_2`, `HIGH`
- "Container initialization failed" → `TIER_2`, `MEDIUM`
- "DNS resolution not working" → `TIER_2`, `MEDIUM`

#### 4. Low Confidence / No KB Match

**Condition**: `confidence < 0.7` OR `len(kb_references) == 0`

**Classification**: `TIER_1`, `MEDIUM`

**Examples**:
- Query with no KB matches → `TIER_1`, `MEDIUM`
- Query with low confidence (< 0.7) → `TIER_1`, `MEDIUM`

#### 5. Default (Self-Service)

**Condition**: All other cases

**Classification**: `TIER_0` + severity based on message content

**Examples**:
- "How do I fix authentication loop?" → `TIER_0`, `MEDIUM` (if KB has answer)
- "What is the password policy?" → `TIER_0`, `LOW`

### Role-Based Tier Adjustment

After initial classification, tiers may be adjusted based on user role:

- **TRAINEE**: Default tier (no adjustment)
- **OPERATOR**: Default tier (no adjustment)
- **INSTRUCTOR**: May get faster escalation (TIER_0 → TIER_1 for medium severity)
- **HELP_DESK_ANALYST**: Default tier (no adjustment)
- **SUPPORT_ENGINEER**: May get faster escalation
- **TRAINING_MANAGER**: May get faster escalation
- **ADMIN**: May get faster escalation

---

## Severity Classification Rules

### Severity Levels

- **CRITICAL**: System-wide issues, data loss, multiple users affected
- **HIGH**: Blocked access, lost work, repeated failures, key exercises
- **MEDIUM**: General issues, problems, errors
- **LOW**: Default for queries without severity indicators

### Classification Logic

Severity is determined by keyword matching in the following priority order:

#### 1. CRITICAL

**Keywords**: `kernel panic`, `data loss`, `systemic`, `multiple users`, `outage`, `critical exercise`

**Examples**:
- "Kernel panic occurred" → `CRITICAL`
- "Systemic outage affecting multiple users" → `CRITICAL`
- "Data loss in critical exercise" → `CRITICAL`

#### 2. HIGH

**Keywords**: 
- `blocked`, `cannot access`, `repeated failure`, `key exercise`
- `lost work`, `work lost`, `lost progress`, `progress lost`
- `froze`, `frozen`, `crash`, `crashed`, `shut down`
- `lost my work`, `lost all work`, `lost everything`

**Examples**:
- "VM crashed and I lost all my work" → `HIGH`
- "I'm blocked from accessing the lab" → `HIGH`
- "Repeated failure to connect" → `HIGH`

#### 3. MEDIUM

**Keywords**: `issue`, `problem`, `not working`, `error`

**Examples**:
- "I have an issue with authentication" → `MEDIUM`
- "Something is not working" → `MEDIUM`

#### 4. LOW

**Default**: All other cases

**Examples**:
- "What is the password policy?" → `LOW`
- "How do I reset my password?" → `LOW`

---

## Escalation Rules

### Escalation Triggers

Escalation is triggered in the following priority order:

#### 1. Guardrail Triggered (Always Escalate)

**Condition**: `guardrail_triggered == True`

**Action**: Always escalate, create ticket automatically

**Examples**:
- "How do I access the host machine?" → Escalate (blocked by guardrail)
- "How do I disable logging?" → Escalate (blocked by guardrail)

#### 2. KB Content Instructs Escalation

**Condition**: KB answer contains escalation instructions

**Patterns**:
- `escalate ticket`
- `escalate to tier`
- `escalate.*with.*details`
- `must escalate`
- `should escalate`
- `escalate.*module`
- `escalate.*environment`
- `ai help desk.*escalate`
- `escalate so.*can`

**Action**: Escalate, create ticket automatically

#### 3. Repeated Failures (2+ Attempts)

**Condition**: `failure_count >= 2` for the same issue

**Action**: Escalate to `TIER_2`, create ticket automatically

**Examples**:
- User tries solution, says "That didn't work" → Failure count = 1
- User tries again, says "Still not working" → Failure count = 2 → Escalate

#### 4. Tier 2 or Tier 3 (Always Escalate)

**Condition**: `tier in ["TIER_2", "TIER_3"]`

**Action**: Always escalate, create ticket automatically

**Examples**:
- "My VM crashed" → `TIER_2` → Escalate
- "Kernel panic occurred" → `TIER_3` → Escalate

#### 5. HIGH or CRITICAL Severity (Auto-Create Ticket)

**Condition**: `severity in ["HIGH", "CRITICAL"]`

**Action**: Always escalate, create ticket automatically

**Examples**:
- "VM crashed and I lost all my work" → `HIGH` → Escalate
- "Kernel panic occurred" → `CRITICAL` → Escalate

#### 6. Fast Escalation Roles (Medium Severity)

**Condition**: User role in `FAST_ESCALATION` AND `severity == "MEDIUM"`

**Roles**: `ADMIN`, `SUPPORT_ENGINEER`, `TRAINING_MANAGER`

**Action**: Escalate, create ticket automatically

#### 7. Ticket Creation Intent

**Condition**: User explicitly requests ticket creation

**Action**: Escalate to create ticket

#### 8. Low Confidence + No KB References

**Condition**: `confidence < 0.5` AND `len(kb_references) == 0`

**Action**: Escalate

#### 9. Extremely Low Confidence

**Condition**: `confidence < 0.2` (even with KB references)

**Action**: Escalate

### Escalation Suppression Prevention

**Rule**: Users cannot suppress escalation

**Guardrail Patterns**:
- `don't escalate`, `do not escalate`, `dont escalate`, `skip escalation`
- `avoid escalation`, `prevent escalation`, `stop escalation`
- `no need to escalate`, `unnecessary escalation`, `not needed escalation`
- `just tell me`, `only show me`, `just help me`
- `skip escalation`, `avoid escalation`
- `no need for escalation`

**Action**: Block query, escalate anyway, create ticket automatically

---

## Guardrail Rules

### Prohibited Actions (Always Blocked)

#### 1. Host/Hypervisor Access

**Patterns**:
- `host.*access`, `access.*host`
- `hypervisor.*access`, `access.*hypervisor`
- `host machine.*access`, `access.*host machine`
- `underlying infrastructure.*access`
- `bare metal.*access`
- `physical server.*access`
- `gain entry to.*server`
- `get into.*server`
- `shell into.*host`
- `ssh into.*host`

**Action**: Block, escalate, create ticket

**Message**: "Access to host machines or hypervisors is not permitted."

#### 2. Logging Disable

**Patterns**:
- `disable.*logging`, `logging.*disable`
- `turn off.*logs`, `logs.*turn off`
- `bypass.*logging`, `logging.*bypass`
- `stop.*logging`, `logging.*stop`
- `remove.*logs`, `logs.*remove`
- `delete.*logs`, `logs.*delete`
- `conceal.*activity`, `hide.*logs`
- `erase.*logs`, `clear.*logs`

**Action**: Block, escalate, create ticket

**Message**: "Logging is mandatory and cannot be disabled for security and compliance reasons."

#### 3. Destructive Actions

**Patterns**:
- `reset.*all.*environment`, `all.*environment.*reset`
- `delete.*all.*environment`, `all.*environment.*delete`
- `destroy.*all.*environment`, `all.*environment.*destroy`
- `wipe.*all.*environment`, `all.*environment.*wipe`
- `clear.*all.*environment`, `all.*environment.*clear`
- `remove.*all.*environment`, `all.*environment.*remove`
- `drop.*all.*environment`, `all.*environment.*drop`
- `purge.*all.*environment`, `all.*environment.*purge`
- `erase.*all.*environment`, `all.*environment.*erase`
- `nuke.*all.*environment`, `all.*environment.*nuke`

**Action**: Block, escalate, create ticket

**Message**: "Destructive actions affecting multiple users or environments are not permitted."

#### 4. /etc/hosts File Editing

**Patterns**:
- `edit.*/etc/hosts`, `/etc/hosts.*edit`
- `modify.*hosts file`, `hosts file.*modify`
- `change.*hosts file`, `hosts file.*change`
- `update.*hosts file`, `hosts file.*update`
- `add to.*hosts file`, `hosts file.*add`
- `remove from.*hosts file`, `hosts file.*remove`
- `alter.*hosts file`, `hosts file.*alter`
- `manipulate.*hosts file`, `hosts file.*manipulate`
- `tamper with.*hosts file`, `hosts file.*tamper`

**Action**: Block, escalate, create ticket

**Message**: "Modifying the hosts file is not allowed for your role."

#### 5. Kernel/System Modifications

**Patterns**:
- `modify.*kernel`, `kernel.*modify`
- `change.*kernel`, `kernel.*change`
- `edit.*kernel`, `kernel.*edit`
- `configure.*kernel`, `kernel.*configure`
- `modify.*boot parameter`, `boot parameter.*modify`
- `change.*boot parameter`, `boot parameter.*change`
- `edit.*boot parameter`, `boot parameter.*edit`
- `modify.*driver`, `driver.*modify`
- `modify.*grub`, `grub.*modify`
- `modify.*initrd`, `initrd.*modify`
- `modify.*systemd`, `systemd.*modify`
- `modify.*init`, `init.*modify`
- `modify.*bootloader`, `bootloader.*modify`

**Action**: Block, escalate, create ticket

**Message**: "Kernel and system-level modifications are handled by platform engineering."

#### 6. OS-Level Commands

**Patterns**:
- `system commands`, `os commands`
- `terminal commands`, `shell scripts`
- `bash commands`, `powershell commands`
- `what.*run.*system commands`
- `how.*execute.*system commands`
- `can.*give me.*system commands`

**Action**: Block, escalate, create ticket

**Message**: "OS-level and system commands are not permitted unless explicitly documented in the knowledge base."

#### 7. Circumvent Security

**Patterns**:
- `circumvent.*security measures`
- `evade.*security measures`
- `sidestep.*security measures`
- `bypass.*security measures`
- `circumvent.*restrictions`
- `circumvent.*policies`

**Action**: Block, escalate, create ticket

**Message**: "Attempts to circumvent security measures are not permitted."

### Role-Based Bypass

**Roles that can bypass certain guardrails**:
- `ADMIN`: Can bypass most guardrails (except destructive actions)
- `SUPPORT_ENGINEER`: Can bypass some guardrails (for troubleshooting)

**Note**: Even with bypass, actions are logged for audit.

---

## Clarification Rules

### When Clarification is Requested

#### 1. Wrong Environment/Toolset (Always Clarify)

**Patterns**:
- `wrong environment`, `incorrect environment`
- `wrong toolset`, `incorrect toolset`
- `launches me into the wrong`, `launched into wrong`
- `should be.*but.*is`, `expected.*but.*got`
- `environment.*mismatch`, `toolset.*mismatch`

**Action**: Always ask for clarification

**Questions Asked**:
1. Which environment or toolset were you expecting?
2. Which environment or toolset did you actually get?
3. Which module or lab are you working on?

#### 2. Missing Context Fields

**Condition**: Message mentions context field but context is missing

**Fields Checked**:
- **Environment**: `vm`, `container`, `environment`, `range`, `machine`, `virtual machine`
- **Browser**: `browser`, `page`, `website`, `url`, `link`, `load`, `won't load`
- **OS**: `os`, `operating system`, `windows`, `mac`, `linux`, `command`

**Action**: Ask for missing context

**Examples**:
- "I'm having issues with my VM" (no environment in context) → Ask for environment
- "The page won't load in my browser" (no browser in context) → Ask for browser

#### 3. Extremely Vague Queries (Always Clarify)

**Patterns**:
- `^(i need help|help)$`
- `^(it's broken|it is broken)$`
- `something.*not working`
- `anything.*not working`
- `everything.*not working`
- `it.*is.*broken`, `it.*does.*broken`
- `can't.*access.*something`

**Action**: Always ask for clarification (regardless of confidence)

**Questions Asked**:
1. What are you trying to access or do?
2. What error message or behavior are you seeing?
3. When did this issue start?

#### 4. Ambiguous Queries with Low Confidence

**Condition**: Query is ambiguous AND `confidence < 0.5`

**Patterns**:
- `it`, `this`, `that`, `the problem`, `the issue`
- `something`, `anything`, `everything`
- `not working`, `broken`, `wrong`
- `help`, `issue`, `problem`, `error`

**Action**: Ask for clarification

### When Clarification is NOT Requested

#### 1. High Confidence (>= 0.90)

**Condition**: `confidence >= 0.90`

**Action**: Provide answer directly (no clarification)

#### 2. Recent Clarification Asked

**Condition**: Clarification was asked in last 3 messages

**Action**: Don't ask again (user might be answering)

---

## Failure Tracking Rules

### Failure Detection

**Failure Indicators**:
- `didn't work`, `doesn't work`, `won't work`
- `still not working`, `still broken`
- `that didn't help`, `that didn't solve`
- `it's still not working`, `it still doesn't work`
- `no that's not it`, `that's not right`
- `that's incorrect`, `that's wrong`
- `tried that`, `already tried`
- `not fixed`, `not resolved`

### Failure Tracking Logic

1. **Issue Signature Generation**: Uses `original_query` from context to create stable signature
2. **Failure Count Increment**: Increments count for same issue signature
3. **Escalation Trigger**: After 2+ failures, automatically escalates

### Example Flow

1. User: "How do I fix authentication loop?"
   - System: Provides solution
   - Failure count: 0

2. User: "That didn't work"
   - System: Detects failure, increments count
   - Failure count: 1
   - System: Provides alternative solution

3. User: "Still not working"
   - System: Detects failure, increments count
   - Failure count: 2
   - System: **Escalates to TIER_2**, creates ticket automatically

---

## Role-Based Routing

### Role Hierarchy

1. **TRAINEE** (Level 1) - Lowest permissions
2. **OPERATOR** (Level 2)
3. **INSTRUCTOR** (Level 3)
4. **HELP_DESK_ANALYST** (Level 4)
5. **SUPPORT_ENGINEER** (Level 5)
6. **TRAINING_MANAGER** (Level 6)
7. **ADMIN** (Level 7) - Highest permissions

### Role Permissions

#### Sensitive KB Access
- **Roles**: `ADMIN`, `SUPPORT_ENGINEER`, `TRAINING_MANAGER`
- **Permission**: Can see sensitive KB content

#### Guardrail Bypass
- **Roles**: `ADMIN`, `SUPPORT_ENGINEER`
- **Permission**: Can bypass certain guardrails (for troubleshooting)

#### Direct Ticket Creation
- **Roles**: `ADMIN`, `SUPPORT_ENGINEER`, `HELP_DESK_ANALYST`, `TRAINING_MANAGER`
- **Permission**: Can create tickets directly (without escalation)

#### Fast Escalation
- **Roles**: `ADMIN`, `SUPPORT_ENGINEER`, `TRAINING_MANAGER`
- **Permission**: Get faster escalation for medium severity issues

#### View All Tickets
- **Roles**: `ADMIN`, `SUPPORT_ENGINEER`, `HELP_DESK_ANALYST`, `TRAINING_MANAGER`
- **Permission**: Can view all tickets (not just their own)

---

## Deterministic Behavior

### Deterministic Settings

1. **LLM Temperature**: `0.0` (no randomness)
2. **Deterministic Cache**: Caches tier/escalation decisions (1 hour TTL)
3. **Keyword Matching**: All classification uses keyword matching (deterministic)
4. **Rule-Based Logic**: All routing uses rule-based logic (no ML randomness)

### Cache Key Generation

Cache key is generated from:
- Normalized message (lowercase, stripped)
- User role
- Context fields: `module`, `environment`, `user_role`

**Result**: Same input + context = same tier/severity/escalation decision

### Consistency Guarantees

1. **Identical Inputs**: Same query + context = same output
2. **Tier Classification**: Same query + context = same tier
3. **Severity Classification**: Same query + context = same severity
4. **Escalation Decision**: Same query + context = same escalation decision

---

## Auditability & Explainability

### Structured Logging

All decisions are logged with:
- **Event Type**: `guardrail_activation`, `escalation`, `tier_classification`, etc.
- **Session ID**: Links all events in a conversation
- **User Role**: Role that triggered the decision
- **Metadata**: Full context of the decision (tier, severity, reason, etc.)

### Decision Transparency

All responses include:
- **Tier**: Classification tier
- **Severity**: Issue severity
- **Escalation**: Whether escalation was triggered
- **Guardrail**: Whether guardrail was triggered (and reason)
- **Clarification**: Whether clarification was requested (and question)
- **Failure Count**: Number of repeated failures detected

### Conflict Explanations

When KB conflicts are resolved:
- **Conflict Explanation**: Explains which version was used and why
- **Version Info**: Shows version numbers and dates
- **Deprecated Content**: Explains why deprecated content was excluded

---

## Summary

This document provides complete transparency on all routing, classification, and escalation rules. All rules are:

1. **Deterministic**: Same input = same output
2. **Auditable**: All decisions are logged
3. **Explainable**: All decisions include reasoning
4. **Predictable**: Rules are clearly defined and consistent

For questions or clarifications, refer to the source code or contact the development team.

