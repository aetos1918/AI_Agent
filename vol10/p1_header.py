#!/usr/bin/env python3
"""Part 1: Write HTML header and Q1-Q10 for ch35."""
import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))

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
ul.cl li::before{content:'check';color:var(--ok);font-weight:700;flex-shrink:0;margin-top:2px;}
.info{background:rgba(34,211,238,.08);border:1px solid rgba(34,211,238,.3);border-radius:7px;padding:1rem 1.3rem;margin-bottom:1.3rem;}
.info h3{color:var(--s);margin-bottom:.4rem;} .info p{color:var(--muted);font-size:.93rem;}
.mock{background:linear-gradient(135deg,rgba(16,185,129,.08),rgba(34,211,238,.05));border:1px solid rgba(16,185,129,.3);border-radius:11px;padding:1.3rem;margin:1.3rem 0;}
.mock h3{color:var(--ok);margin-bottom:.8rem;}
.chnav{display:flex;justify-content:space-between;margin-top:2.5rem;padding-top:1.3rem;border-top:1px solid var(--border);}
.chnav a{display:flex;align-items:center;gap:.4rem;padding:.65rem 1.3rem;background:var(--card);border:1px solid var(--border);border-radius:7px;color:var(--muted);text-decoration:none;font-size:.88rem;transition:all .2s;}
.chnav a:hover{border-color:var(--p);color:var(--txt);}
</style>"""

HEADER = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Ch 35: Senior AI Engineering Interview Prep | AI Engineering Masterclass</title>
""" + STYLE + """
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
  <p class="sub">62 Q&As with beginner explanations, senior-level depth, code, trade-offs, follow-ups. For Python Engineers transitioning to Senior AI Engineering roles.</p>
</div>
<div class="wrap">
<div class="info"><h3>&#127942; How to Use</h3><p>Green=Beginner, Orange=Mid-Level, Red=Senior. Click to expand. Study follow-up questions - they reveal what interviewers truly care about.</p></div>
"""

