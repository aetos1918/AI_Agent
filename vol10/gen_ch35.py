#!/usr/bin/env python3
"""Generate Chapter 35: Senior AI Engineering Interview Prep."""

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Ch 35: AI Engineering Interview Prep | AI Engineering Masterclass</title>
<style>
:root{--p:#6366f1;--pd:#4f46e5;--s:#22d3ee;--ok:#10b981;--warn:#f59e0b;--err:#ef4444;--bg:#0f172a;--card:#1e293b;--card2:#263548;--txt:#e2e8f0;--muted:#94a3b8;--border:#334155;--code:#0d1117;}
*{margin:0;padding:0;box-sizing:border-box;}
body{background:var(--bg);color:var(--txt);font-family:'Segoe UI',system-ui,sans-serif;line-height:1.7;}
.nav{background:var(--card);border-bottom:1px solid var(--border);padding:.6rem 2rem;display:flex;justify-content:space-between;align-items:center;position:sticky;top:0;z-index:100;}
.nav a{color:var(--muted);text-decoration:none;font-size:.82rem;margin-left:1rem;transition:color .2s;} .nav a:hover{color:var(--s);}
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
</style>
</head>
<body>
<nav class="nav">
  <a href="../index.html" style="color:var(--s);font-weight:700;">&#8592; Masterclass</a>
  <div>
    <a href="#llm">LLM</a><a href="#transformers">Transformers</a><a href="#embeddings">Embeddings</a>
    <a href="#rag">RAG</a><a href="#agents">Agents</a><a href="#fastapi">FastAPI</a>
    <a href="#async">Async</a><a href="#security">Security</a><a href="#eval">Eval</a><a href="#coding">Coding</a>
    <a href="#" onclick="openAll();return false;" style="color:var(--ok);">Expand All</a>
  </div>
</nav>
<div class="hero">
  <div class="vb">Volume 10 &middot; Chapter 35</div>
  <h1>Senior AI Engineering<br><span>Interview Preparation</span></h1>
  <p class="sub">62 substantial Q&amp;As &mdash; beginner explanations, senior-level depth, code examples, trade-offs, follow-ups, real-world scenarios. For Python Engineers transitioning to Senior AI Engineering roles.</p>
</div>
<div class="wrap">

<div class="info">
  <h3>&#127942; How to Use This Chapter</h3>
  <p>Click any question to expand. <strong>Green = Beginner</strong>, <strong>Orange = Mid-Level</strong>, <strong>Red = Senior</strong>. Study follow-up questions &mdash; they reveal what FAANG/startup interviewers truly care about.</p>
</div>

<!-- ============================================================ -->
<!-- LLM FUNDAMENTALS -->
<!-- ============================================================ -->
<div class="sec" id="llm">
<div class="sh"><div class="si" style="background:linear-gradient(135deg,#6366f1,#4f46e5);">&#129504;</div><h2>LLM Fundamentals</h2></div>

<div class="qc" id="q1"><div class="qh" onclick="toggleQ('q1')"><div class="qn">1</div><div style="flex:1"><div class="qt">What is an LLM and how does it generate text?</div><div class="bdg"><span class="b bb">Beginner</span><span class="b bt">LLM</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<div class="as"><h4>Beginner</h4><p class="at">An LLM predicts the next token from billions of training docs. Auto-regressive: append each new token, predict the next, repeat until stop token.</p></div>
<div class="ins"><h4>&#128308; Sampling Strategies</h4><ul class="cl"><li><strong>Greedy:</strong> argmax &mdash; deterministic, repetitive</li><li><strong>Temperature T:</strong> divide logits by T before softmax. T&lt;1=focused, T&gt;1=random</li><li><strong>Top-p (nucleus):</strong> smallest token set with cumulative prob &ge; p</li><li><strong>Top-k:</strong> restrict to k highest-prob tokens</li></ul></div>
<pre><code><span class="kw">def</span> <span class="fn">sample_token</span>(logits, temperature=<span class="num">1.0</span>, top_p=<span class="num">0.9</span>):
    scaled = logits / temperature
    probs = np.exp(scaled - np.max(scaled)); probs /= probs.sum()
    idx = np.argsort(probs)[::-<span class="num">1</span>]
    cut = np.searchsorted(np.cumsum(probs[idx]), top_p)
    mask = np.zeros_like(probs); mask[idx[:cut+<span class="num">1</span>]] = <span class="num">1</span>
    filtered = probs * mask; filtered /= filtered.sum()
    <span class="kw">return</span> np.random.choice(len(probs), p=filtered)</code></pre>
<div class="fu"><h4>Follow-up Questions</h4><ul><li>Why does temperature=0 not exactly equal greedy?</li><li>What is repetition penalty and when to use it?</li><li>How does speculative decoding speed up inference?</li></ul></div>
</div></div>

<div class="qc" id="q2"><div class="qh" onclick="toggleQ('q2')"><div class="qn">2</div><div style="flex:1"><div class="qt">Explain context window, tokens, and practical limits</div><div class="bdg"><span class="b bm">Mid-Level</span><span class="b bt">LLM</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at">A <strong>token</strong> is ~0.75 words (4 chars). The <strong>context window</strong> = max total tokens (input + output) in one API call.</p>
<table><tr><th>Model</th><th>Context</th><th>Sweet Spot</th></tr><tr><td>GPT-4o</td><td>128K</td><td>~80K</td></tr><tr><td>Claude 3.5 Sonnet</td><td>200K</td><td>~100K</td></tr><tr><td>Gemini 1.5 Pro</td><td>1M</td><td>~500K</td></tr><tr><td>Llama 3.1 70B</td><td>128K</td><td>~32K on-prem</td></tr></table>
<div class="ins"><h4>&#128308; Lost in the Middle Problem</h4><p class="at">LLMs perform best on info at <strong>beginning and end</strong> of context (Liu et al., 2023). Place most important RAG chunks at extremes. This is why reranking matters.</p></div>
<pre><code><span class="kw">import</span> tiktoken
<span class="kw">def</span> <span class="fn">count_tokens</span>(text, model=<span class="st">"gpt-4o"</span>):
    enc = tiktoken.encoding_for_model(model)
    <span class="kw">return</span> len(enc.encode(text))
<span class="cm"># Context budgets</span>
SYSTEM=<span class="num">2000</span>; HISTORY=<span class="num">10000</span>; RAG=<span class="num">8000</span>; OUTPUT=<span class="num">4000</span></code></pre>
<div class="eb"><h4>&#10060; Common Mistake</h4><p class="at">Not tracking token budgets. OpenAI silently truncates from beginning when context exceeds window &mdash; your system prompt disappears!</p></div>
</div></div>

<div class="qc" id="q3"><div class="qh" onclick="toggleQ('q3')"><div class="qn">3</div><div style="flex:1"><div class="qt">What is RLHF and why does it matter for production AI?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">LLM</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at"><strong>RLHF</strong>: (1) SFT on human-written examples, (2) Reward Model trained on preference rankings, (3) PPO to maximize reward while staying close to SFT policy (KL divergence penalty).</p>
<div class="ins"><h4>&#128308; Production Implications</h4><ul class="cl"><li>Sycophancy bias: models agree with users. Test disagreement scenarios.</li><li>Reward hacking: model seems helpful but isn't. Use multi-metric eval.</li><li><strong>DPO</strong> skips reward model, trains directly on preferences &mdash; used in Llama 3, Mistral, Gemma.</li></ul></div>
<div class="fu"><h4>Follow-ups</h4><ul><li>What is Constitutional AI (CAI)?</li><li>How does DPO differ mathematically from RLHF?</li><li>What is alignment tax?</li></ul></div>
</div></div>

<div class="qc" id="q4"><div class="qh" onclick="toggleQ('q4')"><div class="qn">4</div><div style="flex:1"><div class="qt">Fine-tuning vs. RAG vs. prompt engineering &mdash; when to use each?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">LLM</span><span class="b bt">Architecture</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<table><tr><th>Approach</th><th>When</th><th>Cost</th><th>Data Freshness</th></tr><tr><td>Prompt Engineering</td><td>Style, format, persona</td><td>$0</td><td>Realtime</td></tr><tr><td>RAG</td><td>Company docs, updatable data</td><td>Infra</td><td>Realtime</td></tr><tr><td>Fine-Tuning</td><td>Domain style/format consistency</td><td>$$$ GPU</td><td>Frozen</td></tr><tr><td>RAG + Fine-Tune</td><td>Domain expertise + current data</td><td>$$$+infra</td><td>Realtime</td></tr></table>
<div class="ins"><h4>&#128308; Decision Rule</h4><p class="at"><strong>Try prompt engineering first, then RAG, fine-tune only if both fail.</strong> Never fine-tune to inject knowledge &mdash; it becomes stale. RAG for knowledge, fine-tune for behavior/style.</p></div>
</div></div>

<div class="qc" id="q5"><div class="qh" onclick="toggleQ('q5')"><div class="qn">5</div><div style="flex:1"><div class="qt">What is quantization and how does it affect performance vs. memory?</div><div class="bdg"><span class="b bm">Mid-Level</span><span class="b bt">LLM</span><span class="b bt">Production</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<table><tr><th>Format</th><th>Bits</th><th>Memory (70B)</th><th>Quality Loss</th></tr><tr><td>FP32</td><td>32</td><td>~140GB</td><td>None</td></tr><tr><td>BF16</td><td>16</td><td>~70GB</td><td>Negligible</td></tr><tr><td>INT8 (GPTQ)</td><td>8</td><td>~35GB</td><td>Minimal</td></tr><tr><td>Q4_K_M (GGUF)</td><td>~4.5</td><td>~40GB</td><td>Small</td></tr><tr><td>Q2_K</td><td>~2.5</td><td>~22GB</td><td>Noticeable</td></tr></table>
<pre><code><span class="kw">from</span> transformers <span class="kw">import</span> AutoModelForCausalLM, BitsAndBytesConfig
<span class="kw">import</span> torch
bnb = BitsAndBytesConfig(load_in_4bit=<span class="kw">True</span>, bnb_4bit_quant_type=<span class="st">"nf4"</span>,
    bnb_4bit_compute_dtype=torch.bfloat16, bnb_4bit_use_double_quant=<span class="kw">True</span>)
model = AutoModelForCausalLM.from_pretrained(<span class="st">"meta-llama/Llama-3-70b-hf"</span>,
    quantization_config=bnb, device_map=<span class="st">"auto"</span>)</code></pre>
</div></div>
</div>

<!-- ============================================================ -->
<!-- TRANSFORMER ARCHITECTURE -->
<!-- ============================================================ -->
<div class="sec" id="transformers">
<div class="sh"><div class="si" style="background:linear-gradient(135deg,#8b5cf6,#6366f1);">&#9889;</div><h2>Transformer Architecture</h2></div>

<div class="qc" id="q6"><div class="qh" onclick="toggleQ('q6')"><div class="qn">6</div><div style="flex:1"><div class="qt">Explain multi-head attention &mdash; what problem does it solve?</div><div class="bdg"><span class="b bm">Mid-Level</span><span class="b bt">Transformer</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at">Formula: <code>Attention(Q,K,V) = softmax(QK&#7488;/&radic;d_k) &middot; V</code></p>
<div class="as"><h4>Q/K/V Intuition</h4><ul class="cl"><li><strong>Q (Query):</strong> What am I looking for?</li><li><strong>K (Key):</strong> What do I offer?</li><li><strong>V (Value):</strong> What do I contain?</li><li><strong>&radic;d_k scaling:</strong> Prevents large dot products in high dims, stabilizes gradients</li></ul></div>
<div class="ins"><h4>&#128308; Why Multiple Heads?</h4><p class="at">Each head learns <em>different relationship types</em>: syntax, coreference, positions, semantics. Outputs concatenated and projected. GPT-4 reportedly has 96 heads per layer.</p></div>
<div class="fu"><h4>Follow-ups</h4><ul><li>What is KV cache and how does it reduce inference cost?</li><li>What is Flash Attention?</li><li>What is GQA (Grouped Query Attention) used in Llama 3?</li></ul></div>
</div></div>

<div class="qc" id="q7"><div class="qh" onclick="toggleQ('q7')"><div class="qn">7</div><div style="flex:1"><div class="qt">What is KV cache and why is it critical for production LLM serving?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">Transformer</span><span class="b bt">Production</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at">Without KV cache: every new token recomputes K&amp;V for ALL previous tokens &mdash; O(n&sup2;) work. KV cache stores K/V matrices; only the new token's Q/K/V is computed each step.</p>
<div class="ins"><h4>&#128308; Production Techniques</h4><ul class="cl"><li><strong>PagedAttention (vLLM):</strong> non-contiguous KV pages like virtual memory, 24x higher throughput</li><li><strong>Prefix caching:</strong> cache KV for repeated system prompts across requests</li><li><strong>GQA/MQA:</strong> fewer KV heads = smaller cache (Llama 3 uses GQA)</li></ul></div>
<pre><code><span class="kw">from</span> vllm <span class="kw">import</span> LLM, SamplingParams
llm = LLM(model=<span class="st">"meta-llama/Llama-3-70b-Instruct"</span>, tensor_parallel_size=<span class="num">4</span>,
    gpu_memory_utilization=<span class="num">0.90</span>, enable_prefix_caching=<span class="kw">True</span>)
outputs = llm.generate(prompts, SamplingParams(temperature=<span class="num">0.7</span>, max_tokens=<span class="num">512</span>))</code></pre>
</div></div>

<div class="qc" id="q8"><div class="qh" onclick="toggleQ('q8')"><div class="qn">8</div><div style="flex:1"><div class="qt">What is Flash Attention and what engineering problem does it solve?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">Transformer</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at">Standard attention is <strong>memory-bound</strong>: reading/writing the N&times;N attention matrix to HBM (GPU high-bandwidth memory) is the bottleneck. For N=8K context = 64M floats per head per layer.</p>
<div class="ins"><h4>&#128308; Flash Attention Innovation (Dao et al., 2022)</h4><ul class="cl"><li><strong>Tiling:</strong> process Q,K,V in SRAM-fitting blocks with online softmax</li><li><strong>Recomputation:</strong> recompute attention in backward pass instead of storing N&times;N</li><li><strong>Result:</strong> 2&ndash;4x faster, O(N) memory vs O(N&sup2;). FA2 and FA3 now standard in production.</li></ul></div>
</div></div>

<div class="qc" id="q9"><div class="qh" onclick="toggleQ('q9')"><div class="qn">9</div><div style="flex:1"><div class="qt">What is RoPE and how does it enable long-context extension?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">Transformer</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at">RoPE encodes position by rotating Q/K vectors in the complex plane. The dot product Q&middot;K captures relative position after rotation &mdash; no need to add absolute position to embeddings.</p>
<table><tr><th>Method</th><th>Used In</th><th>Property</th></tr><tr><td>Sinusoidal</td><td>Original Transformer</td><td>Fixed, extrapolates poorly</td></tr><tr><td>Learned</td><td>GPT-2, BERT</td><td>Fixed max length</td></tr><tr><td>ALiBi</td><td>MPT, BLOOM</td><td>Attention bias, good length generalization</td></tr><tr><td>RoPE</td><td>Llama, Mistral</td><td>Relative positions, extends well</td></tr></table>
<div class="ins"><h4>&#128308; YaRN / LongRoPE</h4><p class="at">Extend context by modifying rotation frequencies. Llama 3.1 extended 8K &rarr; 128K this way without full retraining.</p></div>
</div></div>

<div class="qc" id="q10"><div class="qh" onclick="toggleQ('q10')"><div class="qn">10</div><div style="flex:1"><div class="qt">Encoder-only vs decoder-only vs encoder-decoder transformers</div><div class="bdg"><span class="b bb">Beginner</span><span class="b bt">Transformer</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<table><tr><th>Architecture</th><th>Attention</th><th>Models</th><th>Best For</th></tr><tr><td>Encoder-only</td><td>Bidirectional</td><td>BERT, E5, BGE</td><td>Embeddings, classification</td></tr><tr><td>Decoder-only</td><td>Causal</td><td>GPT-4, Llama, Claude</td><td>Generation, chat, reasoning</td></tr><tr><td>Encoder-Decoder</td><td>Both + cross-attn</td><td>T5, BART, Whisper</td><td>Translation, summarization, ASR</td></tr></table>
<div class="ins"><h4>&#128308; Why Decoder-Only Won for LLMs</h4><p class="at">GPT-3 showed that large autoregressive models can do everything via text generation. Single objective at massive scale beats specialized architectures. BERT still better for retrieval embeddings.</p></div>
</div></div>
</div>

<!-- ============================================================ -->
<!-- EMBEDDINGS -->
<!-- ============================================================ -->
<div class="sec" id="embeddings">
<div class="sh"><div class="si" style="background:linear-gradient(135deg,#06b6d4,#0891b2);">&#128208;</div><h2>Embeddings</h2></div>

<div class="qc" id="q11"><div class="qh" onclick="toggleQ('q11')"><div class="qn">11</div><div style="flex:1"><div class="qt">What are embeddings and why does cosine similarity work for semantic search?</div><div class="bdg"><span class="b bb">Beginner</span><span class="b bt">Embeddings</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at">Embeddings map text to dense vectors where semantic meaning determines position. "Cat" and "kitten" land close; "cat" and "automobile" far apart.</p>
<p class="at"><code>cosine_similarity(A,B) = (A&middot;B)/(||A||&middot;||B||)</code> &mdash; measures angle, ignoring magnitude. Magnitude correlates with text length, not meaning.</p>
<pre><code><span class="kw">def</span> <span class="fn">cosine_sim</span>(a, b):
    <span class="kw">return</span> np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b))
