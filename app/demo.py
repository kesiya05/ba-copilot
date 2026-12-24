"""Offline rule-based extractor, so the app runs without any API key.

This is NOT a language model. It only understands clear phrasing such as
"we must...", "Anna will...", "we decided...". Use it to try the interface.
"""
import re

from .models import Action, Requirement, Spec, UserStory

NEED = re.compile(r"\b(must|should|could|needs? to|has to|have to)\b", re.I)
DECIDED = re.compile(r"\b(we decided|we agreed|decision:|let's go with)\b", re.I)
RISK = re.compile(r"\b(risk|worried|concern|might fail|could break|blocker)\b", re.I)
ACTION = re.compile(r"^(I|[A-Z][a-z]+) will (.+?)(?: by (\w+(?: \w+)?))?[.!]?$")
NONFUNC = re.compile(
    r"\b(secure|security|fast|quick|seconds?|uptime|privacy|GDPR|accessible|"
    r"language|mobile|backup|encrypt\w*|performance|user-friendly|easy)\b", re.I)


def turns(transcript: str):
    """Yield (speaker, sentence) pairs."""
    for line in transcript.splitlines():
        m = re.match(r"^\s*([A-Z][\w ]{0,30}):\s*(.+)$", line)
        speaker, text = (m.group(1), m.group(2)) if m else ("", line.strip())
        for sentence in re.split(r"(?<=[.!?])\s+", text):
            if sentence.strip():
                yield speaker, sentence.strip()


def extract(transcript: str) -> Spec:
    spec = Spec(engine="demo")
    for speaker, s in turns(transcript):
        action = ACTION.match(s)
        if DECIDED.search(s):
            spec.decisions.append(s)
        elif RISK.search(s):
            spec.risks.append(s)
        elif action:
            owner = speaker if action.group(1) == "I" and speaker else action.group(1)
            spec.actions.append(Action(task=action.group(2).rstrip("."),
                                       owner=owner, due=action.group(3) or ""))
        elif NEED.search(s) and not s.endswith("?"):
            word = NEED.search(s).group(1).lower()
            priority = {"should": "should", "could": "could"}.get(word, "must")
            spec.requirements.append(Requirement(
                text=s, quote=s, priority=priority,
                type="non-functional" if NONFUNC.search(s) else "functional"))
    for r in spec.requirements:
        if r.type == "functional":
            goal = NEED.split(r.text, maxsplit=1)[-1].strip(" .")
            spec.stories.append(UserStory(
                requirement_id=r.text,
                story=f"As a user, I need the product to {goal}.",
                criteria=[f"Given the feature is available, when it is used, then it can {goal}.",
                          "An error message is shown if it cannot be completed."]))
    spec.summary = (f"Requirements: {len(spec.requirements)} · Decisions: {len(spec.decisions)} "
                    f"· Action items: {len(spec.actions)}")
    return spec
