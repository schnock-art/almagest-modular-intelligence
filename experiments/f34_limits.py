"""Diagnostic language and delivery probes, outside the registered panel."""

import json
from dataclasses import replace
from f34_session import trace, chain
from f34_trial import judge, delivery, build, observe, accepts, cases
from f12_core import Concept, Reading, modify
from f34_gallery import BRIEF, DIALOG

REQUESTS = [
    "Draw five melancholic flowers.",
    "Make the composition feel nostalgic.",
    "Create a forest that looks as though it remembers winter.",
    "Draw a garden with a welcoming atmosphere.",
    "Draw three flowers near the tree with red petals.",
    "Place a circle beside the square with a blue outline.",
    "Draw several small flowers around two large ones.",
    "Make the left group slightly larger.",
    "Draw a garden with five mostly warm flowers.",
    "Draw a few warm flowers.",
    "Draw several cool suns.",
    "Draw five not warm tiles.",
    "Draw five warm cool flowers.",
    "Draw five flowers that are not mostly warm.",
    "Draw five almost warm flowers.",
    "Draw four or five warm flowers.",
    "Draw five flowers somewhere near it.",
    "Draw five roughly symmetrical flowers.",
    "Draw five flowers with warm petals.",
    "Draw five flowers in a row or a ring.",
    "Draw five flowers in a ring or a row.",
    "Draw three flowers in two rows.",
    "Draw five flowers and six flowers.",
    "Draw five flowers about as big as before.",
    "Draw warm flowers.",
    "Draw four flowers in a row around the centre.",
    "Place four predominantly cool nodes in a row.",
    "Draw four nodes, not cool.",
    "Draw four flowers in a ring, remembering winter.",
    "Draw five flowers evenly distributed.",
    "Draw four relatively large tiles.",
    "Make the arrangement less dense.",
    "Draw five somewhat irregular suns.",
    "Draw five more organic flowers.",
    "Draw five flowers in a ring and keep all but one cool.",
]


def study():
    language = []
    for text in REQUESTS:
        z = trace(text)
        language.append(
            [
                text,
                z["status"],
                z["unsupported"],
                len(z["goals"]),
                z.get("complete", False),
            ]
        )
    # Reading intervals are illustrations of operational proxies, not translations.
    modifiers = {}
    for reading in (0.1, 0.25, 0.5, 0.8, 0.95):
        lo, hi = Concept(
            "relative", "proportion", "ratio", "reference set", 1, increasing=True
        ).evaluate(Reading(reading, 0.04, "ratio", "reference set", "control"))
        # Include the interior extremum for non-monotone hedges.
        for k, peak in (
            ("slightly", 0.25),
            ("almost", 0.8),
            ("approximately", 1),
            ("somewhat", 1),
            ("mostly", 1),
        ):
            values = [modify(v, k).value for v in (lo, hi)]
            if lo.value <= peak <= hi.value:
                values.append(1)
            modifiers.setdefault(k, []).append([min(values), max(values)])
    chains = []
    for i in range(24):
        states = chain(BRIEF, DIALOG, 6300000 + i)
        untouched = [
            j
            for j, p in enumerate(states[0].parts)
            if all(s.parts[j] == p for s in states)
        ]
        chains.append(
            [
                sum(judge(s.goal, delivery(s.goal, s.parts)) for s in states),
                len(untouched),
                int(states[-1] == states[0]),
            ]
        )
    # A channel diagnosis from observation only. Compare against the known fault ceiling.
    outcomes = []
    for i in range(48):
        g = cases(i)[0]
        ps = build(g, 6400000 + i)
        for cause in ("clean", "shift", "swap", "occlude", "lost"):
            rgb = delivery(g, ps, cause)
            obs = observe(rgb)
            if accepts(g, obs):
                action = "accept"
            elif not obs:
                action = "abstain"
            elif len(obs) < len(ps):
                action = "occlude"
            elif sum(p.warm for p, k in obs) != sum(p.warm for p in ps):
                action = "swap"
            else:
                action = "shift"
            # Apply the inferred inverse, separately from persistent environment.
            if action == "shift":
                attempt = tuple(replace(p, x=p.x - 24) for p in ps)
            elif action == "swap":
                attempt = tuple(replace(p, warm=not p.warm) for p in ps)
            else:
                attempt = ps
            final = delivery(
                g, attempt, cause, action == "occlude" and cause == "occlude"
            )
            outcomes.append(
                (cause, action, int(action != "abstain" and judge(g, final)))
            )
    return dict(
        language=language,
        modifiers=modifiers,
        chains=list(map(sum, zip(*chains))),
        diagnosis={
            cause: [
                sum(v for c, a, v in outcomes if c == cause),
                sum(a == "accept" for c, a, v in outcomes if c == cause),
                sum(a == "abstain" for c, a, v in outcomes if c == cause),
            ]
            for cause in ("clean", "shift", "swap", "occlude", "lost")
        },
    )


if __name__ == "__main__":
    print(json.dumps(study()))