<span class="cm"># king - man + woman ≈ queen (linear structure of embedding space)</span></code></pre>
<div class="fu"><h4>Follow-ups</h4><ul><li>When use dot product instead of cosine?</li><li>What is the hubness problem in high-dim spaces?</li><li>How does Matryoshka Representation Learning work?</li></ul></div>
</div></div>

<div class="qc" id="q12"><div class="qh" onclick="toggleQ('q12')"><div class="qn">12</div><div style="flex:1"><div class="qt">Dense vs. sparse embeddings &mdash; when to use BM25?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">Embeddings</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<table><tr><th>Property</th><th>Dense (Semantic)</th><th>Sparse (BM25)</th></tr><tr><td>Captures</td><td>Semantic meaning, paraphrases</td><td>Exact keywords, rare terms, IDs</td></tr><tr><td>Weakness</td><td>Novel terms, typos, IDs</td><td>Synonyms, context</td></tr><tr><td>Speed</td><td>ANN index required</td><td>Inverted index, very fast</td></tr></table>
<div class="ins"><h4>&#128308; Hybrid Search with RRF (production best practice)</h4>
<pre><code><span class="kw">def</span> <span class="fn">rrf</span>(rankings, k=<span class="num">60</span>):
    scores={}
    <span class="kw">for</span> ranked <span class="kw">in</span> rankings:
        <span class="kw">for</span> rank, doc_id <span class="kw">in</span> enumerate(ranked):
            scores[doc_id]=scores.get(doc_id,<span class="num">0</span>)+<span class="num">1.0</span>/(k+rank+<span class="num">1</span>)
    <span class="kw">return</span> sorted(scores, key=scores.get, reverse=<span class="kw">True</span>)
