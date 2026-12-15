"""Inspect a local HTML file for common form-label problems."""

from __future__ import annotations

import argparse
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

MAX_HTML_BYTES = 2_000_000
IGNORED_INPUT_TYPES = {"hidden", "submit", "reset", "button"}


class FormAuditor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: Counter[str] = Counter()
        self.id_lines: dict[str, int] = {}
        self.labels_for: list[tuple[str, int]] = []
        self.controls: list[dict[str, object]] = []
        self.buttons: list[dict[str, object]] = []
        self.label_depth = 0
        self._button_stack: list[dict[str, object]] = []

    def handle_starttag(
        self,
        tag: str,
        attrs: list[tuple[str, str | None]],
    ) -> None:
        tag = tag.lower()
        attributes = {key.lower(): value or "" for key, value in attrs}
        line = self.getpos()[0]
        element_id = attributes.get("id", "").strip()
        if element_id:
            self.ids[element_id] += 1
            self.id_lines.setdefault(element_id, line)

        if tag == "label":
            target = attributes.get("for", "").strip()
            if target:
                self.labels_for.append((target, line))
            self.label_depth += 1

        if tag in {"input", "select", "textarea"}:
            input_type = attributes.get("type", "text").strip().lower()
            if tag != "input" or input_type not in IGNORED_INPUT_TYPES:
                self.controls.append(
                    {
                        "tag": tag,
                        "type": input_type,
                        "id": element_id,
                        "line": line,
                        "inside_label": self.label_depth > 0,
                        "aria_label": attributes.get("aria-label", "").strip(),
                        "aria_labelledby": attributes.get(
                            "aria-labelledby", ""
                        ).split(),
                        "alt": attributes.get("alt", "").strip(),
                    }
                )

        if tag == "button":
            self._button_stack.append(
                {
                    "line": line,
                    "aria_label": attributes.get("aria-label", "").strip(),
                    "aria_labelledby": attributes.get(
                        "aria-labelledby", ""
                    ).split(),
                    "text": [],
                }
            )

        if tag == "input" and attributes.get("type", "").lower() in {
            "button",
            "reset",
            "submit",
        }:
            input_type = attributes.get("type", "").lower()
            self.buttons.append(
                {
                    "line": line,
                    "aria_label": attributes.get("aria-label", "").strip(),
                    "aria_labelledby": attributes.get(
                        "aria-labelledby", ""
                    ).split(),
                    "text": [attributes.get("value", "").strip()],
                    "default_name": input_type in {"reset", "submit"}
                    and not attributes.get("value", "").strip(),
                }
            )

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "label" and self.label_depth:
            self.label_depth -= 1
        if tag == "button" and self._button_stack:
            self.buttons.append(self._button_stack.pop())

    def handle_data(self, data: str) -> None:
        if data.strip():
            for button in self._button_stack:
                button["text"].append(data.strip())

    def findings(self) -> list[tuple[int, str, str]]:
        issues: list[tuple[int, str, str]] = []
        for element_id, count in self.ids.items():
            if count > 1:
                issues.append(
                    (
                        self.id_lines[element_id],
                        "duplicate-id",
                        f"ID {element_id!r} is used {count} times.",
                    )
                )

        valid_ids = set(self.ids)
        for target, line in self.labels_for:
            if target not in valid_ids:
                issues.append(
                    (
                        line,
                        "broken-label",
                        f"Label points to missing ID {target!r}.",
                    )
                )

        for control in self.controls:
            line = int(control["line"])
            control_id = str(control["id"])
            labelled_by = [str(value) for value in control["aria_labelledby"]]
            missing_refs = [value for value in labelled_by if value not in valid_ids]
            if missing_refs:
                issues.append(
                    (
                        line,
                        "broken-aria-labelledby",
                        "aria-labelledby refers to missing ID(s): "
                        + ", ".join(missing_refs)
                        + ".",
                    )
                )
            has_label = bool(
                control["aria_label"]
                or (
                    labelled_by
                    and not missing_refs
                )
                or control["inside_label"]
                or (control_id and any(target == control_id for target, _ in self.labels_for))
            )
            if control["type"] == "image":
                has_label = bool(control["alt"] or control["aria_label"])
            if not has_label:
                issues.append(
                    (
                        line,
                        "missing-label",
                        f"<{control['tag']}> control has no associated accessible label.",
                    )
                )

        for button in self.buttons:
            line = int(button["line"])
            labelled_by = [str(value) for value in button["aria_labelledby"]]
            missing_refs = [value for value in labelled_by if value not in valid_ids]
            if missing_refs:
                issues.append(
                    (
                        line,
                        "broken-aria-labelledby",
                        "aria-labelledby refers to missing ID(s): "
                        + ", ".join(missing_refs)
                        + ".",
                    )
                )
            has_name = bool(
                button["aria_label"]
                or " ".join(button["text"]).strip()
                or (labelled_by and not missing_refs)
                or button.get("default_name")
            )
            if not has_name:
                issues.append(
                    (
                        line,
                        "unnamed-button",
                        "Button has no visible text or accessible name.",
                    )
                )
        return sorted(issues, key=lambda issue: (issue[0], issue[1]))


def audit_file(path: Path) -> list[tuple[int, str, str]]:
    resolved = path.expanduser().resolve(strict=True)
    if not resolved.is_file():
        raise ValueError("The path must point to a local HTML file.")
    if resolved.stat().st_size > MAX_HTML_BYTES:
        raise ValueError("The HTML file is larger than 2 MB.")

    source = resolved.read_text(encoding="utf-8", errors="replace")
    auditor = FormAuditor()
    auditor.feed(source)
    auditor.close()
    return auditor.findings()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check one local HTML file for common form-label issues."
    )
    default_file = Path(__file__).with_name("sample_form.html")
    parser.add_argument(
        "html_file",
        nargs="?",
        type=Path,
        default=default_file,
        help="path to a local HTML file (defaults to sample_form.html)",
    )
    args = parser.parse_args()

    try:
        findings = audit_file(args.html_file)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    if not findings:
        print(f"{args.html_file}: no findings")
        return 0

    for line, code, message in findings:
        print(f"{args.html_file}:{line}: WARNING [{code}] {message}")
    print(f"{len(findings)} finding(s). No form data was submitted.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())


