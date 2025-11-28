"""
KB Loader - loads and processes knowledge base markdown files
"""
from typing import List, Dict
import os
import frontmatter
from pathlib import Path


class KBLoader:
    """Service for loading and parsing KB markdown files"""
    
    def __init__(self, kb_path: str = None):
        if kb_path is None:
            # Default to ../kb relative to Backend folder
            # __file__ is at: Backend/app/services/kb_loader.py
            # We need to go: Backend -> demo -> kb
            backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
            # Go up one more level to get to demo/, then into kb/
            demo_dir = os.path.dirname(backend_dir)
            self.kb_path = os.path.join(demo_dir, "kb")
        else:
            self.kb_path = kb_path
    
    def load_all_documents(self) -> List[Dict]:
        """
        Load all KB markdown files and return as structured documents
        
        Returns list of documents with id, title, content, metadata
        """
        documents = []
        
        if not os.path.exists(self.kb_path):
            return documents
        
        # Load all .md files
        for file_path in Path(self.kb_path).glob("*.md"):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    post = frontmatter.load(f)
                    
                    # Extract metadata
                    metadata = post.metadata
                    content = post.content
                    
                    # Get KB ID from metadata or filename
                    kb_id = metadata.get('id', file_path.stem)
                    title = metadata.get('title', file_path.stem)
                    
                    documents.append({
                        "id": kb_id,
                        "title": title,
                        "content": content,
                        "metadata": {
                            **metadata,
                            "file_path": str(file_path),
                            "version": metadata.get('version', '1.0'),
                            "last_updated": metadata.get('last_updated', ''),
                            "tags": metadata.get('tags', [])
                        }
                    })
            except Exception as e:
                print(f"Error loading {file_path}: {e}")
                continue
        
        return documents
    
    def chunk_document(self, document: Dict, chunk_size: int = 500, overlap: int = 50) -> List[Dict]:
        """
        Split a document into smaller chunks for embedding
        
        Returns list of chunks with metadata
        """
        content = document['content']
        chunks = []
        
        # Simple chunking by paragraphs first, then by character count
        paragraphs = content.split('\n\n')
        current_chunk = ""
        
        for para in paragraphs:
            if len(current_chunk) + len(para) < chunk_size:
                current_chunk += para + "\n\n"
            else:
                if current_chunk:
                    chunks.append({
                        "id": f"{document['id']}_chunk_{len(chunks)}",
                        "title": document['title'],
                        "content": current_chunk.strip(),
                        "metadata": {
                            **document['metadata'],
                            "chunk_index": len(chunks),
                            "parent_id": document['id']
                        }
                    })
                current_chunk = para + "\n\n"
        
        # Add remaining chunk
        if current_chunk:
            chunks.append({
                "id": f"{document['id']}_chunk_{len(chunks)}",
                "title": document['title'],
                "content": current_chunk.strip(),
                "metadata": {
                    **document['metadata'],
                    "chunk_index": len(chunks),
                    "parent_id": document['id']
                }
            })
        
        return chunks