<span class="cm"># Combine dense + sparse results for best of both worlds</span></code></pre>
</div>
</div></div>

<div class="qc" id="q13"><div class="qh" onclick="toggleQ('q13')"><div class="qn">13</div><div style="flex:1"><div class="qt">What chunking strategy for a codebase vs. legal documents?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">Embeddings</span><span class="b bt">RAG</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<table><tr><th>Content</th><th>Strategy</th><th>Chunk Size</th></tr><tr><td>Codebase</td><td>AST-based (function/class boundaries)</td><td>50&ndash;300 lines</td></tr><tr><td>Legal docs</td><td>Section/clause boundaries + overlap</td><td>512&ndash;1024 tokens</td></tr><tr><td>Academic papers</td><td>Paragraph + section header prefix</td><td>256&ndash;512 tokens</td></tr><tr><td>Technical manuals</td><td>Hierarchical (parent + child chunks)</td><td>Mixed</td></tr></table>
<pre><code><span class="kw">import</span> ast
<span class="kw">class</span> <span class="cl">ASTChunker</span>:
    <span class="kw">def</span> <span class="fn">chunk</span>(self, src, path):
        tree=ast.parse(src); lines=src.splitlines(); chunks=[]
        <span class="kw">for</span> node <span class="kw">in</span> ast.walk(tree):
            <span class="kw">if</span> isinstance(node,(ast.FunctionDef,ast.ClassDef)):
                chunks.append({<span class="st">"content"</span>:<span class="st">"\n"</span>.join(lines[node.lineno-<span class="num">1</span>:node.end_lineno]),
                               <span class="st">"meta"</span>:{<span class="st">"name"</span>:node.name,<span class="st">"file"</span>:path}})
        <span class="kw">return</span> chunks</code></pre>
