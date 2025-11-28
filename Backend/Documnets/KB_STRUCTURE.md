# Knowledge Base Structure

## Overview

The Knowledge Base (KB) consists of Markdown files stored in the `/kb` directory. Each file contains documentation that is ingested into the vector database for semantic search and retrieval.

## File Format

### Markdown with Frontmatter

Each KB file uses Markdown format with YAML frontmatter for metadata:

```markdown
---
title: "Document Title"
version: "2.1"
deprecated: false
last_updated: "2024-01-15"
tags:
  - authentication
  - access
  - mfa
parent_id: "kb-access-authentication"
---

# Document Title

Document content here...
```

### Required Frontmatter Fields

- `title` (string): Document title
- `version` (string, optional): Version identifier (e.g., "2.1", "2024")
- `deprecated` (boolean, optional): Whether document is deprecated
- `last_updated` (date, optional): Last update date (YYYY-MM-DD)
- `tags` (array, optional): Tags for categorization
- `parent_id` (string, optional): Parent document ID for grouping

### Optional Frontmatter Fields

- `author` (string): Document author
- `category` (string): Document category
- `sensitive` (boolean): Whether content is sensitive/internal-only
- `access_level` (string): Required access level (e.g., "admin", "support")

## Current KB Files

The knowledge base includes the following documents:

1. **00-platform-overview.md**
   - Platform overview and introduction
   - Help desk purpose and capabilities

2. **01-access-and-authentication-v2.1.md**
   - Access and authentication procedures
   - Version 2.1

3. **02-authentication-policy-2023.md**
   - Authentication policy (2023 version)
   - **Note**: Deprecated in favor of 2024 version

4. **03-authentication-policy-2024.md**
   - Current authentication policy (2024 version)
   - MFA requirements and procedures

5. **04-dns-network-troubleshooting.md**
   - DNS and network troubleshooting
   - Common network issues and solutions

6. **05-logging-security-controls.md**
   - Logging, monitoring, and security controls
   - Compliance and audit requirements

7. **06-virtual-lab-recovery.md**
   - Virtual lab operations and recovery
   - Lab environment management

8. **07-tiering-escalation-sla.md**
   - Tiering, escalation, and SLA policy
   - Support tier definitions

9. **08-known-errors-catalog.md**
   - Known error catalog
   - Common issues and resolutions

10. **09-guardrails-policy.md**
    - Guardrails and security policy
    - What is and isn't allowed

11. **10-platform-limitations.md**
    - Platform limitations and constraints
    - Known limitations

## Ingestion Process

### 1. KB Loading

The `KBLoader` service (`app/services/kb_loader.py`) reads all Markdown files from the `/kb` directory and parses:
- Frontmatter metadata
- Document content
- Chunking for vector storage

### 2. Chunking Strategy

Documents are chunked into smaller pieces for better retrieval:
- **Chunk Size**: ~500-1000 characters
- **Overlap**: ~100 characters between chunks
- **Preservation**: Maintains context across chunks

### 3. Embedding Generation

Each chunk is embedded using the configured embedding model:
- **Local Model**: `all-MiniLM-L6-v2` (384 dimensions)
- **OpenAI Model**: `text-embedding-3-small` (1536 dimensions)

### 4. Vector Storage

Embeddings are stored in PostgreSQL with pgvector:
- **Table**: `kb_documents`
- **Index**: HNSW index for fast similarity search
- **Metadata**: Stored as JSONB for flexible querying

## KB Conflict Resolution

When multiple KB documents cover the same topic, the `KBConflictResolver` service:

1. **Groups** chunks by topic/parent document
2. **Prioritizes** newer versions (e.g., 2024 over 2023)
3. **Filters** deprecated content if newer versions exist
4. **Explains** which version was chosen and why

### Example Conflict

If both `02-authentication-policy-2023.md` and `03-authentication-policy-2024.md` are retrieved:

- **Resolution**: 2024 version is prioritized
- **Explanation**: "Using Authentication Policy 2024 as the authoritative source. The 2023 version is deprecated."

## Role-Based Access Control

KB content can be filtered based on user role:

- **Sensitive Content**: Tagged with `sensitive: true` or `access_level: "admin"`
- **Role Filtering**: `RoleService.filter_kb_chunks_by_role()` filters content
- **Access Levels**:
  - `trainee`, `operator`: Limited access
  - `instructor`, `help_desk_analyst`: Standard access
  - `support_engineer`, `training_manager`, `admin`: Full access

