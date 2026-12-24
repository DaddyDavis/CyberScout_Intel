import json
import re
import requests
from typing import Generator, Callable, Optional

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"

AVAILABLE_MODELS = [
    "whiterabbitneo:latest",
    "wrn-arsenal:latest",
    "pentest-3b:latest",
    "foundation-sec:latest",
    "mistral-nemo:latest",
]

TOOL_FAMILIES = {
    "Password Attack & Cracking Tools": {
        "keywords": ["hydra", "hashcat", "medusa", "john the ripper", "john", "patator", "cain", "ophcrack", "mimikatz", "rubeus", "thc-hydra", "crowbar"],
        "default_purpose": "Online network authentication brute-forcing and offline GPU/CPU cryptographic hash cracking."
    },
    "Vulnerability Scanners": {
        "keywords": ["nessus", "openvas", "qualys", "nexpose", "nikto", "scap scanner", "gvm", "rapid7"],
        "default_purpose": "Automated network and host auditing to identify CVEs, missing patches, and compliance flaws."
    },
    "Port & Network Scanners": {
        "keywords": ["nmap", "masscan", "angry ip scanner", "zmap", "netcat", "nc"],
        "default_purpose": "Host discovery, port scanning, service enumeration, and OS fingerprinting."
    },
    "Packet Analyzers & Sniffers": {
        "keywords": ["wireshark", "tcpdump", "tshark", "ettercap", "kismet"],
        "default_purpose": "Capturing and inspecting raw network frames, protocol decodes, and packet streams."
    },
    "Exploitation Frameworks": {
        "keywords": ["metasploit", "armitage", "cobalt strike", "empire", "canvas", "core impact"],
        "default_purpose": "Developing and executing verified exploit payloads against discovered vulnerabilities."
    },
    "Web Application Testing & Proxies": {
        "keywords": ["burp suite", "burp", "owasp zap", "zap", "sqlmap", "wpscan", "gobuster", "dirbuster", "ffuf"],
        "default_purpose": "Intercepting HTTP traffic, testing injection flaws (SQLi/XSS), and directory brute-forcing."
    },
    "OSINT & Reconnaissance": {
        "keywords": ["maltego", "recon-ng", "theharvester", "shodan", "censys", "whois", "dig", "nslookup", "builtwith", "hacksearch"],
        "default_purpose": "Passive open-source intelligence gathering, domain research, and infrastructure mapping."
    },
    "Wireless Security Tools": {
        "keywords": ["aircrack-ng", "aircrack", "wifite", "reaver"],
        "default_purpose": "Wireless 802.11 packet capture, WEP/WPA/WPA2 handshake capture, and key cracking."
    }
}

def chunk_text(text: str, max_words: int = 1800) -> list[str]:
    """Splits text into chunks of at most max_words, respecting paragraph boundaries."""
    text_clean = text.strip()
    words = text_clean.split()
    if len(words) <= max_words:
        return [text_clean]

    paragraphs = [p.strip() for p in text_clean.split("\n\n") if p.strip()]
    if len(paragraphs) <= 1:
        paragraphs = [p.strip() for p in text_clean.split("\n") if p.strip()]

    chunks = []
    current_paras = []
    current_words = 0

    for para in paragraphs:
        p_len = len(para.split())
        if current_words + p_len > max_words and current_paras:
            chunks.append("\n\n".join(current_paras))
            current_paras = [para]
            current_words = p_len
        else:
            current_paras.append(para)
            current_words += p_len

    if current_paras:
        chunks.append("\n\n".join(current_paras))

    final_chunks = []
    for c in chunks:
        c_words = c.split()
        if len(c_words) > (max_words + 300):
            for i in range(0, len(c_words), max_words):
                final_chunks.append(" ".join(c_words[i:i + max_words]))
        else:
            final_chunks.append(c)

    return final_chunks


def merge_brief_data(merged: dict, chunk_data: dict) -> dict:
    """Combines JSON extraction lists across chunks before synthesis."""
    if not isinstance(chunk_data, dict):
        return merged

    for key in [
        "frameworks_and_standards",
        "core_taxonomies_and_definitions",
        "methodologies_and_phases",
        "security_teams_and_testing_types",
        "tools_and_technologies",
        "remediation_and_defenses",
        "exam_traps_and_rules_of_engagement",
        "acronyms_and_glossary"
    ]:
        chunk_items = chunk_data.get(key, [])
        if isinstance(chunk_items, list):
            merged.setdefault(key, []).extend(chunk_items)

    return merged


