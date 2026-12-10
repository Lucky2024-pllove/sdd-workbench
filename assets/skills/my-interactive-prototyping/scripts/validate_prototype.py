#!/usr/bin/env python3
"""Validate generated HTML prototypes against my-interactive-prototyping rules.

The validator is intentionally dependency-free and conservative. It reports
machine-detectable violations and leaves semantic workflow review to humans.
"""

from __future__ import annotations

import argparse
import colorsys
import json
import re
import sys
from dataclasses import asdict, dataclass
from html.parser import HTMLParser
from pathlib import Path

CSS_RULE_RE = re.compile(r"([^{}]+)\{([^{}]*)\}", re.DOTALL)
DECLARATION_RE = re.compile(r"([\w-]+)\s*:\s*([^;{}]+)")
HEX_RE = re.compile(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})(?![0-9a-fA-F])")
PLACEHOLDER_RE = re.compile(r"lorem\s+ipsum|\bTODO\b|\bXXX\b|待补充|占位文案", re.IGNORECASE)
BROAD_SELECTOR_RE = re.compile(r"(^|[\s,>+~])(html|body|main|nav)([\s.#:[>,+~]|$)|\.(app|page|shell|layout|card)([\s.#:[>,+~]|$)", re.IGNORECASE)


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    message: str


class PrototypeHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.buttons: list[dict[str, str]] = []
        self.inputs = 0
        self.labels = 0
        self.links_with_hash = 0
        self.has_viewport = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {key.lower(): value or "" for key, value in attrs}
        tag = tag.lower()
        if tag == "button":
            self.buttons.append(attributes)
        elif tag in {"input", "select", "textarea"}:
            self.inputs += 1
        elif tag == "label":
            self.labels += 1
        elif tag == "a" and attributes.get("href", "").strip() == "#":
            self.links_with_hash += 1
        elif tag == "meta" and attributes.get("name", "").lower() == "viewport":
            self.has_viewport = True


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate an interactive HTML prototype")
    parser.add_argument("prototype", type=Path, help="HTML prototype to validate")
    parser.add_argument("--fidelity", choices=("L1", "L2", "L3"), default="L2")
    parser.add_argument(
        "--targets",
        default="desktop",
        help="Comma-separated in-scope devices: desktop,tablet,mobile",
    )
    parser.add_argument("--strict", action="store_true", help="Treat warnings as failures")
    parser.add_argument("--json", action="store_true", dest="json_output")
    return parser.parse_args()


def normalize_hex(raw: str) -> tuple[int, int, int]:
    value = raw.lstrip("#")
    if len(value) == 3:
        value = "".join(character * 2 for character in value)
    return tuple(int(value[index:index + 2], 16) for index in (0, 2, 4))


def is_saturated_blue_or_purple(raw: str) -> bool:
    red, green, blue = normalize_hex(raw)
    hue, lightness, saturation = colorsys.rgb_to_hls(red / 255, green / 255, blue / 255)
    hue_degrees = hue * 360
    return 195 <= hue_degrees <= 315 and saturation >= 0.35 and 0.08 <= lightness <= 0.92


def add(findings: list[Finding], severity: str, code: str, message: str) -> None:
    finding = Finding(severity, code, message)
    if finding not in findings:
        findings.append(finding)


def validate_css(text: str, findings: list[Finding]) -> None:
    if re.search(r"\bborder-left(?:-[\w-]+)?\s*:", text, re.IGNORECASE):
        add(findings, "error", "BORDER_LEFT", "Do not use border-left declarations for layout or emphasis.")

    for selector, body in CSS_RULE_RE.findall(text):
        if re.search(r"(?:linear|radial|conic)-gradient\s*\(", body, re.IGNORECASE):
            severity = "error" if BROAD_SELECTOR_RE.search(selector) else "warning"
            add(findings, severity, "GRADIENT", f"Review gradient background in selector: {selector.strip()[:80]}")

        for property_name, value in DECLARATION_RE.findall(body):
            property_lower = property_name.lower()
            value_lower = value.lower()
            if property_lower == "border-radius":
                allowed = re.fullmatch(r"(?:0|3px|50%|inherit|initial|unset|var\([^)]*\))", value_lower.strip())
                if not allowed:
                    add(findings, "warning", "RADIUS", f"Non-standard border radius '{value.strip()}'; standard surfaces use 3px.")

            named_color = re.search(r"\b(?:blue|purple|violet|indigo)\b", value_lower)
            saturated_hex = any(is_saturated_blue_or_purple(f"#{match}") for match in HEX_RE.findall(value))
            if named_color or saturated_hex:
                dominant_property = property_lower.startswith("background") or any(
                    token in property_lower for token in ("primary", "surface", "card", "navigation", "nav-bg")
                )
                severity = "error" if dominant_property else "warning"
                add(findings, severity, "BLUE_PURPLE", f"Review blue/purple color in '{property_name}: {value.strip()}'.")


