# Folder retrieval check · v0.13.0

The [reproducible fixture](knowledge.py) creates a temporary folder with 2,000 short invoice records and three policy notes. Each file fits in one passage. The test searches the same folder before and after enabling embeddings, without generating answers.

On one Windows 11 PC running Python 3.12 and the local llama.cpp engine, keyword indexing took 9.88 seconds. All 2,003 passages had embeddings 36.62 seconds after linking, including the first search round. The CPU worker used four threads and the verified Nomic Embed Text v1.5 Q4_K_M model. Other work ran on the PC during this check.

| Query | Keyword result | Hybrid first result | Keyword median | Hybrid median |
| --- | --- | --- | ---: | ---: |
| AR-4712 | ledger-1712.txt | ledger-1712.txt | 1.9 ms | 33.7 ms |
| How much vacation can I take? | No match | hr.txt | 1.1 ms | 48.3 ms |
| Can I get my money back for driving to a customer? | No match | benefits.txt | 1.5 ms | 33.9 ms |
| Should we shut the telescope building during a storm? | No match | weather.txt | 1.6 ms | 33.3 ms |

Medians cover five calls to the local search service per query with the index ready. The hybrid test includes encoding the query. These figures exclude installation, HTTP transport to Studio, UI rendering and chat generation. The synthetic records are deliberately repetitive. This small relevance check does not establish accuracy on other collections. PDFs, spreadsheets and longer documents can create many more passages and take longer.

## Reproduce

Install the engine and [enable semantic search](../guide/files.md#living-knowledge-base) once. From the repository root, run `python docs/benchmarks/knowledge.py`. The test uses the installed engine and encoder, creates its own temporary Space and checks all four first results. It does not access your linked documents.

## Implementation

SQLite FTS5 supplies BM25 keyword matches. A separate authenticated, loopback-only CPU worker generates normalized 256-dimensional vectors for overlapping chunks. Search streams cosine scores and retains the best candidates. Numeric identifiers with keyword matches take precedence. Search time grows with the passage count. Each returned passage is checked against the current file metadata. The citation lookup requires the original Space, version and passage reference.