</div></div>

<div class="qc" id="q14"><div class="qh" onclick="toggleQ('q14')"><div class="qn">14</div><div style="flex:1"><div class="qt">How do you choose the right embedding model for production RAG?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">Embeddings</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<table><tr><th>Model</th><th>MTEB Score</th><th>Cost</th><th>Best For</th></tr><tr><td>text-embedding-3-small</td><td>62.3</td><td>$0.02/1M</td><td>General, low cost</td></tr><tr><td>text-embedding-3-large</td><td>64.6</td><td>$0.13/1M</td><td>High accuracy</td></tr><tr><td>voyage-3</td><td>67.1</td><td>$0.06/1M</td><td>Best retrieval quality</td></tr><tr><td>nomic-embed-v1.5</td><td>62.4</td><td>Free (local)</td><td>Privacy, on-prem</td></tr><tr><td>bge-m3</td><td>66.5</td><td>Free (local)</td><td>Multilingual</td></tr></table>
<div class="eb"><h4>&#10060; Critical Mistake</h4><p class="at">Never mix embedding models at index vs. query time &mdash; results are <strong>meaningless</strong>. Store model name as metadata with your index. MTEB scores are averages; always benchmark on your domain data.</p></div>
</div></div>
</div>

<!-- ============================================================ -->
<!-- VECTOR DATABASES -->
<!-- ============================================================ -->
<div class="sec" id="vectordb">
<div class="sh"><div class="si" style="background:linear-gradient(135deg,#10b981,#059669);">&#128451;</div><h2>Vector Databases</h2></div>

