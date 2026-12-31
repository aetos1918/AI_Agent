#!/usr/bin/env python3
"""Generate Volume 10: Senior AI Engineering Interview Prep - Ch35 and Ch36."""
import os

os.makedirs(".", exist_ok=True)

STYLE = """<style>
  :root { --p:#6366f1; --pd:#4f46e5; --s:#22d3ee; --ok:#10b981; --warn:#f59e0b; --err:#ef4444;
    --bg:#0f172a; --card:#1e293b; --card2:#263548; --txt:#e2e8f0; --muted:#94a3b8; --border:#334155; --code:#0d1117; }
  *{margin:0;padding:0;box-sizing:border-box;}
  body{background:var(--bg);color:var(--txt);font-family:'Segoe UI',system-ui,sans-serif;line-height:1.7;}
  .hero{background:linear-gradient(135deg,#0f172a,#1e1b4b,#0f172a);border-bottom:1px solid var(--border);padding:3rem 2rem;text-align:center;}
  .vb{display:inline-block;background:linear-gradient(135deg,var(--p),var(--s));color:#fff;padding:.3rem 1rem;border-radius:20px;font-size:.8rem;font-weight:700;text-transform:uppercase;margin-bottom:1rem;}
  h1{font-size:2.2rem;font-weight:800;} h1 span{background:linear-gradient(135deg,var(--s),var(--p));-webkit-background-clip:text;-webkit-text-fill-color:transparent;}
  .sub{color:var(--muted);font-size:1rem;max-width:700px;margin:.8rem auto 0;}
  .meta{display:flex;justify-content:center;gap:2rem;margin-top:1.2rem;flex-wrap:wrap;}
  .meta span{color:var(--muted);font-size:.85rem;}
  .nav{background:var(--card);border-bottom:1px solid var(--border);padding:.6rem 2rem;display:flex;justify-content:space-between;align-items:center;position:sticky;top:0;z-index:100;}
  .nav a{color:var(--muted);text-decoration:none;font-size:.82rem;margin-left:1rem;} .nav a:hover{color:var(--s);}
  .wrap{max-width:1100px;margin:0 auto;padding:2rem;}
  .sec{margin-bottom:3rem;}
  .sh{display:flex;align-items:center;gap:.7rem;margin-bottom:1.2rem;padding-bottom:.6rem;border-bottom:2px solid var(--border);}
  .si{width:38px;height:38px;border-radius:9px;display:flex;align-items:center;justify-content:center;font-size:1.1rem;}
  .sh h2{font-size:1.4rem;font-weight:700;}
  .qc{background:var(--card);border:1px solid var(--border);border-radius:11px;margin-bottom:1.2rem;overflow:hidden;transition:border-color .2s;}
  .qc:hover{border-color:var(--p);}
  .qh{padding:1rem 1.4rem;cursor:pointer;display:flex;justify-content:space-between;align-items:flex-start;gap:.8rem;background:var(--card);}
  .qh:hover{background:var(--card2);}
  .qn{background:linear-gradient(135deg,var(--p),var(--pd));color:#fff;min-width:30px;height:30px;border-radius:7px;display:flex;align-items:center;justify-content:center;font-size:.78rem;font-weight:700;margin-top:2px;}
  .qt{font-size:.95rem;font-weight:600;flex:1;}
  .badges{display:flex;gap:.35rem;flex-wrap:wrap;margin-top:.3rem;}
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
  .at{color:var(--muted);margin-bottom:.8rem;line-height:1.8;} .at strong{color:var(--txt);}
  pre{background:var(--code);border:1px solid var(--border);border-radius:7px;padding:1rem;overflow-x:auto;margin:.8rem 0;font-size:.8rem;line-height:1.55;}
  code{font-family:'Cascadia Code','Fira Code',monospace;}
  .kw{color:#ff7b72;}.fn{color:#d2a8ff;}.st{color:#a5d6ff;}.cm{color:#8b949e;}.num{color:#79c0ff;}.cl{color:#ffa657;}
  .as{background:var(--card2);border-left:3px solid var(--p);border-radius:0 7px 7px 0;padding:.8rem 1rem;margin:.8rem 0;}
  .as h4{color:var(--p);font-size:.82rem;font-weight:700;margin-bottom:.4rem;text-transform:uppercase;}
  .ins{background:linear-gradient(135deg,rgba(99,102,241,.08),rgba(34,211,238,.05));border:1px solid rgba(99,102,241,.3);border-radius:7px;padding:.9rem 1.1rem;margin:.8rem 0;}
  .ins h4{color:var(--s);font-size:.82rem;font-weight:700;margin-bottom:.4rem;}
  .err-box{background:rgba(239,68,68,.08);border:1px solid rgba(239,68,68,.3);border-radius:7px;padding:.9rem 1.1rem;margin:.8rem 0;}
  .err-box h4{color:var(--err);font-size:.82rem;font-weight:700;margin-bottom:.4rem;}
  .fu{background:rgba(245,158,11,.08);border:1px solid rgba(245,158,11,.3);border-radius:7px;padding:.9rem 1.1rem;margin:.8rem 0;}
  .fu h4{color:var(--warn);font-size:.82rem;font-weight:700;margin-bottom:.4rem;}
  .fu ul{list-style:none;padding:0;} .fu li{color:var(--muted);padding:.18rem 0;font-size:.88rem;}
  .fu li::before{content:'-> ';color:var(--warn);}
  table{width:100%;border-collapse:collapse;margin:.8rem 0;font-size:.83rem;}
  th{background:var(--card2);color:var(--s);padding:.5rem .9rem;text-align:left;border:1px solid var(--border);font-size:.77rem;text-transform:uppercase;}
  td{padding:.5rem .9rem;border:1px solid var(--border);color:var(--muted);}
  tr:nth-child(even) td{background:rgba(255,255,255,.02);}
  .cl-list{list-style:none;padding:0;}
  .cl-list li{display:flex;align-items:flex-start;gap:.6rem;padding:.4rem 0;color:var(--muted);border-bottom:1px solid rgba(255,255,255,.04);}
  .cl-list li::before{content:'✓';color:var(--ok);font-weight:700;flex-shrink:0;margin-top:2px;}
  .info{background:rgba(34,211,238,.08);border:1px solid rgba(34,211,238,.3);border-radius:7px;padding:1rem 1.3rem;margin-bottom:1.3rem;}
  .info h3{color:var(--s);margin-bottom:.4rem;} .info p{color:var(--muted);font-size:.93rem;}
  .toc{background:var(--card);border:1px solid var(--border);border-radius:11px;padding:1.3rem;margin-bottom:1.8rem;}
  .toc h3{color:var(--s);margin-bottom:.8rem;font-size:.95rem;text-transform:uppercase;}
  .toc-g{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:.4rem;}
  .ti2{display:flex;align-items:center;gap:.4rem;padding:.35rem .65rem;background:var(--card2);border-radius:5px;font-size:.82rem;color:var(--muted);}
  .ti2 span{color:var(--p);font-weight:700;}
  .mock{background:linear-gradient(135deg,rgba(16,185,129,.08),rgba(34,211,238,.05));border:1px solid rgba(16,185,129,.3);border-radius:11px;padding:1.3rem;margin:1.3rem 0;}
  .mock h3{color:var(--ok);margin-bottom:.8rem;}
  .chnav{display:flex;justify-content:space-between;margin-top:2.5rem;padding-top:1.3rem;border-top:1px solid var(--border);}
  .chnav a{display:flex;align-items:center;gap:.4rem;padding:.65rem 1.3rem;background:var(--card);border:1px solid var(--border);border-radius:7px;color:var(--muted);text-decoration:none;font-size:.88rem;transition:all .2s;}
  .chnav a:hover{border-color:var(--p);color:var(--txt);}
</style>"""