def synthesize_tools(tools_list: list[dict]) -> list[dict]:
    """Synthesizes disparate tools into clean functional categories (Category: Tool1, Tool2, Tool3)."""
    categorized = {}
    standalone = []
    category_names_lower = [c.lower() for c in TOOL_FAMILIES.keys()]

    for item in tools_list:
        if not isinstance(item, dict) or not item.get("tool"):
            continue
        tool_raw = item["tool"].strip()
        purpose = item.get("purpose", "").strip()
        tool_lower = tool_raw.lower()

        matched_cat = None
        for cat_name, cat_data in TOOL_FAMILIES.items():
            if any(kw in tool_lower for kw in cat_data["keywords"]):
                matched_cat = cat_name
                break

        if matched_cat:
            if matched_cat not in categorized:
                categorized[matched_cat] = {"tools": [], "purposes": []}

            found_keywords = []
            for kw in TOOL_FAMILIES[matched_cat]["keywords"]:
                if re.search(r'\b' + re.escape(kw) + r'\b', tool_lower):
                    found_keywords.append(kw.title())

            if found_keywords:
                for fk in found_keywords:
                    if fk.lower() not in [t.lower() for t in categorized[matched_cat]["tools"]]:
                        categorized[matched_cat]["tools"].append(fk)
            else:
                clean_name = re.split(r'[\(\:\-\,]', tool_raw)[0].strip()
                if clean_name.lower() not in category_names_lower and clean_name.lower() not in [t.lower() for t in categorized[matched_cat]["tools"]]:
                    categorized[matched_cat]["tools"].append(clean_name)

            if purpose and purpose not in categorized[matched_cat]["purposes"]:
                categorized[matched_cat]["purposes"].append(purpose)
        else:
            if not any(s["tool"].lower() == tool_raw.lower() for s in standalone):
                standalone.append({"tool": tool_raw, "purpose": purpose})

    synthesized = []
    for cat_name, cat_data in categorized.items():
        tools = cat_data["tools"]
        tools_str = ", ".join(tools) if tools else ""
        purpose_str = TOOL_FAMILIES[cat_name]["default_purpose"]

        if tools_str:
            label = f"{cat_name}: {tools_str}"
        else:
            label = cat_name

        synthesized.append({
            "tool": label,
            "purpose": purpose_str
        })

    synthesized.extend(standalone)
    return synthesized


def deduplicate_gotchas(gotchas: list[str]) -> list[str]:
    """Eliminates redundant exam traps and merges repetitive rules of engagement."""
    deduped = []
    topic_buckets = {
        "written_consent_roe": [
            "written", "consent", "authorization", "permission", "rules of engagement", "roe", "contract", "legal"
        ],
        "scope_boundary": [
            "out of scope", "out-of-scope", "boundary", "production impact", "denial of service"
        ]
    }
    handled_topics = set()

    for g in gotchas:
        if not isinstance(g, str) or not g.strip():
            continue
        g_clean = g.strip()
        g_lower = g_clean.lower()

        matched_topic = None
        for topic, keywords in topic_buckets.items():
            matches = sum(1 for kw in keywords if kw in g_lower)
            if matches >= 2 or (topic == "written_consent_roe" and ("written" in g_lower and any(k in g_lower for k in ["consent", "authoriz", "roe", "permission"]))):
                matched_topic = topic
                break

        if matched_topic:
            if matched_topic not in handled_topics:
                handled_topics.add(matched_topic)
                deduped.append(g_clean)
            else:
                for idx, existing in enumerate(deduped):
                    if any(kw in existing.lower() for kw in topic_buckets[matched_topic]):
                        if len(g_clean) > len(existing):
                            deduped[idx] = g_clean
                        break
        else:
            words_curr = set(re.findall(r'\w{4,}', g_lower))
            is_dup = False
            for idx, existing in enumerate(deduped):
                words_exist = set(re.findall(r'\w{4,}', existing.lower()))
                if not words_curr or not words_exist:
                    continue
                intersection = words_curr.intersection(words_exist)
                jaccard = len(intersection) / max(len(words_curr.union(words_exist)), 1)
                if jaccard > 0.40:
                    is_dup = True
                    if len(g_clean) > len(existing):
                        deduped[idx] = g_clean
                    break
            if not is_dup:
                deduped.append(g_clean)

    return deduped


