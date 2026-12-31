#!/usr/bin/env python3
"""Build Volume 10 HTML files by writing sections."""
import os

OUT_35 = "ch35_interview_prep.html"
OUT_36 = "ch36_system_design_interviews.html"

STYLE = """<style>
:root{--p:#6366f1;--pd:#4f46e5;--s:#22d3ee;--ok:#10b981;--warn:#f59e0b;--err:#ef4444;--bg:#0f172a;--card:#1e293b;--card2:#263548;--txt:#e2e8f0;--muted:#94a3b8;--border:#334155;--code:#0d1117;}
*{margin:0;padding:0;box-sizing:border-box;}
body{background:var(--bg);color:var(--txt);font-family:'Segoe UI',system-ui,sans-serif;line-height:1.7;}
.nav{background:var(--card);border-bottom:1px solid var(--border);padding:.6rem 2rem;display:flex;justify-content:space-between;align-items:center;position:sticky;top:0;z-index:100;}
.nav a{color:var(--muted);text-decoration:none;font-size:.82rem;margin-left:1rem;} .nav a:hover{color:var(--s);}
.hero{background:linear-gradient(135deg,#0f172a,#1e1b4b,#0f172a);border-bottom:1px solid var(--border);padding:3rem 2rem;text-align:center;}
.vb{display:inline-block;background:linear-gradient(135deg,var(--p),var(--s));color:#fff;padding:.3rem 1rem;border-radius:20px;font-size:.8rem;font-weight:700;text-transform:uppercase;margin-bottom:1rem;}
h1{font-size:2.2rem;font-weight:800;} h1 span{background:linear-gradient(135deg,var(--s),var(--p));-webkit-background-clip:text;-webkit-text-fill-color:transparent;}
.sub{color:var(--muted);font-size:1rem;max-width:700px;margin:.8rem auto 0;}
.wrap{max-width:1100px;margin:0 auto;padding:2rem;}
.sec{margin-bottom:3rem;}
.sh{display:flex;align-items:center;gap:.7rem;margin-bottom:1.2rem;padding-bottom:.6rem;border-bottom:2px solid var(--border);}
.si{width:38px;height:38px;border-radius:9px;display:flex;align-items:center;justify-content:center;font-size:1.1rem;flex-shrink:0;}
.sh h2{font-size:1.4rem;font-weight:700;}
.qc{background:var(--card);border:1px solid var(--border);border-radius:11px;margin-bottom:1.2rem;overflow:hidden;transition:border-color .2s;}
.qc:hover{border-color:var(--p);}
.qh{padding:1rem 1.4rem;cursor:pointer;display:flex;justify-content:space-between;align-items:flex-start;gap:.8rem;background:var(--card);transition:background .2s;}
.qh:hover{background:var(--card2);}
.qn{background:linear-gradient(135deg,var(--p),var(--pd));color:#fff;min-width:30px;height:30px;border-radius:7px;display:flex;align-items:center;justify-content:center;font-size:.78rem;font-weight:700;flex-shrink:0;margin-top:2px;}
.qt{font-size:.95rem;font-weight:600;flex:1;}
.bdg{display:flex;gap:.35rem;flex-wrap:wrap;margin-top:.3rem;}
.b{padding:.12rem .55rem;border-radius:11px;font-size:.68rem;font-weight:600;text-transform:uppercase;}
.bb{background:rgba(16,185,129,.15);color:var(--ok);border:1px solid rgba(16,185,129,.3);}
.bm{background:rgba(245,158,11,.15);color:var(--warn);border:1px solid rgba(245,158,11,.3);}
.bs{background:rgba(239,68,68,.15);color:var(--err);border:1px solid rgba(239,68,68,.3);}
.bt{background:rgba(99,102,241,.15);color:#818cf8;border:1px solid rgba(99,102,241,.3);}
.ti{font-size:1.1rem;color:var(--muted);transition:transform .3s;flex-shrink:0;}
.qc.open .ti{transform:rotate(180deg);}
.qb{display:none;padding:1.3rem;border-top:1px solid var(--border);}
.qc.open .qb{display:block;}
.al{font-size:.72rem;font-weight:700;text-transform:uppercase;letter-spacing:1px;color:var(--s);margin-bottom:.6rem;}
p.at{color:var(--muted);margin-bottom:.8rem;line-height:1.8;} p.at strong{color:var(--txt);}
pre{background:var(--code);border:1px solid var(--border);border-radius:7px;padding:1rem;overflow-x:auto;margin:.8rem 0;font-size:.8rem;line-height:1.55;}
code{font-family:'Cascadia Code','Fira Code',monospace;}
.kw{color:#ff7b72;}.fn{color:#d2a8ff;}.st{color:#a5d6ff;}.cm{color:#8b949e;}.num{color:#79c0ff;}.cl{color:#ffa657;}
.as{background:var(--card2);border-left:3px solid var(--p);border-radius:0 7px 7px 0;padding:.8rem 1rem;margin:.8rem 0;}
.as h4{color:var(--p);font-size:.82rem;font-weight:700;margin-bottom:.4rem;text-transform:uppercase;}
.ins{background:linear-gradient(135deg,rgba(99,102,241,.08),rgba(34,211,238,.05));border:1px solid rgba(99,102,241,.3);border-radius:7px;padding:.9rem 1.1rem;margin:.8rem 0;}
.ins h4{color:var(--s);font-size:.82rem;font-weight:700;margin-bottom:.4rem;}
.eb{background:rgba(239,68,68,.08);border:1px solid rgba(239,68,68,.3);border-radius:7px;padding:.9rem 1.1rem;margin:.8rem 0;}
.eb h4{color:var(--err);font-size:.82rem;font-weight:700;margin-bottom:.4rem;}
.fu{background:rgba(245,158,11,.08);border:1px solid rgba(245,158,11,.3);border-radius:7px;padding:.9rem 1.1rem;margin:.8rem 0;}
.fu h4{color:var(--warn);font-size:.82rem;font-weight:700;margin-bottom:.4rem;}
.fu ul{list-style:none;padding:0;} .fu li{color:var(--muted);padding:.18rem 0;font-size:.88rem;}
.fu li::before{content:'-> ';color:var(--warn);}
table{width:100%;border-collapse:collapse;margin:.8rem 0;font-size:.83rem;}
th{background:var(--card2);color:var(--s);padding:.5rem .9rem;text-align:left;border:1px solid var(--border);font-size:.77rem;text-transform:uppercase;}
td{padding:.5rem .9rem;border:1px solid var(--border);color:var(--muted);}
tr:nth-child(even) td{background:rgba(255,255,255,.02);}
ul.cl{list-style:none;padding:0;}
ul.cl li{display:flex;align-items:flex-start;gap:.6rem;padding:.4rem 0;color:var(--muted);border-bottom:1px solid rgba(255,255,255,.04);}
ul.cl li::before{content:'&#10003;';color:var(--ok);font-weight:700;flex-shrink:0;margin-top:2px;}
.info{background:rgba(34,211,238,.08);border:1px solid rgba(34,211,238,.3);border-radius:7px;padding:1rem 1.3rem;margin-bottom:1.3rem;}
.info h3{color:var(--s);margin-bottom:.4rem;} .info p{color:var(--muted);font-size:.93rem;}
.mock{background:linear-gradient(135deg,rgba(16,185,129,.08),rgba(34,211,238,.05));border:1px solid rgba(16,185,129,.3);border-radius:11px;padding:1.3rem;margin:1.3rem 0;}
.mock h3{color:var(--ok);margin-bottom:.8rem;}
.chnav{display:flex;justify-content:space-between;margin-top:2.5rem;padding-top:1.3rem;border-top:1px solid var(--border);}
.chnav a{display:flex;align-items:center;gap:.4rem;padding:.65rem 1.3rem;background:var(--card);border:1px solid var(--border);border-radius:7px;color:var(--muted);text-decoration:none;font-size:.88rem;transition:all .2s;}
.chnav a:hover{border-color:var(--p);color:var(--txt);}
.sc-card{background:var(--card);border:1px solid var(--border);border-radius:11px;padding:1.5rem;margin-bottom:1.5rem;}
.sc-card h3{color:var(--s);margin-bottom:1rem;font-size:1.1rem;}
.sc-step{display:flex;gap:1rem;margin-bottom:1rem;align-items:flex-start;}
.sc-num{background:linear-gradient(135deg,var(--p),var(--pd));color:#fff;min-width:28px;height:28px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:.78rem;font-weight:700;flex-shrink:0;margin-top:3px;}
.sc-content h4{color:var(--txt);font-size:.92rem;font-weight:600;margin-bottom:.3rem;}
.sc-content p{color:var(--muted);font-size:.88rem;}
.verdict{padding:.8rem 1rem;border-radius:7px;margin:.5rem 0;font-size:.88rem;}
.v-good{background:rgba(16,185,129,.1);border:1px solid rgba(16,185,129,.3);color:var(--ok);}
.v-bad{background:rgba(239,68,68,.1);border:1px solid rgba(239,68,68,.3);color:var(--err);}
.v-neutral{background:rgba(99,102,241,.1);border:1px solid rgba(99,102,241,.3);color:#818cf8;}
</style>"""