JS = """<script>
function toggleQ(id){
  const c=document.getElementById(id);
  c.classList.toggle('open');
}
function openAll(){document.querySelectorAll('.qc').forEach(c=>c.classList.add('open'));}
function closeAll(){document.querySelectorAll('.qc').forEach(c=>c.classList.remove('open'));}
</script>"""

def q(num, title, badges, body):
    b = "".join(f'<span class="b {bc}">{bt}</span>' for bc,bt in badges)
    return f"""
    <div class="qc" id="q{num}">
      <div class="qh" onclick="toggleQ('q{num}')">
        <div class="qn">{num}</div>
        <div style="flex:1"><div class="qt">{title}</div><div class="badges">{b}</div></div>
        <span class="ti">&#9660;</span>
      </div>
      <div class="qb"><div class="al">Answer</div>{body}</div>
    </div>"""

def sec(id_, icon, color1, color2, title, content):
    return f"""
  <div class="sec" id="{id_}">
    <div class="sh">
      <div class="si" style="background:linear-gradient(135deg,{color1},{color2});">{icon}</div>
      <h2>{title}</h2>
    </div>
    {content}
  </div>"""

def code_block(code):
    return f"<pre><code>{code}</code></pre>"

def ins(title, body): return f'<div class="ins"><h4>{title}</h4>{body}</div>'
def err(title, body): return f'<div class="err-box"><h4>{title}</h4>{body}</div>'
def fu(title, items): return f'<div class="fu"><h4>{title}</h4><ul>{"".join(f"<li>{i}</li>" for i in items)}</ul></div>'
def at(text): return f'<p class="at">{text}</p>'
def tbl(headers, rows):
    h = "".join(f"<th>{h}</th>" for h in headers)
    r = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return f"<table><tr>{h}</tr>{r}</table>"
def as_(title, body): return f'<div class="as"><h4>{title}</h4>{body}</div>'
def cl(*items): return '<ul class="cl-list">' + "".join(f"<li>{i}</li>" for i in items) + "</ul>"

# =============================================================================
# CHAPTER 35 CONTENT
# =============================================================================