def clean_markdown_lines(md_text: str) -> str:
    """Strips conversational intro/outro text and removes exact or near-duplicate bullet lines."""
    lines = md_text.split("\n")
    cleaned = []
    seen_bullets = set()

    for line in lines:
        stripped = line.strip()
        if stripped.lower().startswith(("here is", "here's", "note:", "i have", "i've", "below is", "in this study")):
            continue

        if stripped.startswith(("- ", "* ")):
            body = re.sub(r'^[\-\*]\s+', '', stripped).strip()
            key = re.sub(r'[^a-z0-9]', '', body.lower())[:45]

            if "written" in stripped.lower() and any(k in stripped.lower() for k in ["consent", "authoriz", "roe", "permission"]):
                key = "universal_written_consent_roe_key"

            if key in seen_bullets:
                continue
            seen_bullets.add(key)
            cleaned.append(line)
        else:
            cleaned.append(line)

    return "\n".join(cleaned).strip()


def synthesize_brief_data(data: dict) -> dict:
    """Applies categorical logic, deduplicates algorithmic echoing, and synthesizes study matrices."""
    if not isinstance(data, dict):
        return data

    # 1. Synthesize Frameworks & Standards
    frameworks = data.get("frameworks_and_standards", [])
    deduped_frameworks = []
    seen_fw = {}
    for fw in frameworks:
        if not isinstance(fw, dict) or not fw.get("name"):
            continue
        name = fw["name"].strip()
        desc = fw.get("description", "").strip()

        acr_match = re.search(r'\(([A-Z0-9\-]{2,10})\)', name)
        if acr_match:
            canon = acr_match.group(1).upper()
        else:
            canon = None
            for kw in ["SCAP", "NIST", "CVSS", "CVE", "CPE", "CCE", "OVAL", "XCCDF", "MITRE", "ISO", "CIS", "OWASP"]:
                if re.search(r'\b' + kw + r'\b', name, re.IGNORECASE):
                    if kw == "NIST":
                        m = re.search(r'NIST[\s\-_]*(?:SP)?[\s\-_]*([0-9\-]+)', name, re.IGNORECASE)
                        canon = f"NIST-SP-{m.group(1)}" if m else "NIST"
                    else:
                        canon = kw
                    break
            if not canon:
                canon = re.sub(r'[^a-z0-9]', '', name.lower())

        if canon not in seen_fw:
            seen_fw[canon] = {"name": name, "description": desc}
            deduped_frameworks.append(seen_fw[canon])
        else:
            prev = seen_fw[canon]
            if len(desc) > len(prev["description"]):
                prev["description"] = desc
            if ("(" in name and ")" in name and "(" not in prev["name"]) or (len(name) > len(prev["name"]) and "(" not in prev["name"]):
                prev["name"] = name
    data["frameworks_and_standards"] = deduped_frameworks

    # 2. Synthesize Security Teams & Testing Types
    teams = data.get("security_teams_and_testing_types", [])
    deduped_teams = []
    seen_teams = {}
    for t in teams:
        if not isinstance(t, dict) or not t.get("category"):
            continue
        cat = t["category"].strip()
        desc = t.get("description", "").strip()
        cat_lower = cat.lower()

        if "purple" in cat_lower:
            canon_cat = "Purple Team"
        elif "red" in cat_lower and "team" in cat_lower:
            canon_cat = "Red Team"
        elif "blue" in cat_lower and "team" in cat_lower:
            canon_cat = "Blue Team"
        elif "white" in cat_lower and "team" in cat_lower:
            canon_cat = "White Team"
        elif "black box" in cat_lower:
            canon_cat = "Black Box Testing"
        elif "white box" in cat_lower:
            canon_cat = "White Box Testing"
        elif "gray box" in cat_lower or "grey box" in cat_lower:
            canon_cat = "Gray Box Testing"
        else:
            canon_cat = cat

        if canon_cat not in seen_teams:
            seen_teams[canon_cat] = {"category": canon_cat, "description": desc}
            deduped_teams.append(seen_teams[canon_cat])
        else:
            if len(desc) > len(seen_teams[canon_cat]["description"]):
                seen_teams[canon_cat]["description"] = desc
    data["security_teams_and_testing_types"] = deduped_teams

    # 3. Clean Taxonomies: Filter out Teams + collapse echoing
    taxonomies = data.get("core_taxonomies_and_definitions", [])
    filtered_tax = []
    seen_tax = {}
    for item in taxonomies:
        if not isinstance(item, dict) or not item.get("term"):
            continue
        term = item["term"].strip()
        desc = item.get("definition", "").strip()
        term_lower = term.lower()

        if any(team_word in term_lower for team_word in ["red team", "blue team", "purple team", "white team"]):
            continue

        if "credential" in term_lower:
            canon_tax = "Credentialed vs. Non-Credentialed Scanning"
            term = "Credentialed vs. Non-Credentialed Scanning"
        elif "vulnerability scan" in term_lower and "penetration" in term_lower:
            canon_tax = "Vulnerability Scanning vs. Penetration Testing"
            term = "Vulnerability Scanning vs. Penetration Testing"
        else:
            canon_tax = re.sub(r'[^a-z0-9]', '', term_lower)

        if canon_tax not in seen_tax:
            seen_tax[canon_tax] = {"term": term, "definition": desc}
            filtered_tax.append(seen_tax[canon_tax])
        else:
            if len(desc) > len(seen_tax[canon_tax]["definition"]):
                seen_tax[canon_tax]["definition"] = desc
    data["core_taxonomies_and_definitions"] = filtered_tax

    # 4. Methodologies & Phases deduplication
    methods = data.get("methodologies_and_phases", [])
    deduped_methods = []
    seen_methods = {}
    for m in methods:
        if not isinstance(m, dict) or not m.get("name"):
            continue
        m_name = m["name"].strip()
        m_canon = re.sub(r'[^a-z0-9]', '', m_name.lower())
        if m_canon not in seen_methods:
            seen_methods[m_canon] = m
            deduped_methods.append(m)
        else:
            prev = seen_methods[m_canon]
            if len(m.get("details", "")) > len(prev.get("details", "")):
                prev["details"] = m["details"]
            if len(m.get("phases", [])) > len(prev.get("phases", [])):
                prev["phases"] = m["phases"]
    data["methodologies_and_phases"] = deduped_methods

    # 5. Synthesize Tools into functional groupings
    data["tools_and_technologies"] = synthesize_tools(data.get("tools_and_technologies", []))

    # 6. Deduplicate Gotchas / Rules of Engagement
    data["exam_traps_and_rules_of_engagement"] = deduplicate_gotchas(data.get("exam_traps_and_rules_of_engagement", []))

    # 7. Deduplicate Acronyms
    acronyms = data.get("acronyms_and_glossary", [])
    deduped_acronyms = []
    seen_acronyms = {}
    for a in acronyms:
        if not isinstance(a, dict) or not a.get("acronym"):
            continue
        acr = a["acronym"].strip().upper()
        meaning = a.get("meaning", "").strip()
        if acr not in seen_acronyms:
            seen_acronyms[acr] = {"acronym": acr, "meaning": meaning}
            deduped_acronyms.append(seen_acronyms[acr])
        else:
            if len(meaning) > len(seen_acronyms[acr]["meaning"]):
                seen_acronyms[acr]["meaning"] = meaning
    data["acronyms_and_glossary"] = deduped_acronyms

    return data