<div class="qc" id="q15"><div class="qh" onclick="toggleQ('q15')"><div class="qn">15</div><div style="flex:1"><div class="qt">How does HNSW indexing work and what are its trade-offs?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">Vector DB</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at">HNSW builds a layered graph. Bottom layer: all vectors, M nearest neighbors each. Upper layers: sparse long-range connections for fast navigation. Search: enter at top, greedy navigate down. O(log N) complexity.</p>
<table><tr><th>Parameter</th><th>Default</th><th>Trade-off</th></tr><tr><td>M (connections)</td><td>16</td><td>&uarr;M = better recall, more memory</td></tr><tr><td>ef_construction</td><td>200</td><td>&uarr;ef = better quality, slower build</td></tr><tr><td>ef_search</td><td>50</td><td>&uarr;ef = better recall, slower queries</td></tr></table>
<pre><code><span class="kw">from</span> qdrant_client.models <span class="kw">import</span> VectorParams, Distance, HnswConfigDiff
client.create_collection(<span class="st">"docs"</span>,
    vectors_config=VectorParams(size=<span class="num">1536</span>, distance=Distance.COSINE),
    hnsw_config=HnswConfigDiff(m=<span class="num">16</span>, ef_construct=<span class="num">200</span>))</code></pre>
</div></div>

