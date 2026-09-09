# CyberScout Intel: DeVry Coursework & Intel Distiller

An offline, air-gapped AI study companion and academic document distillation engine powered by your local **NVIDIA GeForce RTX 3050 GPU** (4GB VRAM) and **Ollama**. Built specifically for Austin Davis (U.S. Army Veteran 19D Cavalry Scout / DeVry Cyber Security student) to strip textbook and academic fluff from dense coursework, automatically ingesting text from the Windows clipboard and generating punchy technical briefs, discussion board answers, and CLI cheat sheets with zero typing.

---

## Dedicated Local Engine & Architecture

* **Dedicated AI Model**: **`llama3.1:8b`** (8 Billion parameters, 4.7 GB) running locally on `http://127.0.0.1:11434`.
* **Hardware Acceleration**: On-device NVIDIA GeForce RTX 3050 (4GB CUDA) with zero CPU swapping.
* **100% Private & Air-Gapped**: Zero cloud calls; no coursework, notes, or prompts ever leave your host.

---

## Sequential Map-Reduce Architecture (Zero Truncation & Zero Bloat)

To solve the dual challenges of context collapse on multi-thousand-word readings and algorithmic echoing from sequential chunking, CyberScout Intel utilizes an automated **Map-Reduce Pipeline**:

```
[Dense Coursework Reading: 1,000 to 10,000+ Words]
                         │
                         ▼
[MAP PHASE: Sequential Academic Chunking]
  * Text > 1,800 words is auto-split along paragraph boundaries into ~1,800-word blocks.
  * Each block runs through llama3.1:8b using strict JSON schema extraction.
  * Eliminates Ollama prompt truncation (100% of text is processed).
                         │
                         ▼
[REDUCE PHASE - Step 1: Programmatic Normalization & Cross-Section Isolation]
  * Framework Alias Normalization: Merges "SCAP" and "Security Content Automation Protocol".
  * Cross-Section Isolation: Purges Red/Blue/Purple/White teams from general taxonomy;
    keeps teams strictly inside [TEAMS & TESTING APPROACHES].
  * Functional Tool Clustering: Synthesizes individual utilities into standard families:
    `Category: Tool1, Tool2, Tool3 — Purpose` (e.g. Password Attack Tools: Hydra, Hashcat, Medusa).
  * ROE Deduplication: Merges redundant mentions of written consent into one definitive rule.
                         │
                         ▼
[REDUCE PHASE - Step 2: Semantic LLM Consolidation Pass]
  * Sends the ~1,200-word draft matrix back to Ollama with a strict consolidation prompt.
  * Merges recurring concepts, removes fluff, and synthesizes an authoritative study matrix.
                         │
                         ▼
[REDUCE PHASE - Step 3: Programmatic Line & Noise Filtering]
  * Strips conversational AI preamble ("Note: I have removed...").
  * Strips duplicate bullet lines to guarantee an immaculate final guide.
```

---

## Universal Academic Cybersecurity Schema

The extraction matrix dynamically adapts to any DeVry coursework or certification module (Security+, CySA+, CEH):

1. **`[FRAMEWORKS & STANDARDS]`**: NIST SP 800-115, SCAP (CVE, CVSS, OVAL, XCCDF), MITRE ATT&CK, ISO.
2. **`[METHODOLOGIES & PHASES]`**: NIST 4-Phase Penetration Testing (*Planning -> Discovery -> Attack -> Reporting*) kept strictly distinct from Reconnaissance sub-phases (*Passive, Active, Vulnerability Analysis*) and Deming PDCA.
3. **`[TAXONOMY & CORE DEFINITIONS]`**: Credentialed vs. Non-Credentialed, Vulnerability Scanning vs. Penetration Testing, Assessment vs. Audit vs. Attestation.
4. **`[TEAMS & TESTING APPROACHES]`**: Red, Blue, Purple, White Teams; Black, White, Gray Box testing.
5. **`[TOOLS & TECHNOLOGIES]`**: Categorically grouped operational tools and scanners.
6. **`[REMEDIATION & DEFENSIVE CONTROLS]`**: Patching, compensating controls, isolation, policy enforcement.
7. **`[EXAM GOTCHAS & RULES OF ENGAGEMENT]`**: Written authorization, legal boundaries, out-of-scope risks.
8. **`[GLOSSARY & ACRONYMS]`**: Expands all technical acronyms.

---

## 1-Key Ergonomics (Zero Typing Required)

1. **Copy Coursework (`Ctrl + C`)**:
   * Highlight any reading, lab guide, or discussion prompt in Canvas, Edge, or a PDF.
2. **Launch CyberScout Intel**:
   * Double-click the desktop icon **`CyberScout Intel`** (or run `Launch_Intel.bat`).
   * The tool automatically polls the clipboard and displays word/character counts.
3. **Trigger 1-Key Action**:
   * **`[1] Executive Intel Brief (TL;DR)`**: Runs the Map-Reduce pipeline to generate the zero-loss study matrix.
   * **`[2] Discussion Board Post Generator`**: Drafts an articulate, university-level post grounded in practical cyber defense.
   * **`[3] CLI Command & Tool Extractor`**: Scans the text and builds a structured cheat sheet of commands, flags, and ports.
   * **`[4] Rapid Quiz Drill`**: Generates 3 targeted multiple-choice comprehension questions.
4. **Clipboard & Persistence**:
   * **`[y] Quick-Copy`**: Copies output directly back to Windows Clipboard for 1-click paste (`Ctrl + V`) into Canvas.
   * **`[s] Save Note`**: Archives output and source excerpt to a timestamped Markdown file in `Notes/`.
   * **`[c] Read Clipboard`**: Ingest fresh clipboard text anytime.
   * **`[f] Read Dropzone`**: Ingest `.txt` or `.md` files dropped into `dropzone/`.
   * **`[x] Exit`**: Graceful shutdown.
