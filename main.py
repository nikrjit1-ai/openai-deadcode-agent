from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

from openai import OpenAI


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="OpenAI-only dead code analysis for Java projects."
    )
    parser.add_argument(
        "--repo-path",
        default="../demo-deadcode-service",
        help="Path to Java project to analyze.",
    )
    parser.add_argument(
        "--json-out",
        default="openai_deadcode_findings.json",
        help="Output JSON file path.",
    )
    parser.add_argument(
        "--report-out",
        default="openai_deadcode_report.md",
        help="Output markdown report path.",
    )
    return parser.parse_args()


def collect_java_files(repo_path: Path) -> list[Path]:
    files: list[Path] = []
    for path in repo_path.rglob("*.java"):
        if ".git" in path.parts or "target" in path.parts or ".idea" in path.parts:
            continue
        files.append(path)
    return sorted(files)


def build_code_payload(repo_path: Path, java_files: list[Path]) -> str:
    parts: list[str] = []
    for file in java_files:
        rel = file.relative_to(repo_path)
        try:
            code = file.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            code = file.read_text(encoding="latin-1")
        parts.append(f"### FILE: {rel}\n```java\n{code}\n```\n")
    return "\n".join(parts)


def ask_openai_for_deadcode(payload: str, model: str, api_key: str) -> dict[str, Any]:
    client = OpenAI(api_key=api_key)

    instruction = (
        "You are a senior Java static-analysis reviewer.\n"
        "Analyze the provided Java Spring Boot code and identify likely dead code.\n"
        "Output STRICT JSON only with this schema:\n"
        "{\n"
        '  "summary": string,\n'
        '  "findings": [\n'
        "    {\n"
        '      "file": string,\n'
        '      "line": number,\n'
        '      "symbol": string,\n'
        '      "issue_type": "unused_field"|"unused_method"|"unused_class"|"unused_local_variable"|"unreachable_code"|"other",\n'
        '      "confidence": "high"|"medium"|"low",\n'
        '      "reason": string,\n'
        '      "recommendation": "delete_now"|"verify_first"\n'
        "    }\n"
        "  ]\n"
        "}\n"
        "Important: respond with JSON only, no markdown fences, no explanations outside JSON."
    )

    response = client.responses.create(
        model=model,
        input=[
            {"role": "system", "content": instruction},
            {"role": "user", "content": payload},
        ],
        temperature=0.1,
    )

    raw_text = response.output_text.strip()
    try:
        return json.loads(raw_text)
    except json.JSONDecodeError:
        return {
            "summary": "Model returned non-JSON output.",
            "findings": [],
            "raw_output": raw_text,
        }


def build_markdown_report(result: dict[str, Any]) -> str:
    summary = str(result.get("summary", "No summary"))
    findings = result.get("findings", [])
    if not isinstance(findings, list):
        findings = []

    lines: list[str] = []
    lines.append("# OpenAI Dead Code Report")
    lines.append("")
    lines.append(f"## Summary")
    lines.append(summary)
    lines.append("")
    lines.append(f"## Findings ({len(findings)})")
    lines.append("")

    if not findings:
        lines.append("- No findings returned.")
        return "\n".join(lines)

    for item in findings:
        file = item.get("file", "unknown")
        line = item.get("line", "unknown")
        symbol = item.get("symbol", "unknown")
        issue_type = item.get("issue_type", "other")
        confidence = item.get("confidence", "low")
        reason = item.get("reason", "")
        recommendation = item.get("recommendation", "verify_first")

        lines.append(f"- `{file}`:{line} - `{issue_type}` - `{symbol}`")
        lines.append(f"  - confidence: `{confidence}`")
        lines.append(f"  - recommendation: `{recommendation}`")
        if reason:
            lines.append(f"  - reason: {reason}")
        lines.append("")

    return "\n".join(lines)


def main() -> None:
    args = parse_args()
    repo_path = Path(args.repo_path).resolve()
    if not repo_path.exists():
        raise FileNotFoundError(f"Repo path not found: {repo_path}")

    api_key = os.getenv("OPENAI_API_KEY")
    model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set.")

    java_files = collect_java_files(repo_path)
    if not java_files:
        raise RuntimeError(f"No Java files found under: {repo_path}")

    payload = build_code_payload(repo_path, java_files)
    result = ask_openai_for_deadcode(payload, model, api_key)

    json_out = Path(args.json_out).resolve()
    report_out = Path(args.report_out).resolve()
    json_out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    report_out.write_text(build_markdown_report(result), encoding="utf-8")

    findings_count = len(result.get("findings", [])) if isinstance(result.get("findings"), list) else 0
    print(f"Scanned project: {repo_path}")
    print(f"Java files sent to OpenAI: {len(java_files)}")
    print(f"Findings returned: {findings_count}")
    print(f"JSON output: {json_out}")
    print(f"Markdown report: {report_out}")


if __name__ == "__main__":
    main()