def validate_structure(text: str, fidelity: str, targets: set[str], findings: list[Finding]) -> None:
    parser = PrototypeHTMLParser()
    parser.feed(text)
    lower = text.lower()

    invalid_targets = targets - {"desktop", "tablet", "mobile"}
    if invalid_targets:
        add(findings, "error", "TARGET", f"Unknown target devices: {', '.join(sorted(invalid_targets))}")

    if {"tablet", "mobile"} & targets and not parser.has_viewport:
        add(findings, "error", "VIEWPORT", "Tablet/mobile scope requires a viewport meta tag.")
    if {"tablet", "mobile"} & targets and "@media" not in lower:
        add(findings, "warning", "RESPONSIVE", "Tablet/mobile scope has no detectable responsive media rule.")

    has_theme_tokens = "data-theme" in lower or "prefers-color-scheme" in lower
    has_light_and_dark = "light" in lower and "dark" in lower
    if fidelity == "L3" and not (has_theme_tokens and has_light_and_dark):
        add(findings, "error", "THEME", "L3 requires detectable light/dark theme behavior.")
    elif not (has_theme_tokens and has_light_and_dark):
        add(findings, "warning", "THEME", "No complete light/dark theme behavior was detected.")

    if fidelity == "L3" and ":focus-visible" not in lower:
        add(findings, "warning", "FOCUS", "L3 should provide a visible :focus-visible style.")
    if fidelity == "L3" and parser.inputs and parser.labels < parser.inputs:
        add(findings, "warning", "LABELS", "Some form controls may lack explicit labels.")

    if PLACEHOLDER_RE.search(text):
        add(findings, "warning", "PLACEHOLDER", "Meaningless placeholder content was detected.")

    event_markers = ("addeventlistener", "onclick=", "onchange=", "onsubmit=", "data-action", "queryselector")
    if fidelity in {"L2", "L3"} and parser.buttons and not any(marker in lower for marker in event_markers):
        add(findings, "error", "INERT_BUTTONS", "Buttons exist but no interaction binding marker was detected.")

    for index, button in enumerate(parser.buttons, start=1):
        has_hook = any(key in button for key in ("id", "class", "onclick", "data-action"))
        is_submit = button.get("type", "").lower() == "submit"
        if not has_hook and not is_submit:
            add(findings, "warning", "BUTTON_HOOK", f"Button {index} has no detectable interaction hook.")

    if parser.links_with_hash:
        add(findings, "warning", "HASH_LINK", f"Found {parser.links_with_hash} link(s) with href='#'; verify they are not inert.")

    if fidelity == "L3" and len(set(re.findall(r"--[\w-]+\s*:", text))) < 4:
        add(findings, "warning", "TOKENS", "L3 should expose a coherent set of CSS design tokens.")


def extract_css(text: str) -> str:
    blocks = re.findall(r"<style\b[^>]*>(.*?)</style>", text, re.IGNORECASE | re.DOTALL)
    inline_styles = re.findall(r"\bstyle\s*=\s*(['\"])(.*?)\1", text, re.IGNORECASE | re.DOTALL)
    blocks.extend(f"[inline-style] {{{body}}}" for _, body in inline_styles)
    return "\n".join(blocks)


def main() -> int:
    args = parse_args()
    path = args.prototype.resolve()
    if not path.is_file():
        print(f"Prototype not found: {path}", file=sys.stderr)
        return 2
    if path.suffix.lower() not in {".html", ".htm"}:
        print(f"Prototype must be HTML: {path}", file=sys.stderr)
        return 2

    text = path.read_text(encoding="utf-8")
    targets = {target.strip().lower() for target in args.targets.split(",") if target.strip()}
    findings: list[Finding] = []
    validate_css(extract_css(text), findings)
    validate_structure(text, args.fidelity, targets, findings)

    errors = sum(finding.severity == "error" for finding in findings)
    warnings = sum(finding.severity == "warning" for finding in findings)
    passed = errors == 0 and (not args.strict or warnings == 0)
    result = {
        "prototype": str(path),
        "fidelity": args.fidelity,
        "targets": sorted(targets),
        "strict": args.strict,
        "passed": passed,
        "errors": errors,
        "warnings": warnings,
        "findings": [asdict(finding) for finding in findings],
    }

    if args.json_output:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        status = "PASS" if passed else "FAIL"
        print(f"{status}: {path.name} ({errors} error(s), {warnings} warning(s))")
        for finding in findings:
            print(f"[{finding.severity.upper()}] {finding.code}: {finding.message}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
