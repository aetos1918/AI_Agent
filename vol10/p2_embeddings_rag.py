#!/usr/bin/env python3
"""Part 2: Append Q11-Q28 (Embeddings, Vector DBs, RAG, Advanced RAG)"""
import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))

CONTENT = """
<div class="sec" id="embeddings">
<div class="sh"><div class="si" style="background:linear-gradient(135deg,#06b6d4,#0891b2);">&#128208;</div><h2>Embeddings</h2></div>

<div class="qc" id="q11"><div class="qh" onclick="toggleQ('q11')"><div class="qn">11</div><div style="flex:1"><div class="qt">What are embeddings and why does cosine similarity work for semantic search?</div><div class="bdg"><span class="b bb">Beginner</span><span class="b bt">Embeddings</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at">Embeddings map text to dense vectors where semantic meaning determines position. "Cat" and "kitten" land close; "cat" and "automobile" far apart. cosine_similarity(A,B) = (A.B)/(||A||*||B||) measures angle, ignoring magnitude. Magnitude correlates with text length, not meaning.</p>
<pre><code>import numpy as np
def cosine_sim(a, b): return np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b))
# Semantic arithmetic: king - man + woman ≈ queen (linear structure)</code></pre>
<div class="fu"><h4>Follow-up Questions</h4><ul><li>When would you use dot product instead of cosine similarity?</li><li>What is the hubness problem in high-dimensional embedding spaces?</li><li>How does Matryoshka Representation Learning (MRL) work?</li></ul></div>
</div></div>

<div class="qc" id="q12"><div class="qh" onclick="toggleQ('q12')"><div class="qn">12</div><div style="flex:1"><div class="qt">Dense vs. sparse embeddings &mdash; when to use BM25?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">Embeddings</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<table><tr><th>Property</th><th>Dense (Semantic)</th><th>Sparse (BM25)</th></tr><tr><td>Captures</td><td>Semantic meaning, paraphrases</td><td>Exact keywords, rare terms, IDs</td></tr><tr><td>Weakness</td><td>Novel terms, typos, IDs</td><td>Synonyms, context</td></tr><tr><td>Speed</td><td>ANN index required</td><td>Inverted index, very fast</td></tr></table>
<div class="ins"><h4>&#128308; Hybrid Search with Reciprocal Rank Fusion (production best practice)</h4>
<pre><code>def rrf(rankings, k=60):
    scores = {}
    for ranked in rankings:
        for rank, doc_id in enumerate(ranked):
            scores[doc_id] = scores.get(doc_id, 0) + 1.0/(k+rank+1)
    return sorted(scores, key=scores.get, reverse=True)
# Combine dense + sparse results for best of both worlds</code></pre>
</div></div></div>

<div class="qc" id="q13"><div class="qh" onclick="toggleQ('q13')"><div class="qn">13</div><div style="flex:1"><div class="qt">What chunking strategy for a codebase vs. legal documents?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">Embeddings</span><span class="b bt">RAG</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<table><tr><th>Content</th><th>Strategy</th><th>Chunk Size</th></tr><tr><td>Codebase</td><td>AST-based (function/class boundaries)</td><td>50-300 lines</td></tr><tr><td>Legal docs</td><td>Section/clause boundaries + overlap</td><td>512-1024 tokens</td></tr><tr><td>Academic papers</td><td>Paragraph + section header prefix</td><td>256-512 tokens</td></tr><tr><td>Technical manuals</td><td>Hierarchical (parent + child chunks)</td><td>Mixed</td></tr></table>
<pre><code>import ast
class ASTChunker:
    def chunk(self, src, path):
        tree = ast.parse(src); lines = src.splitlines(); chunks = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                chunks.append({"content": "\\n".join(lines[node.lineno-1:node.end_lineno]),
                               "meta": {"name": node.name, "file": path}})
        return chunks
# Hierarchical: search child chunks (256 tokens) -> return parent content (1024 tokens) to LLM</code></pre>
</div></div>

<div class="qc" id="q14"><div class="qh" onclick="toggleQ('q14')"><div class="qn">14</div><div style="flex:1"><div class="qt">How do you choose the right embedding model for production RAG?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">Embeddings</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<table><tr><th>Model</th><th>MTEB</th><th>Cost</th><th>Best For</th></tr><tr><td>text-embedding-3-small</td><td>62.3</td><td>$0.02/1M</td><td>General, low cost</td></tr><tr><td>text-embedding-3-large</td><td>64.6</td><td>$0.13/1M</td><td>High accuracy</td></tr><tr><td>voyage-3</td><td>67.1</td><td>$0.06/1M</td><td>Best retrieval quality</td></tr><tr><td>nomic-embed-v1.5</td><td>62.4</td><td>Free (local)</td><td>Privacy, on-prem</td></tr><tr><td>bge-m3</td><td>66.5</td><td>Free (local)</td><td>Multilingual</td></tr></table>
<div class="ins"><h4>&#128308; Senior Selection Framework</h4><ul class="cl"><li>Always benchmark on YOUR data - MTEB scores are averages</li><li>Latency budget: larger dims = slower ANN search at scale</li><li>Data privacy: use local models (nomic, bge) for confidential docs</li><li>Query/doc asymmetry: use "query:" prefix for E5/BGE models</li></ul></div>
<div class="eb"><h4>&#10060; Critical Mistake</h4><p class="at">Never mix embedding models at index vs. query time - results are <strong>meaningless</strong>. Store model name as metadata with your index.</p></div>
</div></div>
</div>

<div class="sec" id="vectordb">
<div class="sh"><div class="si" style="background:linear-gradient(135deg,#10b981,#059669);">&#128451;</div><h2>Vector Databases</h2></div>

<div class="qc" id="q15"><div class="qh" onclick="toggleQ('q15')"><div class="qn">15</div><div style="flex:1"><div class="qt">How does HNSW indexing work and what are its trade-offs?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">Vector DB</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at">HNSW builds a layered graph. Bottom layer: all vectors, M nearest neighbors each. Upper layers: sparse long-range connections. Search: enter at top, greedy navigate down. O(log N) complexity.</p>
<table><tr><th>Parameter</th><th>Default</th><th>Trade-off</th></tr><tr><td>M (connections/node)</td><td>16</td><td>up M = better recall, more memory</td></tr><tr><td>ef_construction</td><td>200</td><td>up ef = better index quality, slower build</td></tr><tr><td>ef_search</td><td>50</td><td>up ef = better recall, slower queries</td></tr></table>
<pre><code>from qdrant_client.models import VectorParams, Distance, HnswConfigDiff
client.create_collection("docs",
    vectors_config=VectorParams(size=1536, distance=Distance.COSINE),
    hnsw_config=HnswConfigDiff(m=16, ef_construct=200))</code></pre>
<div class="fu"><h4>Follow-up Questions</h4><ul><li>When would you use IVF-PQ instead of HNSW?</li><li>How does pgvector's ivfflat compare to HNSW?</li><li>What is the recall vs. speed trade-off? How do you measure it?</li></ul></div>
</div></div>

<div class="qc" id="q16"><div class="qh" onclick="toggleQ('q16')"><div class="qn">16</div><div style="flex:1"><div class="qt">Chroma vs. Qdrant vs. Weaviate vs. pgvector &mdash; which for a startup?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">Vector DB</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<table><tr><th>DB</th><th>Sweet Spot</th><th>Scale</th><th>Weakness</th></tr><tr><td>Chroma</td><td>Dev/prototyping</td><td>&lt;1M vecs</td><td>No production HA/replication</td></tr><tr><td>Qdrant</td><td>Production + filtering</td><td>100M+ vecs</td><td>Newer ecosystem</td></tr><tr><td>Weaviate</td><td>Multi-modal + GraphQL</td><td>10M+ vecs</td><td>Complex ops</td></tr><tr><td>pgvector</td><td>Already using Postgres</td><td>&lt;5M w/ HNSW</td><td>Slower than dedicated</td></tr><tr><td>Pinecone</td><td>Fully managed, no ops</td><td>1B+ vecs</td><td>Vendor lock-in, cost</td></tr></table>
<div class="ins"><h4>&#128308; Senior Recommendation</h4><p class="at"><strong>Start with pgvector</strong> (zero infra) for &lt;1M vectors. Migrate to <strong>Qdrant</strong> at 10M+ or when sub-10ms p99 matters. Qdrant wins for production AI: on-disk payload indexing, sparse vector support, excellent Python client. Avoid Chroma in production. Avoid Pinecone if cost is a concern (&gt;$500/month for 10M vectors).</p></div>
</div></div>

<div class="qc" id="q17"><div class="qh" onclick="toggleQ('q17')"><div class="qn">17</div><div style="flex:1"><div class="qt">How do you implement metadata filtering efficiently in a vector database?</div><div class="bdg"><span class="b bm">Mid-Level</span><span class="b bt">Vector DB</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<pre><code>from qdrant_client.models import Filter, FieldCondition, MatchValue, Range
# Create payload index for fast filtering (do this once at setup)
client.create_payload_index("docs", "category", "keyword")
results = client.search("docs", query_vector=qv,
    query_filter=Filter(must=[
        FieldCondition("category", match=MatchValue(value="finance")),
        FieldCondition("year", range=Range(gte=2024)),
    ], must_not=[FieldCondition("archived", match=MatchValue(value=True))]),
    limit=10)</code></pre>
<p class="at"><strong>Pre-filtering</strong>: filter then ANN search - exact counts, slower for large subsets. <strong>Post-filtering</strong>: ANN then filter - faster, needs k*10 buffer to guarantee k results.</p>
</div></div>

<div class="qc" id="q18"><div class="qh" onclick="toggleQ('q18')"><div class="qn">18</div><div style="flex:1"><div class="qt">How would you design a multi-tenant vector database for a SaaS product?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">Vector DB</span><span class="b bt">Architecture</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<table><tr><th>Pattern</th><th>Isolation</th><th>When</th></tr><tr><td>Collection-per-tenant</td><td>Strong (separate indexes)</td><td>Enterprise, strict isolation</td></tr><tr><td>Namespace (Pinecone)</td><td>Logical (shared index)</td><td>Medium tenants, same schema</td></tr><tr><td>Metadata filter (tenant_id)</td><td>Soft (shared everything)</td><td>Many small SaaS tenants</td></tr></table>
<div class="ins"><h4>&#128308; Hybrid Routing Pattern</h4>
<pre><code>class MTVectorStore:
    THRESHOLD = 100_000  # docs
    async def search(self, tenant_id, query, k=10):
        tenant = await self.get_tenant(tenant_id)
        if tenant.doc_count > self.THRESHOLD:
            # Dedicated collection for large tenants
            return await self.qdrant.search(f"t_{tenant_id}", query, k)
        # Shared collection with metadata filter for small tenants
        return await self.qdrant.search("shared", query, k,
            filter=FieldCondition("tenant_id", match=MatchValue(tenant_id)))</code></pre>
</div></div></div>
</div>

<div class="sec" id="rag">
<div class="sh"><div class="si" style="background:linear-gradient(135deg,#f59e0b,#d97706);">&#128269;</div><h2>RAG Architecture</h2></div>

<div class="qc" id="q19"><div class="qh" onclick="toggleQ('q19')"><div class="qn">19</div><div style="flex:1"><div class="qt">Walk through a production RAG pipeline end-to-end</div><div class="bdg"><span class="b bm">Mid-Level</span><span class="b bt">RAG</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<div class="as"><h4>Offline Pipeline (Indexing)</h4><p class="at">Load (PDF/Word/HTML/code) &#8594; Clean (fix encoding, remove headers/footers) &#8594; Chunk (256-512 tokens, 10% overlap) &#8594; Extract metadata (title, date, source, section) &#8594; Batch embed (100-500 texts per call) &#8594; Upsert to vector DB (content hash as ID, idempotent)</p></div>
<div class="as"><h4>Online Pipeline (Query)</h4><p class="at">Optionally rewrite query &#8594; Retrieve k=20 candidates &#8594; Rerank with cross-encoder (top-5) &#8594; Assemble context (check token budget) &#8594; Generate with LLM + citation instructions &#8594; Validate faithfulness</p></div>
<pre><code>from sentence_transformers import CrossEncoder
class ProductionRAG:
    def __init__(self):
        self.retriever = QdrantRetriever()
        self.reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
    async def query(self, q):
        candidates = await self.retriever.search(q, k=20)
        scores = self.reranker.predict([(q, c.content) for c in candidates])
        top5 = [d for d,_ in sorted(zip(candidates,scores),key=lambda x:x[1],reverse=True)[:5]]
        resp = await self.llm.chat.completions.create(model="gpt-4o",
            messages=[{"role":"user","content":f"Context:{self._fmt(top5)}\nQ:{q}"}])
        return {"answer":resp.choices[0].message.content,"sources":top5}</code></pre>
</div></div>

<div class="qc" id="q20"><div class="qh" onclick="toggleQ('q20')"><div class="qn">20</div><div style="flex:1"><div class="qt">Bi-encoder vs cross-encoder &mdash; when to use each?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">RAG</span><span class="b bt">Retrieval</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<table><tr><th>Property</th><th>Bi-Encoder</th><th>Cross-Encoder</th></tr><tr><td>Architecture</td><td>Two separate BERT encoders</td><td>Single encoder, concat [query;doc]</td></tr><tr><td>Speed</td><td>Fast (pre-computed embeddings)</td><td>Slow (runs per query-doc pair)</td></tr><tr><td>Accuracy (nDCG@10)</td><td>~77-80%</td><td>~83-87%</td></tr><tr><td>Scales to</td><td>Millions of documents</td><td>~100 candidates max</td></tr><tr><td>Role in RAG</td><td>First-stage retrieval (k=20)</td><td>Second-stage reranking (20&#8594;5)</td></tr></table>
<div class="ins"><h4>&#128308; Two-Stage: The Production Standard</h4><p class="at">Retrieve-then-rerank outperforms either alone by 15-20% on answer relevance. Top cross-encoders: <code>cross-encoder/ms-marco-MiniLM-L-6-v2</code> (fast, free), <code>BAAI/bge-reranker-v2-m3</code> (multilingual), Cohere Rerank API (best managed option, $1/1000 calls).</p></div>
</div></div>

<div class="qc" id="q21"><div class="qh" onclick="toggleQ('q21')"><div class="qn">21</div><div style="flex:1"><div class="qt">How do you detect and prevent hallucination in RAG systems?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">RAG</span><span class="b bt">Quality</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at">Hallucination types: (1) <strong>Intrinsic</strong>: contradicts context (most dangerous), (2) <strong>Extrinsic</strong>: adds facts not in context (can't be verified), (3) <strong>Query-context mismatch</strong>: docs don't contain answer but LLM answers anyway.</p>
<pre><code># RAGAS faithfulness: LLM-as-judge, most accurate
from ragas.metrics import faithfulness
result = evaluate(dataset, metrics=[faithfulness])  # 0.0-1.0

# NLI-based: no LLM API needed, faster, good for production
from transformers import pipeline
nli = pipeline("text-classification", model="cross-encoder/nli-deberta-v3-small")
entailed = nli(f"{context} [SEP] {answer}")[0]["label"] == "ENTAILMENT"</code></pre>
<div class="eb"><h4>&#10060; Don't Trust "Only Answer from Context" Prompts Alone</h4><p class="at">LLMs regularly override this instruction under pressure. You need <strong>post-generation verification</strong> &mdash; check claims against retrieved docs programmatically. Prompt is a soft constraint; NLI verification is a hard check.</p></div>
</div></div>

<div class="qc" id="q22"><div class="qh" onclick="toggleQ('q22')"><div class="qn">22</div><div style="flex:1"><div class="qt">What is HyDE and when does query expansion help RAG retrieval?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">RAG</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at"><strong>HyDE (Hypothetical Document Embeddings)</strong>: generate hypothetical answer &#8594; embed it &#8594; retrieve using that embedding. Works because a fake answer is in the same embedding space as real documents.</p>
<pre><code>async def hyde(q, retriever, llm):
    hyp = await llm.chat.completions.create(model="gpt-4o-mini",
        messages=[{"role":"user","content":f"Write a paragraph answering: {q}"}])
    return await retriever.search(hyp.choices[0].message.content, k=10)

async def multi_query(q, retriever, llm):
    r = await llm.chat.completions.create(
        messages=[{"role":"user","content":f"Generate 4 search queries for: {q} Output JSON list."}])
    queries = json.loads(r.choices[0].message.content)
    seen = {}
    for query in queries:
        for doc in await retriever.search(query, k=5): seen[doc.id] = doc
    return list(seen.values())</code></pre>
<div class="ins"><h4>&#128308; When HyDE Helps vs. Hurts</h4><p class="at"><strong>Helps:</strong> short/vague queries, terminology mismatch between user and docs. <strong>Hurts:</strong> very factual queries (risk of misleading hypothetical), negation queries ("what is NOT recommended"). Always A/B test before deploying.</p></div>
</div></div>

<div class="qc" id="q23"><div class="qh" onclick="toggleQ('q23')"><div class="qn">23</div><div style="flex:1"><div class="qt">How do you build conversational RAG that handles follow-up questions?</div><div class="bdg"><span class="b bm">Mid-Level</span><span class="b bt">RAG</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at">Follow-ups like "What does it say about that?" have no meaning without prior context. Solution: <strong>query contextualization</strong> &mdash; rewrite to standalone question before retrieval.</p>
<pre><code>async def contextualize(question, history, llm):
    if not history: return question  # First turn - no rewriting needed
    hist = "\n".join([f'{m["role"]}: {m["content"]}' for m in history[-6:]])
    r = await llm.chat.completions.create(messages=[
        {"role":"system","content":"Given chat history and follow-up question, rewrite as standalone question. If already standalone, return as-is."},
        {"role":"user","content":f"History:\n{hist}\nFollow-up: {question}"}])
    return r.choices[0].message.content

async def conversational_rag(question, history):
    standalone_q = await contextualize(question, history, llm)
    docs = await retriever.search(standalone_q)
    return await generate(standalone_q, docs, history)</code></pre>
</div></div>

<div class="qc" id="q24"><div class="qh" onclick="toggleQ('q24')"><div class="qn">24</div><div style="flex:1"><div class="qt">Your RAG retrieves irrelevant documents 30% of the time. How do you debug this?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">RAG</span><span class="b bt">Debugging</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<ul class="cl"><li>Sample 50 failure cases and manually categorize: wrong topic, wrong detail level, wrong time period?</li><li>Log what was actually retrieved for each failed query - separate retrieval bugs from generation bugs</li><li>Embedding mismatch: user says "headphones", docs say "earbuds" &#8594; add domain synonyms or fine-tune embeddings</li><li>Chunk size too large: relevant topic but wrong density &#8594; reduce chunk size, add overlap</li><li>Missing metadata filters: returning outdated documents &#8594; add date/version filters</li><li>No reranker: bi-encoder surfaces topically similar but irrelevant docs &#8594; add cross-encoder reranking</li><li>Measure: build (question, expected_doc_ids) eval set, track Recall@5 and Precision@5 as logged metrics</li></ul>
<div class="ins"><h4>&#128308; The Measurement Framework</h4><p class="at">Build an evaluation set of 100-200 (question, expected_doc_ids) pairs from your data. Run retrieval against this and measure Recall@5, Precision@5, nDCG@10. This gives you a reproducible benchmark to test improvements. Without measurement, you're guessing.</p></div>
</div></div>
</div>

<div class="sec" id="advanced-rag">
<div class="sh"><div class="si" style="background:linear-gradient(135deg,#ec4899,#db2777);">&#128640;</div><h2>Advanced RAG</h2></div>

<div class="qc" id="q25"><div class="qh" onclick="toggleQ('q25')"><div class="qn">25</div><div style="flex:1"><div class="qt">What is FLARE / Self-RAG and when does iterative retrieval help?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">Advanced RAG</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<table><tr><th>Pattern</th><th>Mechanism</th><th>Best For</th></tr><tr><td>FLARE</td><td>Detect low-confidence tokens, re-retrieve mid-generation</td><td>Long-form generation requiring multiple facts</td></tr><tr><td>Self-RAG</td><td>Fine-tuned model decides when to retrieve and critiques its output</td><td>End-to-end quality control</td></tr><tr><td>Corrective RAG</td><td>Evaluate retrieval quality, web search fallback if poor</td><td>Broad domain queries</td></tr><tr><td>Agentic RAG</td><td>LLM as planner decides retrieval strategy per query</td><td>Complex multi-step questions</td></tr></table>
<div class="ins"><h4>&#128308; When to Use Iterative Retrieval</h4><p class="at">Iterative patterns add 2-5x more LLM calls per query. Only use when: (1) multi-step reasoning where later steps depend on earlier answers, (2) verification tasks requiring cross-referencing multiple sources, (3) questions needing information from multiple non-co-retrieved documents. For simple Q&amp;A, single-shot RAG covers 80% of cases.</p></div>
</div></div>

<div class="qc" id="q26"><div class="qh" onclick="toggleQ('q26')"><div class="qn">26</div><div style="flex:1"><div class="qt">How do you index and retrieve from tables, charts, and mixed-modality PDFs?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">Advanced RAG</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<ul class="cl"><li><strong>Tables:</strong> Use pdfplumber/Camelot to extract &#8594; serialize as Markdown. Store NL summary as parallel chunk for semantic search.</li><li><strong>Charts/figures:</strong> Use vision models (GPT-4V, Claude 3) to generate text descriptions &#8594; store as text chunks</li><li><strong>Scanned PDFs:</strong> OCR with unstructured "hi_res" strategy (uses layout models)</li><li><strong>Table-to-SQL:</strong> convert table headers to database schema &#8594; agent runs SQL for precise lookups</li></ul>
<pre><code>from unstructured.partition.pdf import partition_pdf
elements = partition_pdf(filename="report.pdf", strategy="hi_res",
    extract_images_in_pdf=True, extract_image_block_types=["Image","Table"])
# For images: send to vision model for text description
# For tables: serialize to Markdown + store NL summary as parallel chunk</code></pre>
</div></div>

<div class="qc" id="q27"><div class="qh" onclick="toggleQ('q27')"><div class="qn">27</div><div style="flex:1"><div class="qt">What is GraphRAG and when does it outperform standard vector RAG?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">Advanced RAG</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at">GraphRAG (Microsoft, 2024) builds a knowledge graph (entities, relationships, community summaries) from documents and uses graph traversal for retrieval. Standard RAG retrieves isolated chunks; GraphRAG traverses entity relationships.</p>
<div class="ins"><h4>&#128308; GraphRAG: When Worth It vs. Not</h4><ul class="cl"><li><strong>Multi-hop queries:</strong> "Who are the colleagues of the CEO's former mentor?" - requires following entity relationships across documents</li><li><strong>Global summarization:</strong> "What are the main themes?" - community detection surfaces high-level patterns</li><li><strong>Relationship queries:</strong> "How are these two technologies related?" - explicit edge traversal</li><li><strong>Not worth it:</strong> simple Q&amp;A, factual lookup. Standard hybrid RAG + reranking covers 80% of cases. Graph build costs $10-100 for 1M token corpus.</li></ul></div>
</div></div>

<div class="qc" id="q28"><div class="qh" onclick="toggleQ('q28')"><div class="qn">28</div><div style="flex:1"><div class="qt">How do you implement citations and grounding verification in RAG answers?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">Advanced RAG</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<pre><code>SYSTEM = """You are a precise assistant. Use ONLY the provided context.
When you use information, cite it as [1], [2], etc.
If the context doesn't contain the answer, say 'I don't have that information.'"""

def format_ctx(docs):
    return "\n\n".join([f"[{i+1}] Source: {d['meta']['source']}\n{d['content']}"
                       for i,d in enumerate(docs)])

# Verify citation numbers in answer match retrieved docs
import re
citations = [int(n) for n in re.findall(r'\[(\d+)\]', answer)]
valid = all(1 <= c <= len(docs) for c in citations)

# Check faithfulness: does each sentence trace to a cited source?
# Use NLI model per claim, or RAGAS faithfulness metric</code></pre>
</div></div>
</div>
"""

with open("ch35_interview_prep.html", "a", encoding="utf-8") as f:
    f.write(CONTENT)

print("Part 2 appended: Q11-Q28 (Embeddings, Vector DBs, RAG, Advanced RAG)")
