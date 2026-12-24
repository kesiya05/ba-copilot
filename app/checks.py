"""Quality checks that run on every spec, whichever engine produced it."""
import re

from .demo import ACTION, DECIDED, turns
from .models import Action, Issue, Spec

VAGUE = ["fast", "quick", "quickly", "easy", "user-friendly", "simple", "modern",
         "soon", "some", "various", "etc", "as needed", "seamless", "intuitive"]
NUMBER = re.compile(r"\b\d+(?:\.\d+)?\b")
STOP = set("the a an to of and or be must should could need needs has have it is "
           "in on for with we our they users user can will not no within".split())


def normalise(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def keywords(text: str) -> set[str]:
    return {w.rstrip("s") for w in normalise(text).split()
            if w not in STOP and not w.isdigit()}


def tidy(spec: Spec, transcript: str) -> None:
    """Small models often list decisions and tasks as requirements. Move them."""
    speakers = {normalise(s): who for who, s in turns(transcript)}
    kept = []
    for r in spec.requirements:
        task = ACTION.match(r.text.strip())
        if DECIDED.search(r.text):
            if normalise(r.text) not in map(normalise, spec.decisions):
                spec.decisions.append(r.text)
        elif task:
            who = task.group(1)
            if who == "I":
                who = speakers.get(normalise(r.text)) or "Unassigned"
            what = task.group(2).rstrip(".")
            if not any(normalise(what) in normalise(a.task) for a in spec.actions):
                spec.actions.append(Action(task=what, owner=who, due=task.group(3) or ""))
        else:
            kept.append(r)
            continue
        spec.stories = [s for s in spec.stories
                        if s.requirement_id not in [key for key in (r.id, r.text) if key]]
    spec.requirements = kept


def run_checks(spec: Spec, transcript: str) -> Spec:
    """Number requirements, then flag vague, conflicting and unsupported ones."""
    source = normalise(transcript)
    spec.issues = []
    tidy(spec, transcript)
    for i, r in enumerate(spec.requirements, 1):
        old = r.id or r.text
        r.id = f"R{i}"
        for story in spec.stories:
            if story.requirement_id == old:
                story.requirement_id = r.id
        # Guard against invented requirements: the quote must really be there.
        if not r.quote and normalise(r.text) in source:
            r.quote = r.text
        r.grounded = bool(r.quote) and normalise(r.quote) in source
        if not r.grounded:
            spec.issues.append(Issue(kind="unsupported", refs=[r.id],
                               detail="Quote not found in the transcript. Check it."))
        words = [w for w in VAGUE if re.search(rf"\b{re.escape(w)}\b", r.text, re.I)]
        if words and not NUMBER.search(r.text):
            spec.issues.append(Issue(kind="vague", refs=[r.id],
                               detail=f"'{words[0]}' cannot be tested. Ask for a measurable target."))
    for i, a in enumerate(spec.requirements):
        for b in spec.requirements[i + 1:]:
            ka, kb = keywords(a.text), keywords(b.text)
            overlap = len(ka & kb) / max(1, min(len(ka), len(kb)))
            if overlap < 0.5:
                continue
            na, nb = set(NUMBER.findall(a.text)), set(NUMBER.findall(b.text))
            negated = bool(re.search(r"\bnot\b|\bnever\b", a.text, re.I)) != bool(
                re.search(r"\bnot\b|\bnever\b", b.text, re.I))
            if (na and nb and na != nb) or negated:
                spec.issues.append(Issue(kind="conflict", refs=[a.id, b.id],
                                   detail="These two requirements seem to disagree."))
    return spec