<div class="qc" id="q16"><div class="qh" onclick="toggleQ('q16')"><div class="qn">16</div><div style="flex:1"><div class="qt">Chroma vs. Qdrant vs. Weaviate vs. pgvector &mdash; which for a startup?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">Vector DB</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<table><tr><th>DB</th><th>Sweet Spot</th><th>Scale</th><th>Weakness</th></tr><tr><td>Chroma</td><td>Dev/prototyping</td><td>&lt;1M vecs</td><td>No production HA</td></tr><tr><td>Qdrant</td><td>Production + filtering</td><td>100M+ vecs</td><td>Newer ecosystem</td></tr><tr><td>Weaviate</td><td>Multi-modal + GraphQL</td><td>10M+ vecs</td><td>Complex ops</td></tr><tr><td>pgvector</td><td>Already using Postgres</td><td>&lt;5M w/ HNSW</td><td>Slower than dedicated</td></tr><tr><td>Pinecone</td><td>Fully managed, no ops</td><td>1B+ vecs</td><td>Vendor lock-in, cost</td></tr></table>
<div class="ins"><h4>&#128308; Recommendation</h4><p class="at"><strong>Start with pgvector</strong> (zero infra) for &lt;1M vectors. Migrate to <strong>Qdrant</strong> at 10M+ or when sub-10ms p99 matters. Avoid Chroma in production (no replication). Avoid Pinecone when cost matters.</p></div>
</div></div>

<div class="qc" id="q17"><div class="qh" onclick="toggleQ('q17')"><div class="qn">17</div><div style="flex:1"><div class="qt">How do you implement metadata filtering efficiently in a vector database?</div><div class="bdg"><span class="b bm">Mid-Level</span><span class="b bt">Vector DB</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<pre><code><span class="kw">from</span> qdrant_client.models <span class="kw">import</span> Filter, FieldCondition, MatchValue, Range
<span class="cm"># Create payload index for fast filtering</span>
client.create_payload_index(<span class="st">"docs"</span>, <span class="st">"category"</span>, <span class="st">"keyword"</span>)
results = client.search(<span class="st">"docs"</span>, query_vector=qv,
    query_filter=Filter(must=[
        FieldCondition(<span class="st">"category"</span>, match=MatchValue(value=<span class="st">"finance"</span>)),
        FieldCondition(<span class="st">"year"</span>, range=Range(gte=<span class="num">2024</span>)),
    ]), limit=<span class="num">10</span>)</code></pre>
<p class="at"><strong>Pre-filtering</strong>: filter then ANN search &mdash; exact counts, slower for large subsets. <strong>Post-filtering</strong>: ANN then filter &mdash; faster, needs k*10 buffer to get k results.</p>
</div></div>

<div class="qc" id="q18"><div class="qh" onclick="toggleQ('q18')"><div class="qn">18</div><div style="flex:1"><div class="qt">How would you design a multi-tenant vector database for a SaaS product?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">Vector DB</span><span class="b bt">Architecture</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<table><tr><th>Pattern</th><th>Isolation</th><th>When</th></tr><tr><td>Collection-per-tenant</td><td>Strong</td><td>Enterprise, strict isolation</td></tr><tr><td>Namespace</td><td>Logical</td><td>Medium tenants, same schema</td></tr><tr><td>Metadata filter (tenant_id)</td><td>Soft</td><td>Many small tenants (SaaS)</td></tr></table>
<div class="ins"><h4>&#128308; Hybrid Routing Pattern</h4>
<pre><code><span class="kw">class</span> <span class="cl">MTVectorStore</span>:
    THRESHOLD = <span class="num">100_000</span>
    <span class="kw">async def</span> <span class="fn">search</span>(self, tenant_id, query, k=<span class="num">10</span>):
        tenant = <span class="kw">await</span> self.get_tenant(tenant_id)
        <span class="kw">if</span> tenant.doc_count > self.THRESHOLD:
            <span class="kw">return await</span> self.qdrant.search(f<span class="st">"t_{tenant_id}"</span>, query, k)
        <span class="kw">return await</span> self.qdrant.search(<span class="st">"shared"</span>, query, k,
            filter=FieldCondition(<span class="st">"tenant_id"</span>, match=MatchValue(tenant_id)))</code></pre>
