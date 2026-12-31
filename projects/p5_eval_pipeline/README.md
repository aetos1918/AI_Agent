# Project 5: AI Evaluation Pipeline — Masterclass Capstone

**AI Engineering Masterclass — Vol 7 Capstone & Final Project**

## Overview
Build a complete evaluation pipeline for AI systems — the professional practice that separates production AI engineers from hobbyists. This project implements the full evaluation stack: metrics computation, golden dataset management, CI/CD integration, and regression detection.

## Learning Objectives
- Implement RAGAS-inspired evaluation metrics from scratch (CPU-only)
- Build a golden dataset management system
- Create a CI/CD evaluation gate that blocks deployment on quality regression
- Implement LLM-as-judge scoring (mock, no API key needed)
- Track evaluation metrics over time (trend detection)

## Project Structure
```
p5_eval_pipeline/
├── src/
│   ├── metrics.py          # Evaluation metrics (faithfulness, relevancy, recall)
│   ├── dataset.py          # Golden dataset management
│   ├── evaluator.py        # Evaluation runner and reporter
│   └── gate.py             # CI/CD deployment gate
├── tests/
│   ├── test_metrics.py     # Unit tests for metric computations
│   ├── test_evaluator.py   # Integration tests for eval pipeline
│   └── test_gate.py        # Tests for deployment gate logic
├── sample_data/
│   └── golden_dataset.json # Sample Q&A evaluation dataset
├── pyproject.toml
└── README.md
```

## Lab Exercises

### Lab 5.1: Implement Retrieval Metrics
Implement Precision@k, Recall@k, and nDCG@k for retrieval evaluation. These are the fundamental IR metrics for RAG systems.

### Lab 5.2: Implement Generation Metrics
Implement token overlap-based faithfulness (without LLM API). Measure what fraction of answer tokens appear in the context.

### Lab 5.3: Golden Dataset Management
Build a dataset class that loads (question, context, expected_answer) triples from JSON. Add split (train/test), deduplication, and versioning.

### Lab 5.4: Evaluation Runner
Build an evaluation runner that runs all metrics over a dataset and produces a structured report with pass/fail per metric.

### Lab 5.5: CI/CD Deployment Gate
Implement a gate that exits with code 1 (CI failure) if any metric drops below configured thresholds. Write a sample GitHub Actions YAML that uses it.

## Assessment Criteria
- [ ] All retrieval metrics produce correct values on known examples
- [ ] Generation metrics correctly score faithful vs. hallucinated answers
- [ ] Dataset class handles malformed JSON gracefully
- [ ] Gate correctly blocks deployment when metrics fall below threshold
- [ ] pytest suite passes with 100% coverage on core metrics