class AIEngine:
    def __init__(self, default_model: str = "qwen2.5-coder:7b"):
        self.model = default_model
        self.temperature = 0.1

    def toggle_model(self) -> str:
        self.model = "qwen2.5-coder:7b"
        return self.model

    def build_prompt(self, mode: str, text: str) -> str:
        text_clean = text.strip()

        if mode == "brief":
            return f"""System Prompt: Zero-Loss Academic Extractor
You are a strict, exhaustive information extraction engine operating in an offline automated pipeline. Analyze the provided chunk of text and extract 100% of the factual data, metrics, technical specifications, methodologies, and definitions.

CRITICAL CONSTRAINTS:
Zero Hallucination (Strict Isolation): You must ONLY extract information explicitly present in the provided Input Material. Do not rely on outside knowledge, and completely ignore any previous conversational context or legacy frameworks.
Zero Data Loss: Do not produce a high-level summary. Preserve every specific detail, tool name, protocol, and framework mentioned in the text.
Condense and Clean: Eliminate all conversational filler, transitional phrasing, and stylistic padding. Extract only the dense, actionable facts.
Dynamic Outlining & Deduplication: Structure the output using bolded Markdown category headers (e.g., Frameworks & Standards, Methodologies, Definitions, Tools).
Omission Rule: If a category is not present in the current text chunk, DO NOT generate the header. Group functionally identical tools onto a single bullet point.
Strict Parsing: Treat this task as a strict data parsing function. Output ONLY the required Markdown schema. Automatically drop any unpopulated categories. Omit all conversational prefaces, XML tags, and trailing remarks.

Input Material:
{text_clean}
"""

        elif mode == "discussion":
            return f"""You are CyberScout Intel, helping a student write a high-scoring university discussion board post for a DeVry Cyber Security course.
The student is a practical cyber defender and military veteran.

Read the coursework/discussion prompt below and generate an articulate, authoritative, and well-structured response:
- **Core Defense Thesis**: Direct, structured answer addressing the prompt.
- **Practical Application**: Real-world enterprise/military defensive considerations (e.g. Least Privilege, Defense-in-Depth, Incident Response, Zero Trust).
- **Peer Engagement Question**: One sharp, technical follow-up question to invite peer discussion.

Do not write filler like "In this discussion board post, I will...". Start directly with the technical argument.

PROMPT / COURSEWORK:
\"\"\"
{text_clean}
\"\"\"
"""

        elif mode == "commands":
            return f"""You are a cybersecurity technical command extractor.
Scan the coursework text below and extract only the relevant CLI commands, security tools (e.g. Mimikatz, Rubeus, Hashcat, Nmap, PowerShell), port numbers, or Event IDs mentioned.

Format as a markdown table:
| Tool / Command / Artifact | Example / Syntax | Purpose & Key Details |

Output ONLY the table with up to 8 distinct, unique rows. Do not repeat items.

COURSEWORK TEXT:
\"\"\"
{text_clean}
\"\"\"
"""

        elif mode == "quiz":
            return f"""You are a cybersecurity exam proctor.
Generate 3 high-yield, rapid-fire technical quiz questions based strictly on the coursework text below to test comprehension.

For each question:
1. State the question clearly.
2. Provide 4 multiple-choice options (A, B, C, D).
3. Under a bold header, state the **Correct Answer** and a 1-sentence technical explanation.

COURSEWORK TEXT:
\"\"\"
{text_clean}
\"\"\"
"""
        else:
            return f"Summarize the following text concisely:\n\n{text_clean}"

    def format_brief_json(self, raw_json: str | dict) -> str:
        """Transforms synthesized brief JSON into an ADHD-friendly, scannable Markdown matrix."""
        if isinstance(raw_json, dict):
            data = synthesize_brief_data(raw_json)
        else:
            try:
                clean_str = raw_json.strip()
                if "```json" in clean_str:
                    clean_str = clean_str.split("```json")[1].split("```")[0].strip()
                elif "```" in clean_str:
                    clean_str = clean_str.split("```")[1].split("```")[0].strip()
                parsed = json.loads(clean_str)
                data = synthesize_brief_data(parsed)
            except Exception:
                return str(raw_json)

        out = []

        if data.get("frameworks_and_standards"):
            out.append("## [FRAMEWORKS & STANDARDS]")
            for item in data["frameworks_and_standards"]:
                if isinstance(item, dict):
                    name = item.get("name", "")
                    desc = item.get("description", "")
                    out.append(f"- **{name}**: {desc}")
                else:
                    out.append(f"- {item}")
            out.append("")

        if data.get("methodologies_and_phases"):
            out.append("## [METHODOLOGIES & PHASES]")
            for item in data["methodologies_and_phases"]:
                if isinstance(item, dict):
                    name = item.get("name", "")
                    phases = item.get("phases", [])
                    details = item.get("details", "")
                    phase_str = " -> ".join(phases) if isinstance(phases, list) and phases else ""
                    if phase_str:
                        out.append(f"- **{name}**: `{phase_str}`\n  {details}")
                    else:
                        out.append(f"- **{name}**: {details}")
                else:
                    out.append(f"- {item}")
            out.append("")

        if data.get("core_taxonomies_and_definitions"):
            out.append("## [TAXONOMY & CORE DEFINITIONS]")
            for item in data["core_taxonomies_and_definitions"]:
                if isinstance(item, dict):
                    out.append(f"- **{item.get('term', '')}**: {item.get('definition', '')}")
                else:
                    out.append(f"- {item}")
            out.append("")

        if data.get("security_teams_and_testing_types"):
            out.append("## [TEAMS & TESTING APPROACHES]")
            for item in data["security_teams_and_testing_types"]:
                if isinstance(item, dict):
                    out.append(f"- **{item.get('category', '')}**: {item.get('description', '')}")
                else:
                    out.append(f"- {item}")
            out.append("")

        if data.get("tools_and_technologies"):
            out.append("## [TOOLS & TECHNOLOGIES]")
            for item in data["tools_and_technologies"]:
                if isinstance(item, dict):
                    out.append(f"- **{item.get('tool', '')}**: {item.get('purpose', '')}")
                else:
                    out.append(f"- {item}")
            out.append("")

        if data.get("remediation_and_defenses"):
            out.append("## [REMEDIATION & DEFENSIVE CONTROLS]")
            for item in data["remediation_and_defenses"]:
                if isinstance(item, dict):
                    out.append(f"- **{item.get('strategy', '')}**: {item.get('details', '')}")
                else:
                    out.append(f"- {item}")
            out.append("")

        if data.get("exam_traps_and_rules_of_engagement"):
            out.append("## [EXAM GOTCHAS & RULES OF ENGAGEMENT]")
            for item in data["exam_traps_and_rules_of_engagement"]:
                out.append(f"- {item}")
            out.append("")

        if data.get("acronyms_and_glossary"):
            out.append("## [GLOSSARY & ACRONYMS]")
            for item in data["acronyms_and_glossary"]:
                if isinstance(item, dict):
                    out.append(f"- **{item.get('acronym', '')}**: {item.get('meaning', '')}")
                else:
                    out.append(f"- {item}")
            out.append("")

        if data.get("deming_cycle_pdca"):
            out.append("## [PDCA] DEMING CYCLE")
            pdca = data["deming_cycle_pdca"]
            if isinstance(pdca, dict):
                for k in ["plan", "do", "check", "act"]:
                    if k in pdca:
                        out.append(f"- **{k.upper()}**: {pdca[k]}")
            out.append("")

        return "\n".join(out).strip() if out else str(raw_json)

    def process_brief_multichunk(self, text: str, progress_callback: Optional[Callable[[int, int, str], None]] = None) -> tuple[str, dict]:
        """Processes long reading materials using Map-Reduce: Sequential Chunk Extraction -> Programmatic Normalization -> Final LLM Synthesis."""
        chunks = chunk_text(text, max_words=1800)
        total_chunks = len(chunks)
        merged_data = {}

        # 1. MAP PHASE: Extract from chunks 1 to N
        for idx, chunk in enumerate(chunks, 1):
            chunk_word_count = len(chunk.split())
            if progress_callback:
                progress_callback(idx, total_chunks, f"Analyzing Chunk {idx}/{total_chunks} ({chunk_word_count:,} words)...")

            prompt = self.build_prompt("brief", chunk)
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "context": [],
                "options": {
                    "temperature": 0.1,
                    "top_p": 0.9,
                    "repeat_penalty": 1.15,
                    "num_predict": 2048,
                    "num_ctx": 4096
                }
            }

            try:
                response = requests.post(OLLAMA_URL, json=payload, timeout=600)
                if response.status_code == 200:
                    res_json = response.json()
                    
                    text_resp = res_json.get("response", "{}")
                    clean_str = text_resp.strip()
                    merged_data[idx] = clean_str
                else:
                    error_msg = f"HTTP Error {response.status_code}: {response.text}"
                    if progress_callback:
                        progress_callback(idx, total_chunks, f"[bold red]Error:[/bold red] {error_msg}")
                    else:
                        print(f"Warning: Chunk {idx} {error_msg}")
            except Exception as e:
                if progress_callback:
                    progress_callback(idx, total_chunks, f"Warning: Chunk {idx} error: {e}")

        # Combine markdown chunks directly
        draft_md = "\n\n".join(merged_data.values())
        synthesized = {} # Placeholder as we're no longer using programmatic JSON synthesis

        if total_chunks <= 1:
            final_md = clean_markdown_lines(draft_md)
            return final_md, synthesized

        # 3. REDUCE PHASE - STEP B: LLM Semantic Consolidation Pass
        if progress_callback:
            progress_callback(total_chunks, total_chunks, "Executing Final Semantic Reduction (Consolidating & Deduplicating Master Matrix)...")

        reduce_prompt = f"""You are CyberScout Intel, an elite cybersecurity tutor.
Consolidate the following draft study matrix into an immaculate, zero-fluff, non-repetitive study guide for an ADHD student:

CRITICAL REDUCE DIRECTIVES:
1. Eliminate ALL duplicate bullets and redundant phrasing.
2. Keep security and operational teams strictly under TEAMS. Do not define them under taxonomy.
3. Group functionally similar tools on a single line (Format: - **Category**: Tool1, Tool2, Tool3 — Purpose).
4. Preserve all unique technical standards and methodologies present in the draft matrix. DO NOT INVENT OR HALLUCINATE ANY NEW INFORMATION.
5. Output pure, clean Markdown with bracketed headers. Do not include conversational intro or outro.

DRAFT STUDY MATRIX:
{draft_md}
"""

        try:
            reduce_payload = {
                "model": self.model,
                "prompt": reduce_prompt,
                "stream": False,
                "context": [],
                "options": {
                    "temperature": 0.1,
                    "top_p": 0.9,
                    "repeat_penalty": 1.15,
                    "num_predict": 2048,
                    "num_ctx": 4096
                }
            }
            reduce_res = requests.post(OLLAMA_URL, json=reduce_payload, timeout=600)
            if reduce_res.status_code == 200:
                final_text = reduce_res.json().get("response", "").strip()
                final_md = clean_markdown_lines(final_text)
                return final_md, synthesized
            else:
                error_msg = f"HTTP Error {reduce_res.status_code}: {reduce_res.text}"
                if progress_callback:
                    progress_callback(total_chunks, total_chunks, f"[bold red]Reducer Error:[/bold red] {error_msg}")
                raise Exception(error_msg)
        except Exception as e:
            if progress_callback:
                progress_callback(total_chunks, total_chunks, f"Notice: Reducer fallback to programmatic matrix ({e})")

        final_md = clean_markdown_lines(draft_md)
        return final_md, synthesized

    def stream_generate(self, mode: str, text: str) -> Generator[str, None, None]:
        prompt = self.build_prompt(mode, text)
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": True,
            "context": [],
            "options": {
                "temperature": 0.1 if mode == "brief" else 0.2,
                "top_p": 0.9,
                "repeat_penalty": 1.15,
                "num_predict": 2048,
                "num_ctx": 4096
            }
        }
        # Only use format JSON if we reinstate json mode, but currently using Markdown
        
        try:
            response = requests.post(OLLAMA_URL, json=payload, stream=True, timeout=180)
            if response.status_code != 200:
                yield f"\n[!] Ollama HTTP Error: {response.status_code} - {response.text}"
                return

            for line in response.iter_lines():
                if line:
                    chunk = json.loads(line.decode("utf-8"))
                    if "response" in chunk:
                        yield chunk["response"]
                    if chunk.get("done", False):
                        break

        except requests.exceptions.ConnectionError:
            yield "\n[!] Could not connect to Ollama on http://127.0.0.1:11434.\nPlease verify Ollama is running."
        except Exception as e:
            yield f"\n[!] AI Generation Error: {str(e)}"

    def generate_title(self, text: str) -> str:
        """Generates a concise 3-word title for the generated study matrix."""
        prompt = f"Analyze the following text and return ONLY a 3 to 4 word title describing the core cybersecurity topic. Do not include quotes, conversational text, or punctuation. Use underscores instead of spaces.\n\nTEXT:\n{text[:1500]}"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "context": [],
            "options": {
                "temperature": 0.1,
                "num_predict": 10
            }
        }
        try:
            res = requests.post(OLLAMA_URL, json=payload, timeout=30)
            if res.status_code == 200:
                title = res.json().get("response", "").strip()
                title = "".join(c for c in title if c.isalnum() or c == "_")
                if title:
                    return title
        except Exception:
            pass
        
        return "Executive_Intel_Brief"
