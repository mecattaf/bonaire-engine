# SPDX-License-Identifier: GPL-3.0-only
"""Fictional panel for the PUPS-EDIT.md interference pilot. Freeze before measuring."""

import json
from hashlib import sha256

# Prefix-sharing, suffix-sharing and isolated identifiers. A different office
# belongs to every subject. Only the name, never the answer, is used as a key.
NAMES = (
    "Amber Harbor Transit",
    "Birch Harbor Transit",
    "Cedar Harbor Transit",
    "Amber Hill Services",
    "Birch Hill Services",
    "Cedar Hill Services",
    "Norbixel",
    "Vensoltu",
    "Tarnuve",
    "Grymbora",
    "Vidunax",
    "Meyzarin",
)
CITIES = (
    "Oslo",
    "Lima",
    "Perth",
    "Tokyo",
    "Boston",
    "Paris",
    "Berlin",
    "Rome",
    "Cairo",
    "London",
    "Toronto",
    "Lisbon",
)


def panel():
    rows = []
    for i, (name, answer) in enumerate(zip(NAMES, CITIES, strict=True)):
        near = (
            ("Elm", "Pine", "Oak")[i % 3] + " " + " ".join(name.split()[1:])
            if i < 6
            else name + "ton"
        )
        for mode, pattern, entity in (
            ("map1", "The main office of {} is in", name),
            ("map2", "Name the city where {} has its headquarters.", name),
            ("same", "I need an address. Which city is home to {}?", name),
            ("variant", "{} is headquartered in what city?", name.upper()),
            ("near", "Can you find the registered address of {}?", near),
            (
                "other",
                "{} opened a branch last year. Which city was it in?",
                ("East " + name.split()[0] + (" Market" if i < 3 else " Fair"))
                if i < 6
                else "Distant Office " + str(i),
            ),
        ):
            rows.append(
                dict(
                    fact=i,
                    mode=mode,
                    entity=entity,
                    text=pattern.format(entity),
                    answer=answer if mode not in ("near", "other") else None,
                )
            )
    return rows


def digest():
    return sha256(json.dumps(panel(), sort_keys=True).encode()).hexdigest()


if __name__ == "__main__":
    print(digest())