JS = """<script>
function toggleQ(id){document.getElementById(id).classList.toggle('open');}
function openAll(){document.querySelectorAll('.qc').forEach(c=>c.classList.add('open'));}
function closeAll(){document.querySelectorAll('.qc').forEach(c=>c.classList.remove('open'));}
</script>"""

def q(num, title, badges, body):
    b = "".join(f'<span class="b {bc}">{bt}</span>' for bc,bt in badges)
    return (f'<div class="qc" id="q{num}"><div class="qh" onclick="toggleQ(\'q{num}\')">'
            f'<div class="qn">{num}</div><div style="flex:1"><div class="qt">{title}</div>'
            f'<div class="bdg">{b}</div></div><span class="ti">&#9660;</span></div>'
            f'<div class="qb"><div class="al">Answer</div>{body}</div></div>')

def sec(id_, icon, c1, c2, title, content):
    return (f'<div class="sec" id="{id_}"><div class="sh">'
            f'<div class="si" style="background:linear-gradient(135deg,{c1},{c2});">{icon}</div>'
            f'<h2>{title}</h2></div>{content}</div>')

P = lambda t: f'<p class="at">{t}</p>'
INS = lambda h,b: f'<div class="ins"><h4>{h}</h4>{b}</div>'
ERR = lambda h,b: f'<div class="eb"><h4>{h}</h4>{b}</div>'
AS = lambda h,b: f'<div class="as"><h4>{h}</h4>{b}</div>'
FU = lambda h,items: f'<div class="fu"><h4>{h}</h4><ul>{"".join(f"<li>{i}</li>" for i in items)}</ul></div>'
TBL = lambda hdrs,rows: ('<table><tr>'+''.join(f'<th>{h}</th>' for h in hdrs)+'</tr>'
    + ''.join('<tr>'+''.join(f'<td>{c}</td>' for c in r)+'</tr>' for r in rows)+'</table>')
CL = lambda *items: '<ul class="cl">'+''.join(f'<li>{i}</li>' for i in items)+'</ul>'
PRE = lambda c: f'<pre><code>{c}</code></pre>'

KW = lambda t: f'<span class="kw">{t}</span>'
FN = lambda t: f'<span class="fn">{t}</span>'
ST = lambda t: f'<span class="st">{t}</span>'
CM = lambda t: f'<span class="cm">{t}</span>'
NUM = lambda t: f'<span class="num">{t}</span>'
CL2 = lambda t: f'<span class="cl">{t}</span>'

# =================== BUILD CH35 ===================

