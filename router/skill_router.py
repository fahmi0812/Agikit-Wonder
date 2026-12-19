#!/usr/bin/env python3
"""
Portable Skill Router (skill_router.py)
Scans plugins/*/skills/*/SKILL.md or flat SKILL.md files, parses frontmatter, applies Layer-0 domain/keyword boost + BM25 ranking.
"""

import os
import sys
import re
import math
import argparse
from pathlib import Path
from collections import Counter, defaultdict

DOMAIN_ALIASES = {
    "lumi-motion-3d": ["blender", "3d", "rigging", "remotion", "gsap", "video", "ffmpeg", "animation", "motion", "render", "3dviz", "scrollcraft", "motionmaxxing", "shotcraft"],
    "lumi-gamedev-godot": ["godot", "gdscript", "game", "csharp", "nav", "shader", "xr", "physics", "gamedev", "gdunit", "openxr"],
    "lumi-cad-sipil": ["cad", "dxf", "step", "sipil", "solidcraft", "dfm", "building", "parametric", "build123d", "cnc"],
    "lumi-fullstack-rust": ["rust", "owasp", "security", "archify", "diagram", "stack", "fast", "blast", "architecture"],
    "agikit-loopdesign": ["design", "ui", "css", "taste", "astryx", "ibelick", "loopdesign", "tailwind", "impeccable", "figcraft"],
    "lumi-office-kuliah": ["humanizer", "skripsi", "makalah", "docx", "pdf", "pptx", "drawio", "thesis", "laporan", "course", "eyd", "kbbi", "sinta", "typst"],
    "lumi-stealth-browser": ["browser", "stealth", "cloak", "cookie", "crawl", "cloakbrowser"],
    "lumitome": ["lumitome", "orchestrator", "workflow", "review", "codemem", "fastsh"],
    "chrome-devtools-plugin": ["devtools", "debug", "lcp", "performance", "a11y", "memory"],
    "modern-web-guidance-plugin": ["web", "html", "accessibility", "modern"],
}

STOPWORDS = {"dan", "yang", "untuk", "di", "ke", "dari", "dengan", "buat", "bikin", "the", "and", "for", "with", "to", "in", "of", "a", "an", "is", "are"}

def parse_frontmatter(content):
    text = content.lstrip("\ufeff")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, content
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return {}, content

    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :])
    meta = {}
    idx = 0
    while idx < len(fm_lines):
        line = fm_lines[idx]
        if not line.strip() or line.lstrip().startswith("#"):
            idx += 1
            continue
        m = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", line)
        if not m:
            idx += 1
            continue
        key = m.group(1).strip().lower()
        val_raw = m.group(2).strip()
        if re.match(r"^[|>][+-]?\d*$", val_raw) or val_raw == "":
            block_lines = []
            j = idx + 1
            while j < len(fm_lines):
                nxt = fm_lines[j]
                if not nxt.strip():
                    block_lines.append("")
                    j += 1
                    continue
                if nxt[0] in (" ", "\t"):
                    block_lines.append(nxt.strip())
                    j += 1
                else:
                    break
            meta[key] = " ".join(part for part in block_lines if part).strip()
            idx = j
        else:
            if len(val_raw) >= 2 and (
                (val_raw[0] == '"' and val_raw[-1] == '"') or (val_raw[0] == "'" and val_raw[-1] == "'")
            ):
                val_raw = val_raw[1:-1]
            meta[key] = val_raw.strip()
            idx += 1
    return meta, body

def _read_frontmatter_meta(path: Path, max_lines: int = 512) -> dict:
    fm_lines = []
    with open(path, "r", encoding="utf-8-sig", errors="ignore") as fh:
        first = fh.readline()
        if not first or first.strip() != "---":
            return {}
        fm_lines.append(first)
        for _ in range(max_lines):
            line = fh.readline()
            if not line:
                return {}
            fm_lines.append(line)
            if line.strip() == "---":
                meta, _ = parse_frontmatter("".join(fm_lines))
                return meta
    return {}


_NEGATION_TAIL_RE = re.compile(
    r"(?i)\b(?:not for|do not use for|don't use for|bukan untuk|jangan untuk)\b.*"
)


def _strip_negation_tail(text: str) -> str:
    return _NEGATION_TAIL_RE.sub("", text or "").strip()


def tokenize(text):
    tokens = re.findall(r'\b[a-zA-Z0-9_-]{2,}\b', text.lower())
    return [t for t in tokens if t not in STOPWORDS]