## Adding New KB Documents

### Step 1: Create Markdown File

Create a new file in `/kb` directory:

```markdown
---
title: "Your Document Title"
version: "1.0"
last_updated: "2024-01-15"
tags:
  - your-tag
---

# Your Document Title

Your content here...
```

### Step 2: Ingest into Database

Run the ingestion script:

```bash
cd Backend
source env/bin/activate
python scripts/ingest_kb.py
```

### Step 3: Verify Ingestion

Check that documents were ingested:

```bash
python scripts/verify_kb.py
```

## Updating Existing Documents

### Option 1: Update File and Re-ingest

1. Edit the Markdown file
2. Update `last_updated` in frontmatter
3. Re-run ingestion script

### Option 2: Mark as Deprecated

If replacing with a new version:

1. Set `deprecated: true` in old document
2. Create new document with higher version number
3. Re-run ingestion script

The conflict resolver will automatically prioritize the new version.

## Best Practices

### 1. Versioning

- Use semantic versioning (e.g., "1.0", "2.1")
- Or use year-based versioning (e.g., "2023", "2024")
- Always update `last_updated` when making changes

### 2. Deprecation

- Mark old versions as `deprecated: true`
- Keep deprecated documents for historical reference
- Create new versions with incremented version numbers

### 3. Tagging

- Use consistent tags across related documents
- Include relevant keywords for better retrieval
- Consider user-facing categories

### 4. Content Structure

- Use clear headings and subheadings
- Break content into logical sections
- Include examples and code snippets where relevant

### 5. Metadata

- Always include `title` and `version`
- Set `deprecated: true` for old versions
- Use `tags` for categorization
- Use `parent_id` to group related documents

## Querying the KB

### Vector Search

The system uses semantic search to find relevant KB chunks:

1. **Query Embedding**: User query is embedded
2. **Similarity Search**: Cosine similarity search in vector database
3. **Top-K Retrieval**: Returns top K most similar chunks
4. **Conflict Resolution**: Resolves conflicts between chunks
5. **Role Filtering**: Filters based on user role

### Example Query

User asks: "How do I reset my MFA device?"

1. Query is embedded
2. Vector search finds chunks about:
   - Authentication policy
   - MFA reset procedures
   - Access and authentication
3. Conflict resolver prioritizes 2024 policy over 2023
4. Role service filters sensitive content if needed
5. Top chunks are returned to LLM for response generation

## KB Maintenance

### Regular Tasks

1. **Review Deprecated Documents**: Remove or update deprecated content
2. **Update Versions**: Keep version numbers current
3. **Verify Ingestion**: Run verification script after changes
4. **Test Retrieval**: Test that queries return expected results

### Monitoring

- Check KB document count: `SELECT COUNT(*) FROM kb_documents;`
- Verify embeddings: `SELECT COUNT(*) FROM kb_documents WHERE embedding IS NOT NULL;`
- Monitor retrieval quality via analytics

## Troubleshooting

### Documents Not Appearing

1. Check file format (valid Markdown with frontmatter)
2. Verify file is in `/kb` directory
3. Check ingestion script output for errors
4. Verify database connection

### Poor Retrieval Quality

1. Improve document titles and headings
2. Add more relevant tags
3. Adjust chunking strategy
4. Update embeddings if model changed

### Version Conflicts

1. Ensure version numbers are unique
2. Mark old versions as deprecated
3. Use `parent_id` to group related documents
4. Check conflict resolver logs

## File Naming Convention

Recommended naming pattern:

```
{number}-{topic}-{version}.md
```

Examples:
- `00-platform-overview.md`
- `01-access-and-authentication-v2.1.md`
- `02-authentication-policy-2023.md`
- `03-authentication-policy-2024.md`

Numbers help with ordering, but retrieval is based on content, not filename.

## Metadata Schema

Full metadata schema:

```yaml
---
title: string (required)
version: string (optional)
deprecated: boolean (optional, default: false)
last_updated: date (optional, YYYY-MM-DD)
tags: array (optional)
parent_id: string (optional)
author: string (optional)
category: string (optional)
sensitive: boolean (optional, default: false)
access_level: string (optional)
---
```

## Summary

- KB files are Markdown with YAML frontmatter
- Documents are chunked and embedded for vector search
- Conflict resolution prioritizes newer versions
- Role-based filtering restricts sensitive content
- Regular maintenance ensures quality retrieval