</div>
</div></div>
</div>

<!-- ============================================================ -->
<!-- RAG ARCHITECTURE -->
<!-- ============================================================ -->
<div class="sec" id="rag">
<div class="sh"><div class="si" style="background:linear-gradient(135deg,#f59e0b,#d97706);">&#128269;</div><h2>RAG Architecture</h2></div>

<div class="qc" id="q19"><div class="qh" onclick="toggleQ('q19')"><div class="qn">19</div><div style="flex:1"><div class="qt">Walk through a production RAG pipeline end-to-end</div><div class="bdg"><span class="b bm">Mid-Level</span><span class="b bt">RAG</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<div class="as"><h4>Offline Pipeline (Indexing)</h4><p class="at">Load (PDF/Word/HTML) &rarr; Clean (encoding, headers) &rarr; Chunk (256-512 tokens, 10% overlap) &rarr; Extract metadata (title, date, source) &rarr; Batch embed (100-500 texts) &rarr; Upsert (hash=ID, idempotent).</p></div>
<div class="as"><h4>Online Pipeline (Query)</h4><p class="at">Rewrite query (optional) &rarr; Retrieve (k=20) &rarr; Rerank with cross-encoder (top-5) &rarr; Assemble context (token budget check) &rarr; Generate (LLM + citations) &rarr; Validate (faithfulness check).</p></div>
<pre><code><span class="kw">from</span> sentence_transformers <span class="kw">import</span> CrossEncoder
<span class="kw">class</span> <span class="cl">ProductionRAG</span>:
    <span class="kw">def</span> <span class="fn">__init__</span>(self):
        self.retriever = QdrantRetriever()
        self.reranker = CrossEncoder(<span class="st">"cross-encoder/ms-marco-MiniLM-L-6-v2"</span>)
    <span class="kw">async def</span> <span class="fn">query</span>(self, q):
        candidates = <span class="kw">await</span> self.retriever.search(q, k=<span class="num">20</span>)
        scores = self.reranker.predict([(q, c.content) <span class="kw">for</span> c <span class="kw">in</span> candidates])
        top5 = [d <span class="kw">for</span> d,_ <span class="kw">in</span> sorted(zip(candidates,scores),
                key=<span class="kw">lambda</span> x:x[<span class="num">1</span>],reverse=<span class="kw">True</span>)[:<span class="num">5</span>]]
        resp = <span class="kw">await</span> self.llm.chat.completions.create(model=<span class="st">"gpt-4o"</span>,
            messages=[{<span class="st">"role"</span>:<span class="st">"user"</span>,<span class="st">"content"</span>:f<span class="st">"Context:{self._fmt(top5)}\nQ:{q}"</span>}])
        <span class="kw">return</span> {<span class="st">"answer"</span>:resp.choices[<span class="num">0</span>].message.content,<span class="st">"sources"</span>:top5}</code></pre>
</div></div>

<div class="qc" id="q20"><div class="qh" onclick="toggleQ('q20')"><div class="qn">20</div><div style="flex:1"><div class="qt">Bi-encoder vs cross-encoder &mdash; when to use each?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">RAG</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<table><tr><th>Property</th><th>Bi-Encoder</th><th>Cross-Encoder</th></tr><tr><td>Speed</td><td>Fast (pre-computed embeddings)</td><td>Slow (runs per query-doc pair)</td></tr><tr><td>Accuracy (nDCG@10)</td><td>~77-80%</td><td>~83-87%</td></tr><tr><td>Scales to</td><td>Millions of docs</td><td>~100 candidates max</td></tr><tr><td>Role in RAG</td><td>First-stage retrieval (k=20)</td><td>Second-stage reranking (20&#8594;5)</td></tr></table>
<div class="ins"><h4>&#128308; Two-Stage: The Production Standard</h4><p class="at">Retrieve-then-rerank outperforms either alone by 15-20%. Top rerankers: <code>cross-encoder/ms-marco-MiniLM-L-6-v2</code> (fast), <code>BAAI/bge-reranker-v2-m3</code> (multilingual), Cohere Rerank API (best managed option).</p></div>
</div></div>

<div class="qc" id="q21"><div class="qh" onclick="toggleQ('q21')"><div class="qn">21</div><div style="flex:1"><div class="qt">How do you detect and prevent hallucination in RAG systems?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">RAG</span><span class="b bt">Quality</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at">Types: (1) <strong>Intrinsic</strong>: contradicts context (most dangerous), (2) <strong>Extrinsic</strong>: adds facts not in context, (3) <strong>Query-context mismatch</strong>: docs don't contain answer but LLM answers anyway.</p>
<pre><code><span class="cm"># RAGAS faithfulness (LLM-as-judge, most accurate)</span>
<span class="kw">from</span> ragas.metrics <span class="kw">import</span> faithfulness
result = evaluate(dataset, metrics=[faithfulness])  <span class="cm"># 0.0-1.0</span>