class SkillRouter:
    def __init__(self, skills_dir=None):
        if skills_dir:
            self.skills_dir = Path(skills_dir)
        else:
            default_plugins = Path(__file__).resolve().parent.parent / "plugins"
            if default_plugins.is_dir():
                self.skills_dir = default_plugins
            else:
                self.skills_dir = Path(__file__).resolve().parent
        self.skills = []
        self._load_skills()

    def _load_skills(self):
        if not self.skills_dir.exists():
            return
        paths = list(self.skills_dir.glob("*/skills/*/SKILL.md"))
        if not paths:
            paths = list(self.skills_dir.glob("*/SKILL.md"))
        if not paths:
            paths = list(self.skills_dir.glob("**/SKILL.md"))
        cwd_resolved = Path.cwd().resolve()
        raw_skills = []
        for path in paths:
            try:
                meta = _read_frontmatter_meta(path)
                name = meta.get("name") or path.parent.name
                desc = meta.get("description") or ""
                
                parts = path.parts
                domain = "general"
                for i, p in enumerate(parts):
                    if p == "plugins" and i + 1 < len(parts):
                        domain = parts[i + 1]
                        break
                    elif p == "skills" and i > 0:
                        domain = parts[i - 1]
                        break
                
                index_desc = _strip_negation_tail(desc)
                if domain == "general":
                    name_desc_tokens = set(tokenize(name + " " + index_desc))
                    for dom, aliases in DOMAIN_ALIASES.items():
                        if any(alias in name_desc_tokens for alias in aliases):
                            domain = dom
                            break

                try:
                    rel_path = str(path.resolve().relative_to(cwd_resolved))
                except Exception:
                    rel_path = str(path)

                raw_skills.append({
                    "name": name,
                    "description": desc,
                    "domain": domain,
                    "path": rel_path,
                    "tokens": tokenize(name + " " + index_desc + " " + domain),
                    "_name_tokens": tokenize(name),
                    "_domain_tokens": tokenize(domain),
                    "_desc_tokens": tokenize(index_desc),
                    "_depth": len(path.parts)
                })
            except Exception as e:
                pass

        # Deduplicate skills by name, keeping shortest path / depth
        seen_names = {}
        for s in sorted(raw_skills, key=lambda x: x["_depth"]):
            name = s["name"]
            if name not in seen_names:
                seen_names[name] = s

        self.skills = list(seen_names.values())

        self.doc_count = len(self.skills)
        if self.doc_count > 0:
            self.avg_dl = sum(len(s["tokens"]) for s in self.skills) / self.doc_count
        else:
            self.avg_dl = 1.0

        self.df = Counter()
        for s in self.skills:
            for term in set(s["tokens"]):
                self.df[term] += 1

    def search(self, query, top=5):
        q_tokens = tokenize(query)
        if not q_tokens or not self.skills:
            return [
                {
                    "name": s["name"],
                    "description": s["description"],
                    "domain": s["domain"],
                    "path": s["path"],
                    "score": 0.0,
                }
                for s in self.skills[:top]
            ]

        scores = defaultdict(float)
        k1 = 1.2
        b = 0.75

        boosted_domains = set()
        for qt in q_tokens:
            for dom, aliases in DOMAIN_ALIASES.items():
                if qt in aliases or qt == dom:
                    boosted_domains.add(dom)

        q_idf = {}
        for qt in set(q_tokens):
            df_qt = self.df[qt]
            if df_qt > 0:
                q_idf[qt] = math.log((self.doc_count - df_qt + 0.5) / (df_qt + 0.5) + 1.0)

        for idx, s in enumerate(self.skills):
            score = 0.0
            dl = len(s["tokens"])

            if s["domain"] in boosted_domains:
                score += 15.0

            s_name_lower = s["name"].lower()
            s_name_parts = s_name_lower.split("-")
            for qt in q_tokens:
                if qt == s_name_lower or qt in s_name_parts:
                    score += 10.0
                    break

            name_tokens = s["_name_tokens"]
            domain_tokens = s["_domain_tokens"]
            desc_tokens = s["_desc_tokens"]

            for qt in q_tokens:
                idf = q_idf.get(qt)
                if idf is None:
                    continue
                
                tf_name = name_tokens.count(qt) * 6.0
                tf_domain = domain_tokens.count(qt) * 3.0
                tf_desc = desc_tokens.count(qt) * 1.0
                tf = tf_name + tf_domain + tf_desc

                if tf > 0:
                    num = tf * (k1 + 1.0)
                    den = tf + k1 * (1.0 - b + b * (dl / self.avg_dl))
                    score += idf * (num / den)

            scores[idx] = score

        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        results = []
        for idx, sc in ranked[:top]:
            if sc > 0 or len(results) < top:
                orig = self.skills[idx]
                item = {
                    "name": orig["name"],
                    "description": orig["description"],
                    "domain": orig["domain"],
                    "path": orig["path"],
                    "score": round(sc, 4)
                }
                results.append(item)
        return results

    def generate_catalog(self):
        catalog = ["# Portable Skill Catalog\n", "Generated by `skill_router.py --gen-catalog`\n", "| Plugin / Domain | Skill Name | Description | Path |", "|---|---|---|---|"]
        for s in sorted(self.skills, key=lambda x: (x["domain"], x["name"])):
            catalog.append(f"| `{s['domain']}` | **{s['name']}** | {s['description'][:100]} | `{s['path']}` |")
        return "\n".join(catalog)

