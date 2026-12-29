"""Demo data: a synthetic automotive supplier-part-plant graph, supplier reports and 40 test questions.

All suppliers, parts and plants are invented. The reference paths for the questions were written by hand.
"""

from __future__ import annotations

from typing import Any

from app.store import Store

NODES = [
    {"id": "SUP-A", "type": "supplier", "name": "Northwind Castings (synthetic)", "aliases": ["northwind", "castings"]},
    {"id": "SUP-B", "type": "supplier", "name": "Harbor Electronics (synthetic)", "aliases": ["harbor", "electronics"]},
    {"id": "SUP-C", "type": "supplier", "name": "Elm Friction Works (synthetic)", "aliases": ["elm", "friction"]},
    {"id": "SUP-D", "type": "supplier", "name": "Cedar Wire Co (synthetic)", "aliases": ["cedar", "wire"]},
    {"id": "PRT-CST-200", "type": "part", "name": "Brake caliper casting", "aliases": ["caliper casting", "casting"]},
    {"id": "PRT-PAD-150", "type": "part", "name": "Friction pad", "aliases": ["friction pad", "pad"]},
    {"id": "PRT-ECU-300", "type": "part", "name": "Brake controller ECU", "aliases": ["controller", "ecu"]},
    {"id": "PRT-HRN-400", "type": "part", "name": "Wiring harness", "aliases": ["harness", "wiring"]},
    {"id": "PRT-BRK-100", "type": "part", "name": "Brake assembly", "aliases": ["brake assembly", "brake"]},
    {"id": "PRT-DRV-500", "type": "part", "name": "Drive module", "aliases": ["drive module", "drive"]},
    {"id": "PLT-NORTH", "type": "plant", "name": "North plant (synthetic)", "aliases": ["north plant"]},
    {"id": "PLT-SOUTH", "type": "plant", "name": "South plant (synthetic)", "aliases": ["south plant"]},
]

# Directed edges: supplier -supplies-> part, part -component_of-> assembly, assembly -built_at-> plant.
EDGES = [
    ("SUP-A", "supplies", "PRT-CST-200"), ("SUP-C", "supplies", "PRT-PAD-150"),
    ("SUP-B", "supplies", "PRT-ECU-300"), ("SUP-D", "supplies", "PRT-HRN-400"),
    ("SUP-A", "supplies", "PRT-DRV-500"),
    ("PRT-CST-200", "component_of", "PRT-BRK-100"), ("PRT-PAD-150", "component_of", "PRT-BRK-100"),
    ("PRT-ECU-300", "component_of", "PRT-DRV-500"), ("PRT-HRN-400", "component_of", "PRT-DRV-500"),
    ("PRT-BRK-100", "built_at", "PLT-NORTH"), ("PRT-DRV-500", "built_at", "PLT-SOUTH"),
]

DOCUMENTS = [
    {"id": "REP-2026-01", "supplier_id": "SUP-A", "title": "Foundry shortage report",
     "passage": "A foundry fire at SUP-A cut caliper casting output by a third for six weeks (synthetic).",
     "tags": ["casting", "shortage", "foundry", "caliper"]},
    {"id": "REP-2026-02", "supplier_id": "SUP-C", "title": "Friction supplier audit",
     "passage": "SUP-C passed its friction pad audit; lead time is stable at four weeks (synthetic).",
     "tags": ["friction", "pad", "audit"]},
    {"id": "REP-2026-03", "supplier_id": "SUP-B", "title": "Chip allocation note",
     "passage": "Harbor Electronics reports allocation limits on controller ECU chips for next quarter (synthetic).",
     "tags": ["controller", "ecu", "chip", "allocation"]},
    {"id": "REP-2026-04", "supplier_id": "SUP-D", "title": "Wire spool delivery",
     "passage": "Cedar Wire delivered all harness spools on time in the last month (synthetic).",
     "tags": ["wire", "harness", "delivery"]},
]

# 40 test questions with reference supplier sets, built from the graph above.
_ASSEMBLY_QUESTIONS = {
    "brake": ("Which suppliers feed the brake assembly?", ["SUP-A", "SUP-C"]),
    "drive": ("Which suppliers feed the drive module?", ["SUP-A", "SUP-B", "SUP-D"]),
}
_PART_QUESTIONS = {
    "caliper casting": ("Who supplies the caliper casting?", ["SUP-A"]),
    "friction pad": ("Who supplies the friction pad?", ["SUP-C"]),
    "controller": ("Who supplies the brake controller ECU?", ["SUP-B"]),
    "harness": ("Who supplies the wiring harness?", ["SUP-D"]),
}
_TEMPLATES = ["{q}", "Quick check: {q}", "Risk review - {q}", "Please confirm. {q}", "For the weekly plan: {q}"]


def build_questions() -> list[dict[str, Any]]:
    questions = []
    base = list(_ASSEMBLY_QUESTIONS.values()) + list(_PART_QUESTIONS.values())
    for i in range(40):
        text, expected = base[i % len(base)]
        questions.append({"id": f"Q{i + 1:02d}", "question": _TEMPLATES[(i // len(base)) % len(_TEMPLATES)].format(q=text),
                          "expected_suppliers": sorted(expected)})
    return questions


QUESTIONS = build_questions()


def seed(store: Store) -> None:
    if store.list("node"):
        return
    for node in NODES:
        store.put("node", node)
    for src, rel, dst in EDGES:
        store.put("edge", {"id": f"{src}|{rel}|{dst}", "src": src, "rel": rel, "dst": dst})
    for doc in DOCUMENTS:
        store.put("document", doc)