<span class="cm"># NLI-based verification (no LLM API, faster, good for prod)</span>
nli = pipeline(<span class="st">"text-classification"</span>, model=<span class="st">"cross-encoder/nli-deberta-v3-small"</span>)
entailed = nli(f<span class="st">"{context} [SEP] {answer}"</span>)[<span class="num">0</span>][<span class="st">"label"</span>] == <span class="st">"ENTAILMENT"</span></code></pre>
<div class="eb"><h4>&#10060; Don't Trust "Only Answer from Context" Prompts</h4><p class="at">LLMs regularly override this instruction. You need <strong>post-generation verification</strong> &mdash; check claims against retrieved docs programmatically.</p></div>
</div></div>

<div class="qc" id="q22"><div class="qh" onclick="toggleQ('q22')"><div class="qn">22</div><div style="flex:1"><div class="qt">What is HyDE and when does query expansion help RAG retrieval?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">RAG</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at"><strong>HyDE</strong>: generate hypothetical answer &rarr; embed it &rarr; retrieve using that embedding. Works because a fake answer lands in the same embedding space as real documents.</p>
<pre><code><span class="kw">async def</span> <span class="fn">hyde</span>(q, retriever, llm):
    hyp = <span class="kw">await</span> llm.chat.completions.create(model=<span class="st">"gpt-4o-mini"</span>,
        messages=[{<span class="st">"role"</span>:<span class="st">"user"</span>,<span class="st">"content"</span>:f<span class="st">"Write a paragraph answering: {q}"</span>}])
    <span class="kw">return await</span> retriever.search(hyp.choices[<span class="num">0</span>].message.content, k=<span class="num">10</span>)

<span class="kw">async def</span> <span class="fn">multi_query</span>(q, retriever, llm):
    <span class="st">"""Generate 4 reformulations, retrieve for each, deduplicate."""</span>
    r = <span class="kw">await</span> llm.chat.completions.create(
        messages=[{<span class="st">"role"</span>:<span class="st">"user"</span>,<span class="st">"content"</span>:f<span class="st">"Generate 4 search queries for: {q}\nOutput JSON list."</span>}])
    queries = json.loads(r.choices[<span class="num">0</span>].message.content)
    seen = {}
    <span class="kw">for</span> query <span class="kw">in</span> queries:
        <span class="kw">for</span> doc <span class="kw">in</span> <span class="kw">await</span> retriever.search(query, k=<span class="num">5</span>): seen[doc.id] = doc
    <span class="kw">return</span> list(seen.values())</code></pre>
<div class="ins"><h4>&#128308; When HyDE Helps vs. Hurts</h4><p class="at"><strong>Helps:</strong> short/vague queries, terminology mismatch between user and docs. <strong>Hurts:</strong> very factual queries (risk of misleading hypothetical), negation queries. Always A/B test.</p></div>
</div></div>

<div class="qc" id="q23"><div class="qh" onclick="toggleQ('q23')"><div class="qn">23</div><div style="flex:1"><div class="qt">How do you build conversational RAG that handles follow-up questions?</div><div class="bdg"><span class="b bm">Mid-Level</span><span class="b bt">RAG</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at">Follow-ups like "What does it say about that?" have no meaning without prior context. Solution: <strong>query contextualization</strong> &mdash; rewrite to standalone question before retrieval.</p>
<pre><code><span class="kw">async def</span> <span class="fn">contextualize</span>(question, history, llm):
    <span class="kw">if not</span> history: <span class="kw">return</span> question
    hist = <span class="st">"\n"</span>.join([f<span class="st">"{m['role']}: {m['content']}"</span> <span class="kw">for</span> m <span class="kw">in</span> history[-<span class="num">6</span>:]])
    r = <span class="kw">await</span> llm.chat.completions.create(messages=[
        {<span class="st">"role"</span>:<span class="st">"system"</span>,<span class="st">"content"</span>:<span class="st">"Rewrite as standalone question using chat history."</span>},
        {<span class="st">"role"</span>:<span class="st">"user"</span>,<span class="st">"content"</span>:f<span class="st">"History:\n{hist}\nQuestion: {question}"</span>}])
    <span class="kw">return</span> r.choices[<span class="num">0</span>].message.content</code></pre>
</div></div>

<div class="qc" id="q24"><div class="qh" onclick="toggleQ('q24')"><div class="qn">24</div><div style="flex:1"><div class="qt">Your RAG retrieves irrelevant documents 30% of the time. How do you debug this?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">RAG</span><span class="b bt">Debugging</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<ul class="cl"><li>Sample 50 failure cases &mdash; categorize