def main():
    parser = argparse.ArgumentParser(description="Portable Skill Router")
    parser.add_argument("query", nargs="?", help="Task summary or query")
    parser.add_argument("--top", type=int, default=5, help="Top N results")
    parser.add_argument("--format", choices=["text", "json"], default="text", help="Output format")
    parser.add_argument("--skills-dir", help="Custom skills directory")
    parser.add_argument("--gen-catalog", action="store_true", help="Generate catalog markdown")
    parser.add_argument("--self-test", action="store_true", help="Run self-test queries")
    args = parser.parse_args()

    router = SkillRouter(args.skills_dir)

    if args.gen_catalog:
        cat = router.generate_catalog()
        print(cat)
        return

    if args.self_test:
        golden_cases = [
            ("rapikan bahasa indonesia teks ai humanizer", "humanizer-id"),
            ("rewrite ai sounding english prose dashes triads", "humanizer-en"),
            ("skripsi bahasa indonesia eyd typst kampus", "laporan-generator"),
            ("build professional landing page anti slop taste", "taste-skill"),
            ("ui animation easing popover origin tooltip polish", "emil-design-eng"),
            ("architecture workflow sequence diagram html svg", "archify"),
            ("owasp security audit authentication vulnerability", "owasp-security"),
            ("build123d parametric cad step stl model", "cad"),
            ("buat game godot 2d tilemap camera2d", "godot-2d"),
            ("godot gdunit testing debug profiler", "godot-testing-debug"),
            ("blender 3d modeling rigging pbr animation", "blender-pro"),
            ("stealth browser cloakbrowser anti bot automation", "stealth-browser"),
            ("aktifkan mode lumitome-high reviewer spec standards", "lumitome-high"),
        ]
        failures = []
        for q, expected in golden_cases:
            res = router.search(q, top=3)
            top_names = [item["name"] for item in res]
            if expected not in top_names:
                failures.append(f"query={q!r} expected={expected!r} got={top_names}")

        # Verify negation tail stripping prevents negative triggers from poisoning BM25
        import tempfile
        with tempfile.TemporaryDirectory(prefix="skill_router_neg_") as tmp_dir:
            tmp_root = Path(tmp_dir)
            s1 = tmp_root / "id-only"
            s2 = tmp_root / "en-only"
            s1.mkdir()
            s2.mkdir()
            (s1 / "SKILL.md").write_text(
                "---\nname: id-only\ndescription: Sunting naskah akademik Indonesia. Not for English prose.\n---\n",
                encoding="utf-8",
            )
            (s2 / "SKILL.md").write_text(
                "---\nname: en-only\ndescription: Edit English prose and essays.\n---\n",
                encoding="utf-8",
            )
            neg_router = SkillRouter(tmp_root)
            neg_skills = {s["name"]: s for s in neg_router.skills}
            if "english" in neg_skills["id-only"]["_desc_tokens"]:
                failures.append("negation tail not stripped from id-only _desc_tokens")
            neg_res = neg_router.search("english prose", top=2)
            if not neg_res or neg_res[0]["name"] != "en-only":
                failures.append(f"negation query ranked wrong top skill: {neg_res}")

        if not failures:
            print("SKILL_ROUTER_OK")
            sys.exit(0)
        else:
            for fail in failures:
                print(f"SKILL_ROUTER_FAIL: {fail}", file=sys.stderr)
            sys.exit(1)

    if not args.query and not args.gen_catalog:
        parser.print_help()
        sys.exit(1)

    results = router.search(args.query, top=args.top)

    if args.format == "json":
        import json
        print(json.dumps(results, indent=2))
    else:
        print(f"=== Routing Results for: '{args.query}' ===")
        for i, r in enumerate(results, 1):
            print(f"{i}. [{r['domain']}] {r['name']} (score: {r['score']})")
            print(f"   Desc: {r['description']}")
            print(f"   Path: {r['path']}\n")

if __name__ == "__main__":
    main()
