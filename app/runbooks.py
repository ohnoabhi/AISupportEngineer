from pathlib import Path
import re


RUNBOOK_DIR = Path(__file__).resolve().parent.parent / "runbooks"
PAYMENT_SECTIONS = {
    "possible_duplicate_charge": ("duplicate_charge.md", "RUNBOOK-duplicate-capture", "Duplicate capture"),
    "pending_authorization_hold": ("duplicate_charge.md", "RUNBOOK-authorization-hold", "Authorization and capture"),
}
def get_runbook(category: str, logs=()):
    section = PAYMENT_SECTIONS.get(category)
    if section is not None:
        filename, runbook_id, heading = section
        text = (RUNBOOK_DIR / filename).read_text(encoding="utf-8")
        _, marker, section_text = text.partition(f"\n## {heading}\n")
        guidance = section_text.lstrip("\n").split("\n\n", 1)[0].strip()
        if not marker or not guidance:
            raise RuntimeError(f"Missing runbook guidance for {runbook_id}.")
        return runbook_excerpt(filename, runbook_id, heading, guidance)

    if not logs:
        return None

    paragraphs = []
    for path in sorted(RUNBOOK_DIR.glob("*.md")):
        parts = re.split(r"^## (.+)$", path.read_text(encoding="utf-8"), flags=re.MULTILINE)
        for heading, body in zip(parts[1::2], parts[2::2]):
            for paragraph in body.strip().split("\n\n"):
                paragraphs.append((path.name, heading.strip(), paragraph.strip()))

    # Ticket logs arrive oldest first. Check the most recent event first.
    for log in reversed(logs):
        event = re.compile(rf"(?<!\w){re.escape(log['event'])}(?!\w)")
        for filename, heading, guidance in paragraphs:
            if event.search(guidance):
                slug = re.sub(r"[^a-z0-9]+", "-", heading.lower()).strip("-")
                return runbook_excerpt(filename, f"RUNBOOK-{slug}", heading, guidance)
    return None


def runbook_excerpt(filename, runbook_id, heading, guidance):
    return {
        "id": runbook_id,
        "title": heading,
        "source": f"runbooks/{filename}",
        "guidance": guidance,
    }