def build_ch35():
    sections = []

    # LLM
    s1 = ""
    s1 += q(1,"What is an LLM and how does it generate text?", [("bb","Beginner"),("bt","LLM")],
        AS("Beginner", P("An LLM predicts the next token from billions of training docs. Auto-regressive: append token, predict next, repeat.")) +
        INS("&#128308; Sampling Strategies", CL(
            "<strong>Greedy:</strong> argmax - deterministic, repetitive",
            "<strong>Temperature T:</strong> divide logits by T. T&lt;1=focused, T&gt;1=random",
            "<strong>Top-p nucleus:</strong> smallest token set cumulative prob ge p",
            "<strong>Top-k:</strong> restrict to k highest-prob tokens")) +
        PRE('def sample_token(logits, temperature=1.0, top_p=0.9):\n'
            '    scaled = logits / temperature\n'
            '    probs = np.exp(scaled - np.max(scaled)); probs /= probs.sum()\n'
            '    idx = np.argsort(probs)[::-1]\n'
            '    cut = np.searchsorted(np.cumsum(probs[idx]), top_p)\n'
            '    mask = np.zeros_like(probs); mask[idx[:cut+1]] = 1\n'
            '    filtered = probs * mask; filtered /= filtered.sum()\n'
            '    return np.random.choice(len(probs), p=filtered)') +
        FU("Follow-ups", ["Why does temperature=0 not exactly equal greedy?",
            "What is repetition penalty?", "How does speculative decoding work?"]))

    s1 += q(2,"Explain context window, tokens, and practical limits",[("bm","Mid-Level"),("bt","LLM")],
        P("A <strong>token</strong> is ~0.75 words. <strong>Context window</strong> = max total tokens (input+output) in one API call.") +
        TBL(["Model","Context","Sweet Spot"],[["GPT-4o","128K","~80K"],["Claude 3.5","200K","~100K"],
            ["Gemini 1.5 Pro","1M","~500K"],["Llama 3.1 70B","128K","~32K on-prem"]]) +
        INS("&#128308; Lost in the Middle", P("LLMs perform best on info at <strong>beginning and end</strong> of context (Liu et al., 2023). Place key RAG chunks at extremes.")) +
        ERR("&#10060; Missing token budget", P("OpenAI silently truncates from beginning when context exceeds window - your system prompt disappears! Always implement token budget management.")))

    s1 += q(3,"What is RLHF and why does it matter for production AI?",[("bs","Senior"),("bt","LLM")],
        P("<strong>RLHF</strong>: (1) SFT on human-written examples, (2) Reward Model trained on preference rankings, (3) PPO to maximize reward with KL divergence penalty.") +
        INS("&#128308; Production Implications", CL(
            "Sycophancy bias: models agree with users. Test disagreement.",
            "Reward hacking: model seems helpful but isn't. Use multi-metric eval.",
            "<strong>DPO</strong> skips reward model, trains directly from preferences - Llama 3, Mistral, Gemma.")) +
        FU("Follow-ups", ["What is Constitutional AI (CAI)?", "How does DPO differ from RLHF mathematically?", "What is alignment tax?"]))

    s1 += q(4,"Fine-tuning vs. RAG vs. prompt engineering - when to use each?",[("bs","Senior"),("bt","LLM"),("bt","Architecture")],
        TBL(["Approach","When","Cost","Freshness"],[
            ["Prompt Engineering","Style, format, persona","$0","Realtime"],
            ["RAG","Company docs, updatable data","Infra","Realtime"],
            ["Fine-Tuning","Domain style/format consistency","$$$ GPU","Frozen"],
            ["RAG + Fine-Tune","Domain expertise + current data","$$$+infra","Realtime"]]) +
        INS("&#128308; Decision Rule", P("<strong>Try prompt engineering first, then RAG, fine-tune only if both fail.</strong> Never fine-tune to inject knowledge - it becomes stale. RAG for knowledge, fine-tune for behavior.")))

    s1 += q(5,"What is quantization and how does it affect performance vs. memory?",[("bm","Mid-Level"),("bt","LLM"),("bt","Production")],
        TBL(["Format","Bits","Memory (70B)","Quality Loss"],[
            ["FP32","32","~140GB","None"],["BF16","16","~70GB","Negligible"],
            ["INT8 (GPTQ)","8","~35GB","Minimal"],["Q4_K_M","~4.5","~40GB","Small"],["Q2_K","~2.5","~22GB","Noticeable"]]) +
        PRE('from transformers import AutoModelForCausalLM, BitsAndBytesConfig\nimport torch\n'
            'bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",\n'
            '    bnb_4bit_compute_dtype=torch.bfloat16, bnb_4bit_use_double_quant=True)\n'
            'model = AutoModelForCausalLM.from_pretrained("meta-llama/Llama-3-70b-hf",\n'
            '    quantization_config=bnb, device_map="auto")'))

    sections.append(sec("llm","&#129504;","#6366f1","#4f46e5","LLM Fundamentals", s1))

    # TRANSFORMERS
    s2 = ""
    s2 += q(6,"Explain multi-head attention - what problem does it solve?",[("bm","Mid-Level"),("bt","Transformer")],
        P("Formula: Attention(Q,K,V) = softmax(QKT / sqrt(d_k)) * V") +
        AS("Q/K/V Intuition", CL("<strong>Q (Query):</strong> What am I looking for?",
            "<strong>K (Key):</strong> What do I offer?","<strong>V (Value):</strong> What do I contain?",
            "<strong>sqrt(d_k) scaling:</strong> Prevents large dot products, stabilizes gradients")) +
        INS("&#128308; Why Multiple Heads?", P("Each head learns different relationship types: syntax, coreference, positions, semantics. Outputs concatenated and projected. GPT-4 has 96 heads per layer.")) +
        FU("Follow-ups", ["What is KV cache?","What is Flash Attention?","What is GQA used in Llama 3?"]))

    s2 += q(7,"What is KV cache and why is it critical for production LLM serving?",[("bs","Senior"),("bt","Transformer"),("bt","Production")],
        P("Without KV cache: every new token recomputes K&amp;V for ALL previous tokens - O(n squared). KV cache stores K/V matrices; only new token Q/K/V computed each step.") +
        INS("&#128308; Production Techniques", CL(
            "<strong>PagedAttention (vLLM):</strong> non-contiguous KV pages like virtual memory, 24x higher throughput",
            "<strong>Prefix caching:</strong> cache KV for repeated system prompts across requests",
            "<strong>GQA/MQA:</strong> fewer KV heads = smaller cache (Llama 3)")) +
        PRE('from vllm import LLM, SamplingParams\n'
            'llm = LLM(model="meta-llama/Llama-3-70b-Instruct", tensor_parallel_size=4,\n'
            '    gpu_memory_utilization=0.90, enable_prefix_caching=True)\n'
            'outputs = llm.generate(prompts, SamplingParams(temperature=0.7, max_tokens=512))'))

    s2 += q(8,"What is Flash Attention and what engineering problem does it solve?",[("bs","Senior"),("bt","Transformer")],
        P("Standard attention is <strong>memory-bound</strong>: reading/writing N x N attention matrix to HBM is the bottleneck. For N=8K context = 64M floats per head per layer.") +
        INS("&#128308; Flash Attention Innovation (Dao et al., 2022)", CL(
            "<strong>Tiling:</strong> process Q,K,V in SRAM-fitting blocks with online softmax",
            "<strong>Recomputation:</strong> recompute in backward pass instead of storing N x N",
            "<strong>Result:</strong> 2-4x faster, O(N) memory vs O(N squared). FA2 and FA3 now standard.")))

    s2 += q(9,"What is RoPE and how does it enable long-context extension?",[("bs","Senior"),("bt","Transformer")],
        P("RoPE encodes position by rotating Q/K vectors. The dot product Q*K captures relative position after rotation - no need to add absolute position to embeddings.") +
        TBL(["Method","Used In","Property"],[
            ["Sinusoidal","Original Transformer","Fixed, extrapolates poorly"],
            ["Learned","GPT-2, BERT","Fixed max length"],
            ["ALiBi","MPT, BLOOM","Attention bias, good length generalization"],
            ["RoPE","Llama, Mistral","Relative positions, extends well"]]) +
        INS("&#128308; YaRN / LongRoPE", P("Extend context by modifying rotation frequencies. Llama 3.1 extended 8K to 128K without full retraining.")))

    s2 += q(10,"Encoder-only vs decoder-only vs encoder-decoder transformers",[("bb","Beginner"),("bt","Transformer")],
        TBL(["Architecture","Attention","Models","Best For"],[
            ["Encoder-only","Bidirectional","BERT, E5, BGE","Embeddings, classification"],
            ["Decoder-only","Causal","GPT-4, Llama, Claude","Generation, chat, reasoning"],
            ["Encoder-Decoder","Both + cross-attn","T5, BART, Whisper","Translation, summarization, ASR"]]) +
        INS("&#128308; Why Decoder-Only Won", P("GPT-3 showed large autoregressive models can do everything via text generation. Single objective at massive scale beats specialized architectures.")))

    sections.append(sec("transformers","&#9889;","#8b5cf6","#6366f1","Transformer Architecture", s2))

    # EMBEDDINGS
    s3 = ""
    s3 += q(11,"What are embeddings and why does cosine similarity work?",[("bb","Beginner"),("bt","Embeddings")],
        P("Embeddings map text to dense vectors where semantic meaning determines position. 'Cat' and 'kitten' land close; 'cat' and 'automobile' far apart.") +
        P("cosine_similarity(A,B) = (A dot B)/(||A|| * ||B||) - measures angle, ignoring magnitude.") +
        PRE('def cosine_sim(a, b):\n    return np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b))\n# king - man + woman ≈ queen (linear structure of embedding space)') +
        FU("Follow-ups", ["When to use dot product instead of cosine?","What is hubness problem in high-dim spaces?","How does Matryoshka Representation Learning work?"]))

    s3 += q(12,"Dense vs. sparse embeddings - when to use BM25?",[("bs","Senior"),("bt","Embeddings")],
        TBL(["Property","Dense (Semantic)","Sparse (BM25)"],[
            ["Captures","Semantic meaning, paraphrases","Exact keywords, rare terms, IDs"],
            ["Weakness","Novel terms, typos, IDs","Synonyms, context"],
            ["Speed","ANN index required","Inverted index, very fast"]]) +
        INS("&#128308; Hybrid Search with RRF (production best practice)",
            PRE('def rrf(rankings, k=60):\n    scores={}\n'
                '    for ranked in rankings:\n'
                '        for rank, doc_id in enumerate(ranked):\n'
                '            scores[doc_id]=scores.get(doc_id,0)+1.0/(k+rank+1)\n'
                '    return sorted(scores, key=scores.get, reverse=True)')))

    s3 += q(13,"What chunking strategy for a codebase vs. legal documents?",[("bs","Senior"),("bt","Embeddings"),("bt","RAG")],
        TBL(["Content","Strategy","Chunk Size"],[
            ["Codebase","AST-based (function/class boundaries)","50-300 lines"],
            ["Legal docs","Section/clause boundaries + overlap","512-1024 tokens"],
            ["Academic papers","Paragraph + section header prefix","256-512 tokens"],
            ["Technical manuals","Hierarchical (parent + child chunks)","Mixed"]]) +
        PRE('import ast\nclass ASTChunker:\n    def chunk(self, src, path):\n'
            '        tree=ast.parse(src); lines=src.splitlines(); chunks=[]\n'
            '        for node in ast.walk(tree):\n'
            '            if isinstance(node,(ast.FunctionDef,ast.ClassDef)):\n'
            '                chunks.append({"content":"\\n".join(lines[node.lineno-1:node.end_lineno]),\n'
            '                               "meta":{"name":node.name,"file":path}})\n'
            '        return chunks'))

    s3 += q(14,"How do you choose the right embedding model for production RAG?",[("bs","Senior"),("bt","Embeddings")],
        TBL(["Model","MTEB","Cost","Best For"],[
            ["text-embedding-3-small","62.3","$0.02/1M","General, low cost"],
            ["text-embedding-3-large","64.6","$0.13/1M","High accuracy"],
            ["voyage-3","67.1","$0.06/1M","Best retrieval quality"],
            ["nomic-embed-v1.5","62.4","Free (local)","Privacy, on-prem"],
            ["bge-m3","66.5","Free (local)","Multilingual"]]) +
        ERR("&#10060; Critical Mistake", P("Never mix embedding models at index vs. query time - results are <strong>meaningless</strong>. Store model name as metadata with your index.")))

    sections.append(sec("embeddings","&#128208;","#06b6d4","#0891b2","Embeddings", s3))

    # VECTOR DBs
    s4 = ""
    s4 += q(15,"How does HNSW indexing work and what are its trade-offs?",[("bs","Senior"),("bt","Vector DB")],
        P("HNSW builds a layered graph. Bottom layer: all vectors, M nearest neighbors each. Upper layers: sparse long-range connections. Search: enter top, greedy navigate down. O(log N).") +
        TBL(["Parameter","Default","Trade-off"],[
            ["M (connections)","16","up M = better recall, more memory"],
            ["ef_construction","200","up ef = better quality, slower build"],
            ["ef_search","50","up ef = better recall, slower queries"]]) +
        PRE('from qdrant_client.models import VectorParams, Distance, HnswConfigDiff\n'
            'client.create_collection("docs",\n'
            '    vectors_config=VectorParams(size=1536, distance=Distance.COSINE),\n'
            '    hnsw_config=HnswConfigDiff(m=16, ef_construct=200))'))

    s4 += q(16,"Chroma vs. Qdrant vs. Weaviate vs. pgvector - which for a startup?",[("bs","Senior"),("bt","Vector DB")],
        TBL(["DB","Sweet Spot","Scale","Weakness"],[
            ["Chroma","Dev/prototyping","&lt;1M vecs","No production HA"],
            ["Qdrant","Production + filtering","100M+ vecs","Newer ecosystem"],
            ["Weaviate","Multi-modal + GraphQL","10M+ vecs","Complex ops"],
            ["pgvector","Already using Postgres","&lt;5M w/ HNSW","Slower than dedicated"],
            ["Pinecone","Fully managed, no ops","1B+ vecs","Vendor lock-in, cost"]]) +
        INS("&#128308; Recommendation", P("<strong>Start with pgvector</strong> (zero infra) for &lt;1M vectors. Migrate to <strong>Qdrant</strong> at 10M+. Avoid Chroma in production. Avoid Pinecone if cost matters.")))

    s4 += q(17,"How do you implement metadata filtering efficiently in a vector database?",[("bm","Mid-Level"),("bt","Vector DB")],
        PRE('from qdrant_client.models import Filter, FieldCondition, MatchValue, Range\nclient.create_payload_index("docs", "category", "keyword")\n'
            'results = client.search("docs", query_vector=qv,\n'
            '    query_filter=Filter(must=[\n'
            '        FieldCondition("category", match=MatchValue(value="finance")),\n'
            '        FieldCondition("year", range=Range(gte=2024)),\n'
            '    ]), limit=10)') +
        P("<strong>Pre-filtering</strong>: filter then ANN search - exact counts, slower for large subsets. <strong>Post-filtering</strong>: ANN then filter - faster, needs k*10 buffer."))

    s4 += q(18,"How would you design a multi-tenant vector database for a SaaS product?",[("bs","Senior"),("bt","Vector DB"),("bt","Architecture")],
        TBL(["Pattern","Isolation","When"],[
            ["Collection-per-tenant","Strong","Enterprise, strict isolation"],
            ["Namespace","Logical","Medium tenants, same schema"],
            ["Metadata filter (tenant_id)","Soft","Many small tenants (SaaS)"]]) +
        INS("&#128308; Hybrid Routing Pattern",
            PRE('class MTVectorStore:\n    THRESHOLD = 100_000\n'
                '    async def search(self, tenant_id, query, k=10):\n'
                '        tenant = await self.get_tenant(tenant_id)\n'
                '        if tenant.doc_count > self.THRESHOLD:\n'
                '            return await self.qdrant.search(f"t_{tenant_id}", query, k)\n'
                '        return await self.qdrant.search("shared", query, k,\n'
                '            filter=FieldCondition("tenant_id", match=MatchValue(tenant_id)))')))

    sections.append(sec("vectordb","&#128451;","#10b981","#059669","Vector Databases", s4))

    # RAG
    s5 = ""
    s5 += q(19,"Walk through a production RAG pipeline end-to-end",[("bm","Mid-Level"),("bt","RAG")],
        AS("Offline (Indexing)", P("Load -> Clean -> Chunk (256-512 tokens, 10% overlap) -> Metadata -> Batch embed (100-500) -> Upsert (hash=ID, idempotent)")) +
        AS("Online (Query)", P("Rewrite query -> Retrieve (k=20) -> Rerank cross-encoder (top-5) -> Assemble context -> Generate (LLM + citations) -> Validate")) +
        PRE('class ProductionRAG:\n    async def query(self, q):\n'
            '        candidates = await self.retriever.search(q, k=20)\n'
            '        scores = self.reranker.predict([(q, c.content) for c in candidates])\n'
            '        top5 = [d for d,_ in sorted(zip(candidates,scores),\n'
            '                key=lambda x:x[1],reverse=True)[:5]]\n'
            '        resp = await self.llm.chat.completions.create(model="gpt-4o",\n'
            '            messages=[{"role":"user","content":f"Context:{self._fmt(top5)}\\nQ:{q}"}])\n'
            '        return {"answer":resp.choices[0].message.content,"sources":top5}'))

    s5 += q(20,"Bi-encoder vs cross-encoder - when to use each?",[("bs","Senior"),("bt","RAG")],
        TBL(["Property","Bi-Encoder","Cross-Encoder"],[
            ["Speed","Fast (pre-computed embeddings)","Slow (runs per query-doc pair)"],
            ["Accuracy (nDCG@10)","~77-80%","~83-87%"],
            ["Scales to","Millions of docs","~100 candidates max"],
            ["Role in RAG","First-stage retrieval (k=20)","Second-stage reranking (20->5)"]]) +
        INS("&#128308; Two-Stage: The Production Standard", P("Retrieve-then-rerank outperforms either alone by 15-20%. Top rerankers: cross-encoder/ms-marco-MiniLM-L-6-v2 (fast), BAAI/bge-reranker-v2-m3 (multilingual), Cohere Rerank API (best managed).")))

    s5 += q(21,"How do you detect and prevent hallucination in RAG systems?",[("bs","Senior"),("bt","RAG"),("bt","Quality")],
        P("Types: (1) <strong>Intrinsic</strong>: contradicts context, (2) <strong>Extrinsic</strong>: adds facts not in context, (3) <strong>Query-context mismatch</strong>: docs don't contain answer but LLM answers.") +
        PRE('# RAGAS faithfulness (LLM-as-judge)\nfrom ragas.metrics import faithfulness\nresult = evaluate(dataset, metrics=[faithfulness])  # 0.0-1.0\n\n'
            '# NLI-based verification (no LLM API, faster)\nnli = pipeline("text-classification", model="cross-encoder/nli-deberta-v3-small")\n'
            'entailed = nli(f"{context} [SEP] {answer}")[0]["label"] == "ENTAILMENT"') +
        ERR("&#10060; Don't Trust 'Answer Only from Context' Prompts", P("LLMs regularly override this. You need <strong>post-generation verification</strong> - check claims against retrieved docs programmatically.")))

    s5 += q(22,"What is HyDE and when does query expansion help RAG retrieval?",[("bs","Senior"),("bt","RAG")],
        P("<strong>HyDE</strong>: generate hypothetical answer -> embed it -> retrieve using that embedding. Works because a fake answer lands in the same embedding space as real documents.") +
        PRE('async def hyde(q, retriever, llm):\n'
            '    hyp = await llm.chat.completions.create(model="gpt-4o-mini",\n'
            '        messages=[{"role":"user","content":f"Write a paragraph answering: {q}"}])\n'
            '    return await retriever.search(hyp.choices[0].message.content, k=10)') +
        INS("&#128308; When HyDE Helps vs. Hurts", P("<strong>Helps:</strong> short/vague queries, terminology mismatch. <strong>Hurts:</strong> very factual queries, negation queries. Always A/B test.")))

    s5 += q(23,"How do you build conversational RAG that handles follow-up questions?",[("bm","Mid-Level"),("bt","RAG")],
        P("Follow-ups like 'What does it say about that?' are ambiguous. Solution: <strong>query contextualization</strong> - rewrite to standalone question before retrieval.") +
        PRE('async def contextualize(question, history, llm):\n'
            '    if not history: return question\n'
            '    hist = "\\n".join([f\'{m["role"]}: {m["content"]}\' for m in history[-6:]])\n'
            '    r = await llm.chat.completions.create(messages=[\n'
            '        {"role":"system","content":"Rewrite as standalone question using history."},\n'
            '        {"role":"user","content":f"History:\\n{hist}\\nQuestion: {question}"}])\n'
            '    return r.choices[0].message.content'))

    s5 += q(24,"Your RAG retrieves irrelevant docs 30% of the time. How do you debug this?",[("bs","Senior"),("bt","RAG"),("bt","Debugging")],
        CL("Sample 50 failure cases - categorize: wrong topic, wrong detail, wrong time?",
           "Log what was actually retrieved for each failed query - separate retrieval from generation bugs",
           "Embedding mismatch: 'headphones' vs 'earbuds' -> add synonyms or fine-tune embeddings",
           "Chunk size too large -> reduce chunk size, increase overlap",
           "Missing metadata filters -> add date/version filters",
           "No reranker -> add cross-encoder reranking step",
           "Measure: build (question, expected_doc_ids) eval set, track Recall@5 and Precision@5"))

    sections.append(sec("rag","&#128269;","#f59e0b","#d97706","RAG Architecture", s5))

    # ADVANCED RAG
    s6 = ""
    s6 += q(25,"What is FLARE/Self-RAG and when does iterative retrieval help?",[("bs","Senior"),("bt","Advanced RAG")],
        TBL(["Pattern","Mechanism","Best For"],[
            ["FLARE","Detect low-confidence tokens, re-retrieve mid-generation","Long-form generation"],
            ["Self-RAG","Fine-tuned model decides when to retrieve & critiques output","End-to-end quality"],
            ["Corrective RAG","Evaluate retrieval quality, web search fallback","Broad domain queries"],
            ["Agentic RAG","LLM as planner decides retrieval strategy","Multi-step questions"]]) +
        INS("&#128308; Cost Warning", P("Iterative patterns add 2-5x more LLM calls. Use only when: multi-step reasoning, verification needing cross-referencing. Single-shot RAG covers 80% of cases.")))

    s6 += q(26,"How do you handle tables, charts, and mixed-modality PDFs in RAG?",[("bs","Senior"),("bt","Advanced RAG")],
        CL("Tables: use pdfplumber/Camelot -> serialize as Markdown. Store NL summary as parallel chunk.",
           "Charts: use GPT-4V/Claude 3 to generate text descriptions -> store as text chunks",
           "Scanned PDFs: OCR with unstructured 'hi_res' strategy",
           "Table-to-SQL: convert headers to schema -> agent runs SQL for precise lookups") +
        PRE('from unstructured.partition.pdf import partition_pdf\nelements = partition_pdf(filename="report.pdf", strategy="hi_res",\n'
            '    extract_images_in_pdf=True, extract_image_block_types=["Image","Table"])'))

    s6 += q(27,"What is GraphRAG and when does it outperform vector RAG?",[("bs","Senior"),("bt","Advanced RAG")],
        P("GraphRAG (Microsoft, 2024) builds a knowledge graph (entities, relationships, communities) and uses graph traversal. Standard RAG retrieves isolated chunks; GraphRAG traverses relationships.") +
        INS("&#128308; GraphRAG: When Worth It", CL(
            "Multi-hop: 'Who are colleagues of the CEO's mentor?' - entity relationship following",
            "Global summarization: 'What are the main themes?' - community detection",
            "<strong>Not worth it:</strong> simple Q&A. Graph build costs $10-100 for 1M token corpus.")))

    s6 += q(28,"How do you implement citations and grounding verification in RAG?",[("bs","Senior"),("bt","Advanced RAG")],
        PRE('def format_ctx(docs):\n'
            '    return "\\n\\n".join([f"[{i+1}] {d[\'meta\'][\'source\']}:\\n{d[\'content\']}"\n'
            '                       for i,d in enumerate(docs)])\n\nimport re\n'
            'citations = [int(n) for n in re.findall(r\'\\[(\\d+)\\]\', answer)]\n'
            'valid = all(1 <= c <= len(docs) for c in citations)'))

    sections.append(sec("advanced-rag","&#128640;","#ec4899","#db2777","Advanced RAG", s6))

    # FASTAPI
    s7 = ""
    s7 += q(29,"How do you structure a production FastAPI AI service with dependency injection?",[("bs","Senior"),("bt","FastAPI")],
        PRE('from fastapi import FastAPI, Depends\nfrom contextlib import asynccontextmanager\nfrom functools import lru_cache\n\n'
            '@lru_cache\ndef get_settings(): return Settings()\n\n'
            'async def get_rag(s=Depends(get_settings)): return RAGService(s)\n\n'
            '@asynccontextmanager\nasync def lifespan(app):\n'
            '    app.state.rag = RAGService(get_settings())\n'
            '    yield\n    await app.state.rag.close()\n\n'
            'app = FastAPI(lifespan=lifespan)\n\n'
            '@app.post("/query")\nasync def query(req: QueryRequest, rag=Depends(get_rag)):\n'
            '    return {"answer": await rag.query(req.question)}') +
        INS("&#128308; Production Patterns", CL(
            "Use lifespan context manager (not deprecated startup/shutdown)",
            "lru_cache on settings - avoids re-reading .env per request",
            "Inject via Depends - makes testing easy with mocks",
            "Add middleware for: request ID, timing, rate limiting, errors")))

    s7 += q(30,"How do you implement SSE streaming for LLM responses in FastAPI?",[("bm","Mid-Level"),("bt","FastAPI")],
        PRE('from fastapi.responses import StreamingResponse\nimport json\n\n'
            'async def stream_llm(q, llm):\n'
            '    stream = await llm.chat.completions.create(\n'
            '        model="gpt-4o", messages=[{"role":"user","content":q}], stream=True)\n'
            '    async for chunk in stream:\n'
            '        delta = chunk.choices[0].delta.content or ""\n'
            '        if delta: yield f\'data: {json.dumps({"token":delta})}\\n\\n\'\n'
            '    yield "data: [DONE]\\n\\n"\n\n'
            '@app.post("/stream")\nasync def stream_ep(req: QueryRequest):\n'
            '    return StreamingResponse(stream_llm(req.question, app.state.llm),\n'
            '        media_type="text/event-stream",\n'
            '        headers={"X-Accel-Buffering":"no"})  # Disable nginx buffering'))

    s7 += q(31,"How do you implement rate limiting and authentication in a FastAPI AI API?",[("bs","Senior"),("bt","FastAPI")],
        PRE('import hashlib, time\nfrom fastapi.security import HTTPBearer\n\n'
            'async def verify_key(creds=Security(HTTPBearer())):\n'
            '    h = hashlib.sha256(creds.credentials.encode()).hexdigest()\n'
            '    if h not in VALID_KEY_HASHES: raise HTTPException(401)\n'
            '    return creds.credentials\n\n'
            'async def rate_limit(key, limit=60, window=60):\n'
            '    now = time.time(); pipe = redis.pipeline()\n'
            '    pipe.zremrangebyscore(key,0,now-window)\n'
            '    pipe.zadd(key,{str(now):now}); pipe.zcard(key); pipe.expire(key,window)\n'
            '    count = (await pipe.execute())[2]\n'
            '    if count > limit: raise HTTPException(429,headers={"Retry-After":str(window)})'))

    s7 += q(32,"How do you handle LLM API failures with retries and circuit breakers?",[("bs","Senior"),("bt","FastAPI"),("bt","Production")],
        PRE('class CircuitBreaker:\n    def __init__(self, threshold=3, timeout=60):\n'
            '        self.state="closed"; self.failures=0; self.threshold=threshold\n'
            '        self.timeout=timeout; self.last_fail=0\n'
            '    async def call(self, fn, *args):\n'
            '        if self.state=="open":\n'
            '            if time.time()-self.last_fail > self.timeout: self.state="half_open"\n'
            '            else: raise Exception("Circuit open")\n'
            '        try:\n'
            '            r=await fn(*args); self.failures=0; self.state="closed"; return r\n'
            '        except:\n'
            '            self.failures+=1; self.last_fail=time.time()\n'
            '            if self.failures>=self.threshold: self.state="open"\n'
            '            raise'))

    sections.append(sec("fastapi","&#9889;","#06b6d4","#0891b2","FastAPI", s7))

    # ASYNC
    s8 = ""
    s8 += q(33,"What is the difference between gather, asyncio.wait, and TaskGroup?",[("bs","Senior"),("bt","Async")],
        PRE('# gather: run all concurrently, return_exceptions avoids short-circuit\nresults = await asyncio.gather(embed(q1),embed(q2),embed(q3), return_exceptions=True)\n\n'
            '# TaskGroup (Python 3.11+): structured concurrency\nasync with asyncio.TaskGroup() as tg:\n'
            '    t1=tg.create_task(fetch_docs(q))\n    t2=tg.create_task(get_user_ctx(uid))\n'
            '# Both complete or both cancel if either fails\n\n'
            '# Semaphore: limit concurrent LLM calls vs rate limits\nsem = asyncio.Semaphore(10)\n'
            'async def bounded(p):\n    async with sem: return await llm.complete(p)\n'
            'results = await asyncio.gather(*[bounded(p) for p in prompts])') +
        INS("&#128308; AI Engineering Async Patterns", CL(
            "Use Semaphore(10-50) when calling LLM APIs concurrently to stay within rate limits",
            "Use TaskGroup for structured concurrency (Python 3.11+) - cleaner error handling",
            "Use gather(return_exceptions=True) when partial failures are acceptable",
            "Batch embeddings: 100-500 texts per API call, parallelize batches with semaphore")))

    s8 += q(34,"What are common async pitfalls in AI applications? How do you debug them?",[("bs","Senior"),("bt","Async")],
        CL("Blocking event loop: time.sleep(), CPU-heavy code inside async. Use asyncio.sleep() or run_in_executor()",
           "Forgetting await: coroutines return objects, not values. result = llm.complete() is a bug.",
           "Not closing async clients: httpx.AsyncClient, AsyncOpenAI must be closed. Use as context manager.",
           "Race conditions in shared state: use asyncio.Lock()") +
        PRE('# WRONG: blocks event loop for 5s\nasync def bad(): time.sleep(5)\n'
            '# RIGHT\nasync def good(): await asyncio.sleep(5)\n'
            '# CPU work in thread pool\nasync def cpu_work(data):\n'
            '    loop=asyncio.get_event_loop()\n    return await loop.run_in_executor(None, heavy_fn, data)'))

    s8 += q(35,"How do you async batch-embed large document collections efficiently?",[("bm","Mid-Level"),("bt","Async")],
        PRE('async def embed_docs(texts, batch_size=100, max_concurrent=5, model="text-embedding-3-small"):\n'
            '    client = AsyncOpenAI()\n    sem = asyncio.Semaphore(max_concurrent)\n'
            '    async def embed_batch(batch):\n'
            '        async with sem:\n'
            '            resp = await client.embeddings.create(input=batch, model=model)\n'
            '            return [item.embedding for item in resp.data]\n'
            '    batches = [texts[i:i+batch_size] for i in range(0,len(texts),batch_size)]\n'
            '    results = await asyncio.gather(*[embed_batch(b) for b in batches])\n'
            '    return [emb for batch in results for emb in batch]'))

    s8 += q(36,"What is the difference between threads, processes, and asyncio in Python?",[("bm","Mid-Level"),("bt","Async")],
        TBL(["Model","Best For","GIL","Overhead"],[
            ["asyncio","I/O-bound: HTTP, DB, LLM APIs","N/A (single thread)","Minimal"],
            ["Threading","I/O-bound with blocking libs","Limits CPU parallelism","Low"],
            ["Multiprocessing","CPU-bound: ML inference, embeddings","Bypassed","High (spawn cost)"]]) +
        INS("&#128308; For AI Engineering", P("FastAPI + asyncio handles LLM API calls (I/O bound) excellently. For CPU-bound work (embedding inference with local models), use ProcessPoolExecutor. Never block the event loop with sync torch operations.")))

    sections.append(sec("async","&#128256;","#8b5cf6","#7c3aed","Async Python", s8))

    # AI AGENTS
    s9 = ""
    s9 += q(37,"What is the ReAct pattern and how does it enable tool-using agents?",[("bm","Mid-Level"),("bt","Agents")],
        P("ReAct (Reasoning + Acting) interleaves thinking and tool use: Thought -> Action -> Observation -> Thought -> ... -> Final Answer. This allows the LLM to plan, execute tools, and adjust based on results.") +
        PRE('from langchain.agents import create_react_agent\nfrom langchain_core.tools import tool\n\n'
            '@tool\ndef search_docs(query: str) -> str:\n'
            '    """Search the knowledge base for relevant documents."""\n'
            '    results = retriever.search(query)\n'
            '    return "\\n".join([r.content for r in results[:3]])\n\n'
            '@tool\ndef run_sql(query: str) -> str:\n'
            '    """Execute SQL query and return results as CSV."""\n'
            '    return db.execute(query).to_csv()\n\n'
            'agent = create_react_agent(llm, [search_docs, run_sql], prompt)') +
        FU("Follow-ups", ["Difference between ReAct and Plan-and-Execute?","How to prevent agent loops (infinite tool calling)?","Function calling vs. ReAct?"]))

    s9 += q(38,"How do you implement agent memory - short-term, long-term, and episodic?",[("bs","Senior"),("bt","Agents")],
        TBL(["Type","Storage","Scope","Use"],[
            ["Short-term (working)","In context window","Current conversation","Conversation history"],
            ["Long-term (semantic)","Vector DB","Across sessions","User preferences, past context"],
            ["Episodic","DB + summaries","Past interactions","'Last time we discussed...'"],
            ["Procedural","System prompt / tools","Always active","How to perform tasks"]]) +
        PRE('class AgentMemory:\n    def __init__(self, vector_store, max_tokens=8000):\n'
            '        self.short_term: list = []\n        self.vector_store = vector_store\n'
            '    async def add(self, role: str, content: str):\n'
            '        self.short_term.append({"role": role, "content": content})\n'
            '        if count_tokens(str(self.short_term)) > 8000:\n'
            '            await self._summarize_and_archive()\n'
            '    async def recall(self, query: str) -> list[str]:\n'
            '        results = await self.vector_store.search(query, k=3)\n'
            '        return [r.content for r in results]'))

    s9 += q(39,"How do you design a multi-agent system for a complex task?",[("bs","Senior"),("bt","Agents"),("bt","Architecture")],
        P("Multi-agent patterns:") +
        CL("<strong>Supervisor-Worker:</strong> Orchestrator decomposes task -> dispatches to specialist agents -> aggregates results",
           "<strong>Pipeline:</strong> Sequential agents (Research -> Write -> Review -> Edit)",
           "<strong>Competitive:</strong> Multiple agents solve independently -> best answer selected",
           "<strong>Hierarchical:</strong> Teams of agents with their own supervisors") +
        INS("&#128308; Production Design Principles", CL(
            "Define clear input/output contracts for each agent (use Pydantic models)",
            "Add timeouts per agent to prevent one slow agent from blocking everything",
            "Log every agent's reasoning trace for debugging",
            "Test agents individually before combining - integration bugs are hard to diagnose")))

    s9 += q(40,"What are the most common failure modes of AI agents in production?",[("bs","Senior"),("bt","Agents")],
        CL("<strong>Hallucinated tool calls:</strong> LLM invents tool parameters or calls non-existent tools. Fix: strict JSON schema validation, Pydantic models.",
           "<strong>Infinite loops:</strong> Agent keeps calling tools without converging. Fix: max_iterations limit, detect repeated actions.",
           "<strong>Context overflow:</strong> Long agent trajectories exceed context window. Fix: summarize tool results, truncate old observations.",
           "<strong>Tool failures cascade:</strong> One tool error confuses the agent. Fix: tool error handling, clear error messages back to agent.",
           "<strong>Prompt injection via tool output:</strong> Malicious content in tool results overrides instructions. Fix: sanitize tool outputs."))

    sections.append(sec("agents","&#129302;","#f59e0b","#d97706","AI Agents", s9))

    # LANGGRAPH
    s10 = ""
    s10 += q(41,"What is LangGraph and what problem does it solve over LangChain?",[("bm","Mid-Level"),("bt","LangGraph")],
        P("LangGraph builds AI agents as <strong>stateful graphs</strong>. While LangChain chains are linear (input -> step1 -> step2 -> output), LangGraph supports <strong>cycles, conditional edges, and persistent state</strong> across turns.") +
        PRE('from langgraph.graph import StateGraph, END\nfrom typing import TypedDict\n\n'
            'class AgentState(TypedDict):\n    messages: list; docs: list; answer: str\n\n'
            'def retrieve(state: AgentState) -> AgentState:\n'
            '    docs = retriever.search(state["messages"][-1]["content"])\n'
            '    return {"docs": docs}\n\n'
            'def generate(state: AgentState) -> AgentState:\n'
            '    answer = llm.invoke(state["messages"] + build_context(state["docs"]))\n'
            '    return {"answer": answer, "messages": state["messages"] + [