Q1_10 = """
<div class="sec" id="llm">
<div class="sh"><div class="si" style="background:linear-gradient(135deg,#6366f1,#4f46e5);">&#129504;</div><h2>LLM Fundamentals</h2></div>

<div class="qc" id="q1"><div class="qh" onclick="toggleQ('q1')"><div class="qn">1</div><div style="flex:1"><div class="qt">What is an LLM and how does it generate text?</div><div class="bdg"><span class="b bb">Beginner</span><span class="b bt">LLM</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<div class="as"><h4>Beginner</h4><p class="at">An LLM predicts the next token from billions of training docs. Auto-regressive: append token, predict next, repeat until stop token.</p></div>
<div class="ins"><h4>&#128308; Sampling Strategies</h4><ul class="cl"><li><strong>Greedy:</strong> argmax - deterministic, repetitive</li><li><strong>Temperature T:</strong> divide logits by T. T&lt;1=focused, T&gt;1=random</li><li><strong>Top-p (nucleus):</strong> smallest token set with cumulative prob &ge;p</li><li><strong>Top-k:</strong> restrict to k highest-prob tokens</li></ul></div>
<pre><code>def sample_token(logits, temperature=1.0, top_p=0.9):
    scaled = logits / temperature
    probs = np.exp(scaled - np.max(scaled)); probs /= probs.sum()
    idx = np.argsort(probs)[::-1]
    cut = np.searchsorted(np.cumsum(probs[idx]), top_p)
    mask = np.zeros_like(probs); mask[idx[:cut+1]] = 1
    filtered = probs * mask; filtered /= filtered.sum()
    return np.random.choice(len(probs), p=filtered)</code></pre>
<div class="fu"><h4>Follow-up Questions</h4><ul><li>Why does temperature=0 not exactly equal greedy decoding?</li><li>What is repetition penalty and when would you use it?</li><li>How does speculative decoding speed up inference by 2-3x?</li></ul></div>
</div></div>

<div class="qc" id="q2"><div class="qh" onclick="toggleQ('q2')"><div class="qn">2</div><div style="flex:1"><div class="qt">Explain context window, tokens, and their practical limits</div><div class="bdg"><span class="b bm">Mid-Level</span><span class="b bt">LLM</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at">A <strong>token</strong> is ~0.75 words (4 chars). The <strong>context window</strong> = max total tokens (input+output) in one API call.</p>
<table><tr><th>Model</th><th>Context</th><th>Sweet Spot</th></tr><tr><td>GPT-4o</td><td>128K</td><td>~80K</td></tr><tr><td>Claude 3.5 Sonnet</td><td>200K</td><td>~100K</td></tr><tr><td>Gemini 1.5 Pro</td><td>1M</td><td>~500K</td></tr><tr><td>Llama 3.1 70B</td><td>128K</td><td>~32K on-prem</td></tr></table>
<div class="ins"><h4>&#128308; Lost in the Middle Problem</h4><p class="at">LLMs perform best on info at <strong>beginning and end</strong> of context (Liu et al., 2023). Place most important RAG chunks at start/end. This is why reranking matters.</p></div>
<pre><code>import tiktoken
def count_tokens(text, model="gpt-4o"):
    enc = tiktoken.encoding_for_model(model)
    return len(enc.encode(text))
# Budget: SYSTEM=2000, HISTORY=10000, RAG=8000, OUTPUT=4000</code></pre>
<div class="eb"><h4>&#10060; Common Mistake</h4><p class="at">Not tracking token budgets. OpenAI silently truncates from beginning when context exceeds window &mdash; your system prompt disappears! Implement a context manager that trims history intelligently.</p></div>
</div></div>

<div class="qc" id="q3"><div class="qh" onclick="toggleQ('q3')"><div class="qn">3</div><div style="flex:1"><div class="qt">What is RLHF and why does it matter for production AI systems?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">LLM</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at"><strong>RLHF</strong>: (1) SFT on human-written examples, (2) Reward Model trained on preference rankings, (3) PPO to maximize reward while staying close to SFT policy via KL divergence penalty.</p>
<div class="ins"><h4>&#128308; Production Implications</h4><ul class="cl"><li>Sycophancy bias: models agree with users. Test disagreement scenarios explicitly.</li><li>Reward hacking: model seems helpful but isn't. Use multi-metric evaluation.</li><li><strong>DPO</strong> (Direct Preference Optimization) skips reward model, trains directly from preferences - used in Llama 3, Mistral, Gemma. More stable training.</li></ul></div>
<div class="fu"><h4>Follow-up Questions</h4><ul><li>What is Constitutional AI (CAI) and how does Anthropic use it?</li><li>How does DPO differ from RLHF mathematically?</li><li>What is alignment tax and how does it affect capability benchmarks?</li></ul></div>
</div></div>

<div class="qc" id="q4"><div class="qh" onclick="toggleQ('q4')"><div class="qn">4</div><div style="flex:1"><div class="qt">Fine-tuning vs. RAG vs. prompt engineering &mdash; when to use each?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">LLM</span><span class="b bt">Architecture</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<table><tr><th>Approach</th><th>When to Use</th><th>Cost</th><th>Data Freshness</th></tr><tr><td>Prompt Engineering</td><td>Style, format, persona, general task steering</td><td>$0</td><td>Realtime</td></tr><tr><td>RAG</td><td>Company docs, frequently updated knowledge</td><td>Infra cost</td><td>Realtime</td></tr><tr><td>Fine-Tuning</td><td>Domain style, format consistency, reduce prompt length</td><td>$$$ GPU</td><td>Frozen</td></tr><tr><td>RAG + Fine-Tune</td><td>Domain expertise + current data needed</td><td>$$$+infra</td><td>Realtime</td></tr></table>
<div class="ins"><h4>&#128308; Senior Decision Rule</h4><p class="at"><strong>Always try prompt engineering first, then RAG, fine-tune only if both fail.</strong> Never fine-tune to inject knowledge &mdash; it becomes stale. Use RAG for knowledge, fine-tune for behavior/style/format.</p></div>
</div></div>

<div class="qc" id="q5"><div class="qh" onclick="toggleQ('q5')"><div class="qn">5</div><div style="flex:1"><div class="qt">What is quantization and how does it affect performance vs. memory?</div><div class="bdg"><span class="b bm">Mid-Level</span><span class="b bt">LLM</span><span class="b bt">Production</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at">Quantization reduces weight precision from float32 to smaller representations, reducing memory and speeding inference.</p>
<table><tr><th>Format</th><th>Bits</th><th>Memory (70B)</th><th>Quality Loss</th></tr><tr><td>FP32</td><td>32</td><td>~140GB</td><td>None (baseline)</td></tr><tr><td>BF16/FP16</td><td>16</td><td>~70GB</td><td>Negligible</td></tr><tr><td>INT8 (GPTQ)</td><td>8</td><td>~35GB</td><td>Minimal</td></tr><tr><td>Q4_K_M (GGUF)</td><td>~4.5</td><td>~40GB</td><td>Small</td></tr><tr><td>Q2_K</td><td>~2.5</td><td>~22GB</td><td>Noticeable</td></tr></table>
<pre><code>from transformers import AutoModelForCausalLM, BitsAndBytesConfig
import torch
bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
    bnb_4bit_compute_dtype=torch.bfloat16, bnb_4bit_use_double_quant=True)
model = AutoModelForCausalLM.from_pretrained("meta-llama/Llama-3-70b-hf",
    quantization_config=bnb, device_map="auto")</code></pre>
</div></div>
</div>

<div class="sec" id="transformers">
<div class="sh"><div class="si" style="background:linear-gradient(135deg,#8b5cf6,#6366f1);">&#9889;</div><h2>Transformer Architecture</h2></div>

<div class="qc" id="q6"><div class="qh" onclick="toggleQ('q6')"><div class="qn">6</div><div style="flex:1"><div class="qt">Explain multi-head attention &mdash; what problem does it solve?</div><div class="bdg"><span class="b bm">Mid-Level</span><span class="b bt">Transformer</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at">Attention formula: Attention(Q,K,V) = softmax(QK&#7488; / &radic;d_k) &middot; V</p>
<div class="as"><h4>Q/K/V Intuition</h4><ul class="cl"><li><strong>Q (Query):</strong> "What am I looking for?"</li><li><strong>K (Key):</strong> "What do I offer?"</li><li><strong>V (Value):</strong> "What do I actually contain?"</li><li><strong>&radic;d_k scaling:</strong> Prevents large dot products in high dims, stabilizes gradients</li></ul></div>
<div class="ins"><h4>&#128308; Why Multiple Heads?</h4><p class="at">Each head learns different relationship types simultaneously: syntactic dependencies, coreference, positional patterns, semantic similarity. Each head has own W_Q, W_K, W_V projections. Outputs concatenated and projected. GPT-4 reportedly has 96 heads per layer.</p></div>
<div class="fu"><h4>Follow-up Questions</h4><ul><li>What is KV cache and how does it reduce inference cost?</li><li>What is Flash Attention and what problem does it solve?</li><li>What is GQA (Grouped Query Attention) used in Llama 3?</li></ul></div>
</div></div>

<div class="qc" id="q7"><div class="qh" onclick="toggleQ('q7')"><div class="qn">7</div><div style="flex:1"><div class="qt">What is KV cache and why is it critical for production LLM serving?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">Transformer</span><span class="b bt">Production</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at">Without KV cache: every new token recomputes K&amp;V for ALL previous tokens &mdash; O(n&sup2;) work. KV cache stores K/V matrices for all previous tokens; only the new token's Q/K/V is computed each step.</p>
<div class="ins"><h4>&#128308; Production Techniques</h4><ul class="cl"><li><strong>PagedAttention (vLLM):</strong> stores KV cache in non-contiguous pages (like virtual memory), enables 24x higher throughput by eliminating fragmentation</li><li><strong>Prefix caching:</strong> cache KV for system prompt across requests &mdash; huge win with long system prompts</li><li><strong>GQA/MQA:</strong> Llama 3 uses Grouped Query Attention &mdash; fewer KV heads = smaller cache</li></ul></div>
<pre><code>from vllm import LLM, SamplingParams
llm = LLM(model="meta-llama/Llama-3-70b-Instruct", tensor_parallel_size=4,
    gpu_memory_utilization=0.90, enable_prefix_caching=True, max_model_len=32768)
outputs = llm.generate(prompts, SamplingParams(temperature=0.7, max_tokens=512))</code></pre>
</div></div>

<div class="qc" id="q8"><div class="qh" onclick="toggleQ('q8')"><div class="qn">8</div><div style="flex:1"><div class="qt">What is Flash Attention and what engineering problem does it solve?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">Transformer</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at">Standard attention is <strong>memory-bound</strong>: reading/writing the N&times;N attention matrix to HBM (GPU high-bandwidth memory) is the bottleneck. For N=8K context = 64M floats per head per layer.</p>
<div class="ins"><h4>&#128308; Flash Attention Innovation (Dao et al., 2022)</h4><ul class="cl"><li><strong>Tiling:</strong> process Q,K,V in SRAM-fitting blocks with online softmax to combine</li><li><strong>Recomputation:</strong> recompute attention in backward pass instead of storing N&times;N &mdash; trades compute for memory</li><li><strong>Result:</strong> 2-4x faster, O(N) memory vs O(N&sup2;). FA2 and FA3 are now standard in production LLM training/inference.</li></ul></div>
</div></div>

<div class="qc" id="q9"><div class="qh" onclick="toggleQ('q9')"><div class="qn">9</div><div style="flex:1"><div class="qt">What is RoPE and how does it enable long-context extension?</div><div class="bdg"><span class="b bs">Senior</span><span class="b bt">Transformer</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<p class="at">RoPE (Rotary Position Embedding) encodes position by rotating Q/K vectors in the complex plane. The dot product Q&middot;K captures relative position after rotation &mdash; no need to add absolute position to embeddings.</p>
<table><tr><th>Method</th><th>Used In</th><th>Key Property</th></tr><tr><td>Sinusoidal</td><td>Original Transformer</td><td>Fixed, extrapolates poorly</td></tr><tr><td>Learned (absolute)</td><td>GPT-2, BERT</td><td>Fixed max length at training</td></tr><tr><td>ALiBi</td><td>MPT, BLOOM</td><td>Attention bias, good length generalization</td></tr><tr><td>RoPE</td><td>Llama, Mistral, GPT-NeoX</td><td>Relative positions, extends well via YaRN</td></tr></table>
<div class="ins"><h4>&#128308; YaRN / LongRoPE Context Extension</h4><p class="at">Extend context windows by modifying rotation frequencies. This is how Llama 3.1 extended from 8K to 128K context without full retraining. The key insight: interpolate or extrapolate the rotation angles.</p></div>
</div></div>

<div class="qc" id="q10"><div class="qh" onclick="toggleQ('q10')"><div class="qn">10</div><div style="flex:1"><div class="qt">Encoder-only vs decoder-only vs encoder-decoder transformers</div><div class="bdg"><span class="b bb">Beginner</span><span class="b bt">Transformer</span></div></div><span class="ti">&#9660;</span></div>
<div class="qb"><div class="al">Answer</div>
<table><tr><th>Architecture</th><th>Attention Type</th><th>Models</th><th>Best For</th></tr><tr><td>Encoder-only</td><td>Bidirectional (sees all)</td><td>BERT, RoBERTa, E5, BGE</td><td>Embeddings, classification, NER</td></tr><tr><td>Decoder-only</td><td>Causal (past tokens only)</td><td>GPT-4, Llama, Claude, Mistral</td><td>Generation, chat, reasoning</td></tr><tr><td>Encoder-Decoder</td><td>Both + cross-attention</td><td>T5, BART, Whisper</td><td>Translation, summarization, ASR</td></tr></table>
<div class="ins"><h4>&#128308; Why Decoder-Only Won for LLMs</h4><p class="at">GPT-3 showed that large autoregressive models can do everything via text generation (classification as "yes/no", translation as completion). Single objective at massive scale beats specialized architectures. BERT-style encoders are still better for retrieval embeddings because bidirectional attention produces richer representations.</p></div>
</div></div>
</div>
"""

with open("ch35_interview_prep.html", "w", encoding="utf-8") as f:
    f.write(HEADER + Q1_10)

print("Part 1 written: header + Q1-Q10")
