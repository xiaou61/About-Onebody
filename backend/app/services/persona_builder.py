from __future__ import annotations

from pathlib import Path


class PersonaBuilder:
    def __init__(self, *, template_root: Path, output_root: Path) -> None:
        self.template_root = template_root
        self.output_root = output_root

    def materialize(self, *, persona_id: str, persona_name: str) -> Path:
        target_dir = self.output_root / persona_id
        target_dir.mkdir(parents=True, exist_ok=True)

        for filename in ("persona.yaml", "soul.md", "style.md", "rules.md"):
            source = self.template_root / filename
            target = target_dir / filename
            content = source.read_text(encoding="utf-8")
            content = content.replace("{{persona_name}}", persona_name)
            target.write_text(content, encoding="utf-8")

        return target_dir