def build_ch35():
    sections = []

    # LLM FUNDAMENTALS
    q1 = q(1,"What is an LLM and how does it generate text?",[("bb","Beginner"),("bt","LLM")],
        as_("Beginner",at("An LLM predicts the next token from billions of training documents. Auto-regressive: each new token appended, next predicted, repeat.")) +
        ins("&#128308; Sampling Strategies",cl("<strong>Greedy:</strong> argmax &mdash; deterministic, repetitive","<strong>Temperature:</strong> divide logits by T. T&lt;1=focused, T&gt;1=random","<strong>Top-p (nucleus):</strong> smallest token set with cumulative prob &ge;p","<strong>Top-k:</strong> restrict to k tokens")) +
        code_block('<span class="kw">def</span> <span class="fn">sample_token</span>(logits, temperature=<span class="num">1.0</span>, top_p=<span class="num">0.9</span>):\n    scaled = logits / temperature\n    probs = np.exp(scaled - np.max(scaled)); probs /= probs.sum()\n    idx = np.argsort(probs)[::-<span class="num">1</span>]\n    cut = np.searchsorted(np.cumsum(probs[idx]), top_p)\n    mask = np.zeros_like(probs); mask[idx[:cut+<span class="num">1</span>]] = <span class="num">1</span>\n    filtered = probs * mask; filtered /= filtered.sum()\n    <span class="kw">return</span> np.random.choice(len(probs), p=filtered)') +
        fu("Follow-ups",["Why does temperature=0 not equal greedy?","What is repetition penalty?","How does speculative decoding speed up inference?"]))

    q2 = q(2,"Explain context window, tokens, and practical limits",[("bm","Mid-Level"),("bt","LLM")],
        at("A <strong>token</strong> is ~0.75 words (4 chars). <strong>Context window</strong> = max total tokens (input+output) in one call.") +
        tbl(["Model","Context","Sweet Spot"],[["GPT-4o","128K","~80K"],["Claude 3.5","200K","~100K"],["Gemini 1.5 Pro","1M","~500K"],["Llama 3.1 70B","128K","~32K on-prem"]]) +
        ins("&#128308; Lost in the Middle",at("LLMs perform best on info at <strong>beginning and end</strong> of context. Place key RAG chunks at extremes. This is why reranking matters.")) +
        err("&#10060; Missing token budget",at("OpenAI silently truncates from beginning when context exceeds window &mdash; your system prompt disappears! Always implement token budget management.")))

    q3 = q(3,"What is RLHF and why does it matter for production AI?",[("bs","Senior"),("bt","LLM")],
        at("<strong>RLHF</strong>: (1) SFT on human-written examples, (2) Reward Model from preference rankings, (3) PPO to maximize reward while staying close to SFT policy.") +
        ins("&#128308; Production Implications",cl("Sycophancy bias &mdash; models agree with users. Test disagreement.","Reward hacking: model seems helpful but isn't. Use multi-metric eval.","<strong>DPO</strong> (Direct Preference Optimization) skips reward model &mdash; used in Llama 3, Mistral")) +
        fu("Follow-ups",["What is Constitutional AI (CAI)?","How does DPO differ from RLHF mathematically?","What is alignment tax?"]))

    q4 = q(4,"Fine-tuning vs. RAG vs. prompt engineering &mdash; when to use each?",[("bs","Senior"),("bt","LLM"),("bt","Architecture")],
        tbl(["Approach","When","Cost","Freshness"],[["Prompt Eng.","Style, format, persona","$0","Realtime"],["RAG","Company docs, updatable data","Infra","Realtime"],["Fine-Tuning","Domain style, format consistency","$$$ GPU","Frozen"],["RAG + FT","Domain expertise + current data","$$$+infra","Realtime"]]) +
        ins("&#128308; Decision Framework",at("<strong>Always try prompt engineering first, then RAG, fine-tune only if both fail.</strong> Never fine-tune to inject knowledge &mdash; it becomes stale. RAG for knowledge, fine-tune for behavior.")))

    q5 = q(5,"What is quantization and how does it affect performance vs. memory?",[("bm","Mid-Level"),("bt","LLM"),("bt","Production")],
        tbl(["Format","Bits","Memory (70B)","Quality Loss"],[["FP32","32","~140GB","None"],["BF16","16","~70GB","Negligible"],["INT8 (GPTQ)","8","~35GB","Minimal"],["Q4_K_M","~4.5","~40GB","Small"],["Q2_K","~2.5","~22GB","Noticeable"]]) +
        code_block('<span class="kw">from</span> transformers <span class="kw">import</span> AutoModelForCausalLM, BitsAndBytesConfig\nbnb = BitsAndBytesConfig(load_in_4bit=<span class="kw">True</span>, bnb_4bit_quant_type=<span class="st">"nf4"</span>,\n    bnb_4bit_compute_dtype=torch.bfloat16, bnb_4bit_use_double_quant=<span class="kw">True</span>)\nmodel = AutoModelForCausalLM.from_pretrained(<span class="st">"meta-llama/Llama-3-70b-hf"</span>,\n    quantization_config=bnb, device_map=<span class="st">"auto"</span>)'))

    llm_sec = sec("llm","&#129504;","#6366f1","#4f46e5","LLM Fundamentals", q1+q2+q3+q4+q5)

    # TRANSFORMER ARCHITECTURE
    q6 = q(6,"Explain multi-head attention &mdash; what problem does it solve?",[("bm","Mid-Level"),("bt","Transformer")],
        at("Formula: <code>Attention(Q,K,V)=softmax(QK&#7488;/&radic;d_k)&middot;V</code>") +
        as_("Q/K/V",cl("<strong>Q (Query):</strong> What am I looking for?","<strong>K (Key):</strong> What do I offer?","<strong>V (Value):</strong> What do I contain?","<strong>&radic;d_k:</strong> Prevents large dot products in high dims")) +
        ins("&#128308; Why Multiple Heads?",at("Each head learns <em>different relationship types</em>: syntax, coreference, positions, semantics. Outputs concatenated and projected. GPT-4 has 96 heads per layer.")) +
        fu("Follow-ups",["What is KV cache?","What is Flash Attention?","What is GQA used in Llama 3?"]))

    q7 = q(7,"What is KV cache and why is it critical for LLM serving?",[("bs","Senior"),("bt","Transformer"),("bt","Production")],
        at("Without KV cache: every new token recomputes K&V for ALL previous tokens &mdash; O(n&sup2;). KV cache stores K/V matrices; only new token Q/K/V computed each step.") +
        ins("&#128308; Production Techniques",cl("<strong>PagedAttention (vLLM):</strong> non-contiguous KV pages like virtual memory, 24x higher throughput","<strong>Prefix caching:</strong> cache KV for repeated system prompts","<strong>GQA/MQA:</strong> fewer KV heads = smaller cache (Llama 3)")) +
        code_block('<span class="kw">from</span> vllm <span class="kw">import</span> LLM, SamplingParams\nllm = LLM(model=<span class="st">"meta-llama/Llama-3-70b-Instruct"</span>, tensor_parallel_size=<span class="num">4</span>,\n    gpu_memory_utilization=<span class="num">0.90</span>, enable_prefix_caching=<span class="kw">True</span>)\noutputs = llm.generate(prompts, SamplingParams(temperature=<span class="num">0.7</span>, max_tokens=<span class="num">512</span>))'))

    q8 = q(8,"What is Flash Attention and what engineering problem does it solve?",[("bs","Senior"),("bt","Transformer")],
        at("Standard attention is <strong>memory-bound</strong>: reading/writing N&times;N attention matrix to HBM is the bottleneck. For N=8K, that's 64M floats per head per layer.") +
        ins("&#128308; Flash Attention Innovation (Dao et al., 2022)",cl("<strong>Tiling:</strong> process Q,K,V in SRAM-fitting blocks with online softmax","<strong>Recomputation:</strong> recompute in backward pass instead of storing N&times;N","<strong>Result:</strong> 2-4x faster, O(N) memory vs O(N&sup2;)")))

    q9 = q(9,"What is RoPE and how does it enable long-context extension?",[("bs","Senior"),("bt","Transformer")],
        at("RoPE (Rotary Position Embedding) encodes position by rotating Q/K vectors. The dot product Q&middot;K captures relative position after rotation &mdash; no absolute position addition needed.") +
        tbl(["Method","Used In","Property"],[["Sinusoidal","Original Transformer","Fixed, extrapolates poorly"],["Learned","GPT-2, BERT","Fixed max length"],["ALiBi","MPT, BLOOM","Attention bias, good generalization"],["RoPE","Llama, Mistral","Relative positions, extends well"]]) +
        ins("&#128308; YaRN/LongRoPE",at("Extend context windows by modifying rotation frequencies. Llama 3.1 extended 8K&rarr;128K this way without full retraining.")))

    q10 = q(10,"Encoder-only vs decoder-only vs encoder-decoder transformers",[("bb","Beginner"),("bt","Transformer")],
        tbl(["Architecture","Attention","Models","Best For"],[["Encoder-only","Bidirectional","BERT, E5, BGE","Embeddings, classification"],["Decoder-only","Causal","GPT-4, Llama, Claude","Generation, chat, reasoning"],["Encoder-Decoder","Both+cross-attn","T5, BART, Whisper","Translation, summarization, ASR"]]) +
        ins("&#128308; Why Decoder-Only Won",at("GPT-3 showed large autoregressive models can do everything via text generation. Single objective at massive scale beats specialized architectures. BERT still better for retrieval embeddings.")))

    trans_sec = sec("transformers","&#9889;","#8b5cf6","#6366f1","Transformer Architecture", q6+q7+q8+q9+q10)

    # EMBEDDINGS
    q11 = q(11,"What are embeddings and why does cosine similarity work?",[("bb","Beginner"),("bt","Embeddings")],
        at("Embeddings map text to dense vectors where semantic meaning determines position. 'Cat' and 'kitten' land close; 'cat' and 'automobile' far.") +
        at("<code>cosine_similarity(A,B) = (A&middot;B)/(||A||&middot;||B||)</code> &mdash; measures angle, ignoring magnitude. Magnitude correlates with text length, not meaning.") +
        code_block('<span class="kw">def</span> <span class="fn">cosine_sim</span>(a, b): <span class="kw">return</span> np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b))\n<span class="cm"># king - man + woman ≈ queen (linear structure of embedding space)</span>') +
        fu("Follow-ups",["When to use dot product instead of cosine?","What is the hubness problem in high-dim spaces?","How does Matryoshka Representation Learning (MRL) work?"]))

    q12 = q(12,"Dense vs. sparse embeddings &mdash; when to use BM25?",[("bs","Senior"),("bt","Embeddings")],
        tbl(["Property","Dense (Semantic)","Sparse (BM25)"],[["Captures","Semantic meaning, paraphrases","Exact keywords, rare terms"],["Weakness","Novel terms, IDs, typos","Synonyms, context"],["Speed","ANN index required","Inverted index, fast"]]) +
        ins("&#128308; Hybrid Search with RRF (production best practice)",
            code_block('<span class="kw">def</span> <span class="fn">rrf</span>(rankings, k=<span class="num">60</span>):\n    scores={}\n    <span class="kw">for</span> ranked <span class="kw">in</span> rankings:\n        <span class="kw">for</span> rank, doc_id <span class="kw">in</span> enumerate(ranked):\n            scores[doc_id]=scores.get(doc_id,<span class="num">0</span>)+<span class="num">1.0</span>/(k+rank+<span class="num">1</span>)\n    <span class="kw">return</span> sorted(scores, key=scores.get, reverse=<span class="kw">True</span>)')))

    q13 = q(13,"What chunking strategy for a codebase vs. legal documents?",[("bs","Senior"),("bt","Embeddings"),("bt","RAG")],
        tbl(["Content","Strategy","Size"],[["Codebase","AST-based (function/class)","50-300 lines"],["Legal docs","Section/clause + overlap","512-1024 tokens"],["Academic","Paragraph + section header","256-512 tokens"],["Manuals","Hierarchical parent+child","Mixed"]]) +
        code_block('<span class="kw">import</span> ast\n<span class="kw">class</span> <span class="cl">ASTChunker</span>:\n    <span class="kw">def</span> <span class="fn">chunk</span>(self, src, path):\n        tree=ast.parse(src); lines=src.splitlines(); chunks=[]\n        <span class="kw">for</span> node <span class="kw">in</span> ast.walk(tree):\n            <span class="kw">if</span> isinstance(node,(ast.FunctionDef,ast.ClassDef)):\n                chunks.append({<span class="st">"content"</span>:<span class="st">"\\n"</span>.join(lines[node.lineno-<span class="num">1</span>:node.end_lineno]),\n                               <span class="st">"meta"</span>:{<span class="st">"name"</span>:node.name,<span class="st">"file"</span>:path}})\n        <span class="kw">return</span> chunks'))

    q14 = q(14,"How do you choose the right embedding model for production RAG?",[("bs","Senior"),("bt","Embeddings")],
        tbl(["Model","MTEB","Cost","Best For"],[["text-embedding-3-small","62.3","$0.02/1M","General, low cost"],["text-embedding-3-large","64.6","$0.13/1M","High accuracy"],["voyage-3","67.1","$0.06/1M","Best retrieval"],["nomic-embed-v1.5","62.4","Free","Privacy/on-prem"]]) +
        err("&#10060; Critical Mistake",at("Never mix embedding models at index vs. query time &mdash; results are <strong>meaningless</strong>. Store model name as metadata with your index.")))

    emb_sec = sec("embeddings","&#128208;","#06b6d4","#0891b2","Embeddings", q11+q12+q13+q14)

    # VECTOR DATABASES
    q15 = q(15,"How does HNSW indexing work and what are its trade-offs?",[("bs","Senior"),("bt","Vector DB")],
        at("HNSW builds a layered graph. Bottom layer: all vectors, M nearest neighbors each. Upper layers: sparse long-range connections. Search: enter at top, greedy navigate down. O(log N).") +
        tbl(["Parameter","Default","Trade-off"],[["M (connections)","16","up M = better recall, more memory"],["ef_construction","200","up ef = better quality, slower build"],["ef_search","50","up ef = better recall, slower queries"]]) +
        code_block('<span class="kw">from</span> qdrant_client.models <span class="kw">import</span> VectorParams, Distance, HnswConfigDiff\nclient.create_collection(<span class="st">"docs"</span>, vectors_config=VectorParams(size=<span class="num">1536</span>, distance=Distance.COSINE),\n    hnsw_config=HnswConfigDiff(m=<span class="num">16</span>, ef_construct=<span class="num">200</span>))'))

    q16 = q(16,"Chroma vs. Qdrant vs. Weaviate vs. pgvector &mdash; which for a startup?",[("bs","Senior"),("bt","Vector DB")],
        tbl(["DB","Sweet Spot","Scale","Weakness"],[["Chroma","Dev/prototyping","<1M","No prod HA"],["Qdrant","Production + filtering","100M+","Newer ecosystem"],["Weaviate","Multi-modal + GraphQL","10M+","Complex ops"],["pgvector","Already on Postgres","<5M","Slower than dedicated"],["Pinecone","Fully managed","1B+","Vendor lock-in"]]) +
        ins("&#128308; Recommendation",at("<strong>Start with pgvector</strong> (zero infra). Migrate to <strong>Qdrant</strong> at 10M+ vectors. Avoid Chroma in production (no replication). Avoid Pinecone if cost matters.")))

    q17 = q(17,"How do you implement metadata filtering efficiently?",[("bm","Mid-Level"),("bt","Vector DB")],
        code_block('<span class="kw">from</span> qdrant_client.models <span class="kw">import</span> Filter, FieldCondition, MatchValue, Range\nclient.create_payload_index(<span class="st">"docs"</span>, <span class="st">"category"</span>, <span class="st">"keyword"</span>)\nresults = client.search(<span class="st">"docs"</span>, query_vector=qv,\n    query_filter=Filter(must=[FieldCondition(<span class="st">"category"</span>,match=MatchValue(<span class="st">"finance"</span>)),\n                               FieldCondition(<span class="st">"year"</span>,range=Range(gte=<span class="num">2024</span>))]), limit=<span class="num">10</span>)') +
        at("<strong>Pre-filtering</strong>: filter then ANN search &mdash; exact counts, slower. <strong>Post-filtering</strong>: ANN then filter &mdash; faster, needs k*10 buffer."))

    q18 = q(18,"How would you design a multi-tenant vector database for a SaaS product?",[("bs","Senior"),("bt","Vector DB"),("bt","Architecture")],
        tbl(["Pattern","Isolation","When"],[["Collection-per-tenant","Strong","Enterprise"],["Namespace","Logical","Medium tenants"],["Metadata filter","Soft","Many small tenants"]]) +
        ins("&#128308; Hybrid Routing",code_block('<span class="kw">class</span> <span class="cl">MTVectorStore</span>:\n    <span class="kw">async def</span> <span class="fn">search</span>(self, tenant_id, query, k=<span class="num">10</span>):\n        tenant = <span class="kw">await</span> self.get_tenant(tenant_id)\n        <span class="kw">if</span> tenant.doc_count > <span class="num">100_000</span>:\n            <span class="kw">return await</span> self.qdrant.search(f<span class="st">"t_{tenant_id}"</span>, query, k)\n        <span class="kw">return await</span> self.qdrant.search(<span class="st">"shared"</span>, query, k,\n            filter=FieldCondition(<span class="st">"tenant_id"</span>,match=MatchValue(tenant_id)))')))

    vdb_sec = sec("vectordb","&#128451;","#10b981","#059669","Vector Databases", q15+q16+q17+q18)

    # RAG ARCHITECTURE
    q19 = q(19,"Walk through a production RAG pipeline end-to-end",[("bm","Mid-Level"),("bt","RAG")],
        as_("Offline (Indexing)",at("Load (PDF/Word/HTML) &rarr; Clean (encoding, headers) &rarr; Chunk (256-512 tokens, 10% overlap) &rarr; Metadata (title, date, source) &rarr; Batch embed (100-500) &rarr; Upsert (hash=ID, idempotent)")) +
        as_("Online (Query)",at("Rewrite query (optional) &rarr; Retrieve (k=20) &rarr; Rerank cross-encoder (top-5) &rarr; Assemble context (token budget) &rarr; Generate (LLM+citations) &rarr; Validate (faithfulness)")) +
        code_block('<span class="kw">class</span> <span class="cl">ProductionRAG</span>:\n    <span class="kw">async def</span> <span class="fn">query</span>(self, q):\n        candidates = <span class="kw">await</span> self.retriever.search(q, k=<span class="num">20</span>)\n        scores = self.reranker.predict([(q, c.content) <span class="kw">for</span> c <span class="kw">in</span> candidates])\n        top5 = [d <span class="kw">for</span> d,_ <span class="kw">in</span> sorted(zip(candidates,scores),key=<span class="kw">lambda</span> x:x[<span class="num">1</span>],reverse=<span class="kw">True</span>)[:<span class="num">5</span>]]\n        response = <span class="kw">await</span> self.llm.chat.completions.create(\n            model=<span class="st">"gpt-4o"</span>,\n            messages=[{<span class="st">"role"</span>:<span class="st">"user"</span>,<span class="st">"content"</span>:f<span class="st">"Context:{self._fmt(top5)}\\nQ:{q}"</span>}])\n        <span class="kw">return</span> {<span class="st">"answer"</span>:response.choices[<span class="num">0</span>].message.content,<span class="st">"sources"</span>:top5}'))

    q20 = q(20,"Bi-encoder vs cross-encoder &mdash; when to use each?",[("bs","Senior"),("bt","RAG")],
        tbl(["Property","Bi-Encoder","Cross-Encoder"],[["Speed","Fast (pre-computed embs)","Slow (per query-doc)"],["Accuracy (nDCG@10)","~77-80%","~83-87%"],["Scales to","Millions of docs","~100 candidates max"],["Role","First-stage retrieval (k=20)","Reranking (20->5)"]]) +
        ins("&#128308; Two-Stage: The Production Standard",at("Retrieve-then-rerank outperforms either alone by 15-20%. Top rerankers: <code>cross-encoder/ms-marco-MiniLM-L-6-v2</code> (fast), <code>BAAI/bge-reranker-v2-m3</code> (multilingual), Cohere Rerank API (best managed).")))

    q21 = q(21,"How do you detect and prevent hallucination in RAG?",[("bs","Senior"),("bt","RAG")],
        at("Types: (1) <strong>Intrinsic</strong>: contradicts context, (2) <strong>Extrinsic</strong>: adds facts not in context, (3) <strong>Query-context mismatch</strong>: docs don't contain answer but LLM answers anyway.") +
        code_block('<span class="cm"># RAGAS faithfulness (LLM-as-judge)</span>\n<span class="kw">from</span> ragas.metrics <span class="kw">import</span> faithfulness\nresult = evaluate(dataset, metrics=[faithfulness])  <span class="cm"># 0.0-1.0</span>\n\n<span class="cm"># NLI-based (no LLM API, faster)</span>\nnli = pipeline(<span class="st">"text-classification"</span>, model=<span class="st">"cross-encoder/nli-deberta-v3-small"</span>)\nentailed = nli(f<span class="st">"{context} [SEP] {answer}"</span>)[<span class="num">0</span>][<span class="st">"label"</span>] == <span class="st">"ENTAILMENT"</span>') +
        err("&#10060; Don't Trust 'Answer Only from Context' Prompts",at("LLMs regularly override this. You need <strong>post-generation verification</strong> &mdash; check claims against retrieved docs programmatically.")))

    q22 = q(22,"What is HyDE and when does query expansion help?",[("bs","Senior"),("bt","RAG")],
        at("<strong>HyDE</strong>: generate hypothetical answer &rarr; embed it &rarr; retrieve using that embedding. Works because a fake answer is in the same embedding space as real documents.") +
        code_block('<span class="kw">async def</span> <span class="fn">hyde</span>(q, retriever, llm):\n    hyp = <span class="kw">await</span> llm.chat.completions.create(model=<span class="st">"gpt-4o-mini"</span>,\n        messages=[{<span class="st">"role"</span>:<span class="st">"user"</span>,<span class="st">"content"</span>:f<span class="st">"Write a paragraph answering: {q}"</span>}])\n    <span class="kw">return await</span> retriever.search(hyp.choices[<span class="num">0</span>].message.content, k=<span class="num">10</span>)') +
        ins("&#128308; When HyDE Helps vs. Hurts",at("<strong>Helps:</strong> short/vague queries, terminology mismatch. <strong>Hurts:</strong> very factual queries, negation queries. Always A/B test.")))

    q23 = q(23,"How do you build conversational RAG that handles follow-up questions?",[("bm","Mid-Level"),("bt","RAG")],
        at("Follow-ups like 'What does it say about that?' are ambiguous. Solution: <strong>query contextualization</strong> &mdash; rewrite to standalone question before retrieval.") +
        code_block('<span class="kw">async def</span> <span class="fn">contextualize</span>(q, history, llm):\n    <span class="kw">if not</span> history: <span class="kw">return</span> q\n    hist = <span class="st">"\\n"</span>.join([f<span class="st">"{m[\'role\']}: {m[\'content\']}"</span> <span class="kw">for</span> m <span class="kw">in</span> history[-<span class="num">6</span>:]])\n    r = <span class="kw">await</span> llm.chat.completions.create(messages=[\n        {<span class="st">"role"</span>:<span class="st">"system"</span>,<span class="st">"content"</span>:<span class="st">"Rewrite as standalone question using history."</span>},\n        {<span class="st">"role"</span>:<span class="st">"user"</span>,<span class="st">"content"</span>:f<span class="st">"History:\\n{hist}\\nQuestion: {q}"</span>}])\n    <span class="kw">return</span> r.choices[<span class="num">0</span>].message.content'))

    q24 = q(24,"Your RAG retrieves irrelevant docs 30% of the time. How do you debug this?",[("bs","Senior"),("bt","RAG"),("bt","Debugging")],
        cl("Sample 50 failure cases &mdash; categorize: wrong topic, wrong detail, wrong time?","Log what was actually retrieved for each failed query","Embedding mismatch: 'headphones' vs 'earbuds' &rarr; add synonyms or fine-tune","Chunk size too large &rarr; reduce chunk size","Missing metadata filters &rarr; add date/version filters","No reranker &rarr; add cross-encoder reranking","Measure: build (question, expected_doc_ids) eval set, track Recall@5 and Precision@5"))

    rag_sec = sec("rag","&#128269;","#f59e0b","#d97706","RAG Architecture", q19+q20+q21+q22+q23+q24)

    # ADVANCED RAG
    q25 = q(25,"What is FLARE/Self-RAG and when does iterative retrieval help?",[("bs","Senior"),("bt","Advanced RAG")],
        tbl(["Pattern","Mechanism","Best For"],[["FLARE","Detect low-confidence tokens, re-retrieve mid-generation","Long-form generation"],["Self-RAG","Fine-tuned model decides when to retrieve & critiques output","End-to-end quality"],["Corrective RAG","Evaluate retrieval quality, web search fallback","Broad domain queries"],["Agentic RAG","LLM as planner, decides retrieval strategy","Multi-step questions"]]) +
        ins("&#128308; Cost Warning",at("Iterative patterns add 2-5x more LLM calls per query. Only use when: multi-step reasoning, verification needing cross-referencing. Single-shot RAG covers 80% of cases.")))

    q26 = q(26,"How do you handle tables, charts, and mixed-modality PDFs in RAG?",[("bs","Senior"),("bt","Advanced RAG")],
        cl("Tables: use pdfplumber/Camelot &rarr; serialize as Markdown. Store NL summary as parallel chunk.","Charts: use GPT-4V/Claude 3 to generate text descriptions &rarr; store as text chunks","Scanned PDFs: OCR with unstructured 'hi_res' strategy","Table-to-SQL: convert headers to schema &rarr; agent runs SQL for precise lookups") +
        code_block('<span class="kw">from</span> unstructured.partition.pdf <span class="kw">import</span> partition_pdf\nelements = partition_pdf(filename=<span class="st">"report.pdf"</span>, strategy=<span class="st">"hi_res"</span>,\n    extract_images_in_pdf=<span class="kw">True</span>, extract_image_block_types=[<span class="st">"Image"</span>,<span class="st">"Table"</span>])'))

    q27 = q(27,"What is GraphRAG and when does it outperform vector RAG?",[("bs","Senior"),("bt","Advanced RAG")],
        at("GraphRAG builds a knowledge graph (entities, relationships, communities) and uses graph traversal. Standard RAG retrieves isolated chunks; GraphRAG traverses relationships.") +
        ins("&#128308; GraphRAG: When Worth It",cl("Multi-hop: 'Who are colleagues of the CEO's mentor?' &mdash; entity relationship following","Global summarization: 'What are the main themes?' &mdash; community detection","<strong>Not worth it:</strong> simple Q&A, standard RAG+reranking covers 80% of cases. Graph build costs $10-100/1M tokens.")))

    q28 = q(28,"How do you implement citations and grounding verification in RAG?",[("bs","Senior"),("bt","Advanced RAG")],
        code_block('<span class="kw">def</span> <span class="fn">format_ctx</span>(docs):\n    <span class="kw">return</span> <span class="st">"\\n\\n"</span>.join([f<span class="st">"[{i+1}] {d[\'meta\'][\'source\']}:\\n{d[\'content\']}"</span>\n                       <span class="kw">for</span> i,d <span class="kw">in</span> enumerate(docs)])\n\n<span class="cm"># Verify citation numbers in answer match retrieved docs</span>\n<span class="kw">import</span> re\ncitations = [int(n) <span class="kw">for</span> n <span class="kw">in</span> re.findall(<span class="st">r\'\\[(\\d+)\\]\'</span>, answer)]\nvalid = all(<span class="num">1</span> <= c <= len(docs) <span class="kw">for</span> c <span class="kw">in</span> citations)'))

    adv_sec = sec("advanced-rag","&#128640;","#ec4899","#db2777","Advanced RAG", q25+q26+q27+q28)

    # FASTAPI
    q29 = q(29,"How do you structure a production FastAPI AI service with dependency injection?",[("bs","Senior"),("bt","FastAPI")],
        code_block('<span class="kw">from</span> fastapi <span class="kw">import</span> FastAPI, Depends\n<span class="kw">from</span> contextlib <span class="kw">import</span> asynccontextmanager\n<span class="kw">from</span> functools <span class="kw">import</span> lru_cache\n\n<span class="dec">@lru_cache</span>\n<span class="kw">def</span> <span class="fn">get_settings</span>(): <span class="kw">return</span> Settings()\n\n<span class="kw">async def</span> <span class="fn">get_rag</span>(s=Depends(get_settings)): <span class="kw">return</span> RAGService(s)\n\n<span class="dec">@asynccontextmanager</span>\n<span class="kw">async def</span> <span class="fn">lifespan</span>(app):\n    app.state.rag = RAGService(get_settings())\n    <span class="kw">yield</span>\n    <span class="kw">await</span> app.state.rag.close()\n\napp = FastAPI(lifespan=lifespan)\n\n<span class="dec">@app</span>.post(<span class="st">"/query"</span>)\n<span class="kw">async def</span> <span class="fn">query</span>(req: QueryRequest, rag=Depends(get_rag)):\n    <span class="kw">return</span> {<span class="st">"answer"</span>: <span class="kw">await</span> rag.query(req.question)}') +
        ins("&#128308; Production Patterns",cl("Use <code>lifespan</code> (not deprecated startup/shutdown)","<code>lru_cache</code> on settings &mdash; avoids re-reading .env per request","Inject via Depends &mdash; makes testing easy with mocks","Add middleware for: request ID, timing, rate limiting, errors")))

    q30 = q(30,"How do you implement SSE streaming for LLM responses in FastAPI?",[("bm","Mid-Level"),("bt","FastAPI")],
        code_block('<span class="kw">from</span> fastapi.responses <span class="kw">import</span> StreamingResponse\n\n<span class="kw">async def</span> <span class="fn">stream_llm</span>(q, llm):\n    stream = <span class="kw">await</span> llm.chat.completions.create(\n        model=<span class="st">"gpt-4o"</span>, messages=[{<span class="st">"role"</span>:<span class="st">"user"</span>,<span class="st">"content"</span>:q}], stream=<span class="kw">True</span>)\n    <span class="kw">async for</span> chunk <span class="kw">in</span> stream:\n        delta = chunk.choices[<span class="num">0</span>].delta.content <span class="kw">or</span> <span class="st">""</span>\n        <span class="kw">if</span> delta: <span class="kw">yield</span> f<span class="st">\'data: {{"token":"{delta}"}}\\n\\n\'</span>\n    <span class="kw">yield</span> <span class="st">"data: [DONE]\\n\\n"</span>\n\n<span class="dec">@app</span>.post(<span class="st">"/stream"</span>)\n<span class="kw">async def</span> <span class="fn">stream_ep</span>(req: QueryRequest):\n    <span class="kw">return</span> StreamingResponse(stream_llm(req.question, app.state.llm),\n        media_type=<span class="st">"text/event-stream"</span>,\n        headers={<span class="st">"X-Accel-Buffering"</span>:<span class="st">"no"</span>})  <span class="cm"># Disable nginx buffering</span>'))

    q31 = q(31,"How do you implement rate limiting and authentication in a FastAPI AI API?",[("bs","Senior"),("bt","FastAPI")],
        code_block('<span class="kw">import</span> hashlib, time\n<span class="kw">from</span> fastapi.security <span class="kw">import</span> HTTPBearer\n\n<span class="kw">async def</span> <span class="fn">verify_key</span>(creds=Security(HTTPBearer())):\n    h = hashlib.sha256(creds.credentials.encode()).hexdigest()\n    <span class="kw">if</span> h <span class="kw">not in</span> VALID_KEY_HASHES: <span class="kw">raise</span> HTTPException(<span class="num">401</span>)\n    <span class="kw">return</span> creds.credentials\n\n<span class="kw">async def</span> <span class="fn">rate_limit</span>(key, limit=<span class="num">60</span>, window=<span class="num">60</span>):\n    now = time.time()\n    pipe = redis.pipeline()\n    pipe.zremrangebyscore(key,<span class="num">0</span>,now-window)\n    pipe.zadd(key,{str(now):now})\n    pipe.zcard(key); pipe.expire(key,window)\n    count = (<span class="kw">await</span> pipe.execute())[<span class="num">2</span>]\n    <span class="kw">if</span> count > limit: <span class="kw">raise</span> HTTPException(<span class="num">429</span>,headers={<span class="st">"Retry-After"</span>:str(window)})'))

    q32 = q(32,"How do you handle LLM API failures with retries and circuit breakers?",[("bs","Senior"),("bt","FastAPI"),("bt","Production")],
        code_block('<span class="kw">import</span> asyncio\n\n<span class="kw">class</span> <span class="cl">CircuitBreaker</span>:\n    <span class="kw">def</span> <span class="fn">__init__</span>(self, threshold=<span class="num">3</span>, timeout=<span class="num">60</span>):\n        self.state=<span class="st">"closed"</span>; self.failures=<span class="num">0</span>; self.threshold=threshold\n        self.timeout=timeout; self.last_fail=<span class="num">0</span>\n    <span class="kw">async def</span> <span class="fn">call</span>(self, fn, *args):\n        <span class="kw">if</span> self.state==<span class="st">"open"</span>:\n            <span class="kw">if</span> time.time()-self.last_fail > self.timeout: self.state=<span class="st">"half_open"</span>\n            <span class="kw">else</span>: <span class="kw">raise</span> Exception(<span class="st">"Circuit open"</span>)\n        <span class="kw">try</span>:\n            r=<span class="kw">await</span> fn(*args); self.failures=<span class="num">0</span>; self.state=<span class="st">"closed"</span>; <span class="kw">return</span> r\n        <span class="kw">except</span>:\n            self.failures+=<span class="num">1</span>; self.last_fail=time.time()\n            <span class="kw">if</span> self.failures>=self.threshold: self.state=<span class="st">"open"</span>\n            <span class="kw">raise</span>'))

    fa_sec = sec("fastapi","&#9889;","#06b6d4","#0891b2","FastAPI", q29+q30+q31+q32)

    # ASYNC PYTHON
    q33 = q(33,"What is the difference between gather, asyncio.wait, and TaskGroup?",[("bs","Senior"),("bt","Async")],
        code_block('<span class="cm"># gather: run all concurrently, return_exceptions avoids short-circuit</span>\nresults = <span class="kw">await</span> asyncio.gather(embed(q1),embed(q2),embed(q3), return_exceptions=<span class="kw">True</span>)\n\n<span class="cm"># TaskGroup (Python 3.11+): structured concurrency, better error handling</span>\n<span class="kw">async with</span> asyncio.TaskGroup() <span class="kw">as</span> tg:\n    t1=tg.create_task(fetch_docs(q))\n    t2=tg.create_task(get_user_ctx(uid))\n<span class="cm"># Both complete or both cancel if either fails</span>\n\n<span class="cm"># Semaphore: limit concurrent LLM calls vs rate limits</span>\nsem = asyncio.Semaphore(<span class="num">10</span>)\n<span class="kw">async def</span> <span class="fn">bounded</span>(p):\n    <span class="kw">async with</span> sem: <span class="kw">return await</span> llm.complete(p)\nresults = <span class="kw">await</span> asyncio.gather(*[bounded(p) <span class="kw">for</span> p <span class="kw">in</span> prompts])') +
        ins("&#128308; AI Engineering Async Patterns",cl("Use Semaphore(10-50) when calling LLM APIs concurrently","Use TaskGroup for structured concurrency (Python 3.11+)","Use gather(return_exceptions=True) when partial failures are acceptable","Batch embeddings: 100-500 texts per API call, parallelize batches")))

    q34 = q(34,"What are common async pitfalls in AI applications?",[("bs","Senior"),("bt","Async")],
        cl("Blocking event loop: <code>time.sleep()</code>, CPU-heavy code inside async. Use <code>asyncio.sleep()</code> or <code>run_in_executor()</code>","Forgetting await: coroutines return objects, not values","Not closing async clients: httpx.AsyncClient, AsyncOpenAI must be closed","Race conditions in shared state: use asyncio.Lock()") +
        code_block('<span class="cm"># WRONG: blocks event loop</span>\n<span class="kw">async def</span> <span class="fn">bad</span>(): time.sleep(<span class="num">5</span>)\n<span class="cm"># RIGHT</span>\n<span class="kw">async def</span> <span class="fn">good</span>(): <span class="kw">await</span> asyncio.sleep(<span class="num">5</span>)\n<span class="cm"># CPU work in thread pool</span>\n<span class="kw">async def</span> <span class="fn">cpu</span>(data):\n    loop=asyncio.get_event_loop()\n    <span class="kw">return await</span> loop.run_in_executor(<span class="kw">None</span>, heavy_fn, data)'))

    q35 = q(35,"How do you async batch-embed large document collections efficiently?",[("bm","Mid-Level"),("bt","Async")],
        code_
