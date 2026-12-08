# Blue Whale document chunking specification

Documented retrieval design.

Source: docs/retrieval-spec.md.

## 2. Chunking

- Split on Markdown headings or checkpoint boundaries.
- Include document title, document ID derived from the relative source path, and section heading.
- Explicit document version metadata is not implemented.
- Chunk target: 1200 characters (src/chunk.py; an unsplittable long paragraph may exceed this target).
- Overlap: one paragraph when splitting long sections.
- Preserve document IDs for citation validation.
