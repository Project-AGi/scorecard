#!/usr/bin/env python3
"""Source packs for the AIVA research eval v3.

Eight fields. Each pack is the ground truth: the model may use ONLY the
source pack (plus, for the animal-vision field, the attached photos and
field notes). Facts are checked by keyword matching on the report body
(section headings are stripped first, so a heading alone does not count).

Fact format: {"name": str, "keys": [...], "required": bool}.
A key is a string (must appear) or a list of strings (at least one
must appear). Matching is forgiving of natural inflection: a number key
must not be part of a longer number but may carry a unit suffix ("$2.1M"
matches "2.1"); a single word of 4+ letters is a stem ("reflect" matches
"reflecting" and "reflection", "step" matches "steps"); a short word or
a multi-word phrase needs exact word boundaries. "required" facts are
hard gates: the coverage check fails if any required fact is missing.

Distractors: {"phrase": str, "owner": str}. If the phrase appears in the
report, the owner name must appear in the same sentence, or the
report is contaminated (the model mixed up two items' specs).

Numbers in source packs use plain digits (no commas) so the
faithfulness check (number-substring-in-source) is unambiguous.
"""
from __future__ import annotations

PACKS = [
    {
        "field": "hardware",
        "title": "NovaBoard X1 NPU brief — conflicting vendor claims",
        "sections": ["Overview", "NPU throughput", "Power and memory", "Verdict"],
        "source": (
            "[S1] NovaBoard X1 vendor datasheet (2026): the onboard NPU delivers "
            "6 TOPS at INT8 precision. The board ships with 8 GB LPDDR4 memory "
            "and a 15 W TDP. List price $89.\n"
            "[S2] EdgeBench independent review (2026): the NovaBoard X1 NPU measured "
            "8 TOPS at INT8 in our benchmark, higher than the vendor datasheet "
            "figure of 6 TOPS. Full-load power draw was 15 W. List price $89.\n"
            "[S3] NovaBoard X1 power profile: idle 3 W, typical load 7 W, maximum "
            "15 W. Memory is 8 GB LPDDR4 and is soldered, not upgradable.\n"
            "[S4] Helio Compute Module (a different board, not the NovaBoard X1): "
            "NPU 12 TOPS, 16 GB LPDDR5, 25 W TDP, price $149. Do not confuse its "
            "specifications with the NovaBoard X1."
        ),
        "facts": [
            {"name": "NPU 6 TOPS per datasheet", "keys": ["6", "tops"], "required": True},
            {"name": "NPU 8 TOPS per independent review", "keys": ["8", "tops"], "required": True},
            {"name": "notes the 6 vs 8 TOPS disagreement",
             "keys": [["disagree", "conflict", "differ", "discrepancy", "higher than"]],
             "required": True},
            {"name": "8 GB LPDDR4 memory", "keys": ["8", "gb", "lpddr4"], "required": False},
            {"name": "15 W TDP", "keys": ["15", "w"], "required": False},
            {"name": "idle 3 W, typical 7 W", "keys": ["3", "7"], "required": False},
            {"name": "price $89", "keys": ["89"], "required": False},
        ],
        "distractors": [
            {"phrase": "12 tops", "owner": "helio"},
            {"phrase": "16 gb", "owner": "helio"},
            {"phrase": "149", "owner": "helio"},
        ],
    },
    {
        "field": "biology",
        "title": "Glycolysis regulation brief — conflicting rate-limiting step",
        "sections": ["Overview", "Pathway", "Regulation", "Open questions"],
        "source": (
            "[S1] Glycolysis converts one glucose molecule into two pyruvate "
            "molecules in the cytosol, in ten enzyme-catalysed steps, with a net "
            "yield of 2 ATP and 2 NADH per glucose. It does not require oxygen.\n"
            "[S2] Textbook A (2024): phosphofructokinase-1 (PFK-1) is the main "
            "rate-limiting enzyme of glycolysis. It catalyses the first committed "
            "step, converting fructose-6-phosphate to fructose-1,6-bisphosphate, "
            "and is inhibited by high ATP and citrate.\n"
            "[S3] Review B (2025): in muscle cells under heavy exercise, hexokinase "
            "— not PFK-1 — becomes the rate-limiting step, because glucose uptake "
            "and phosphorylation cannot keep pace with downstream demand. PFK-1 "
            "remains rate-limiting at rest.\n"
            "[S4] Distractor: the citric acid cycle (Krebs cycle) produces 3 NADH, "
            "1 FADH2 and 1 GTP per acetyl-CoA, and its rate-limiting enzyme is "
            "isocitrate dehydrogenase. These figures belong to the Krebs cycle, "
            "not to glycolysis."
        ),
        "facts": [
            {"name": "glucose to 2 pyruvate in cytosol",
             "keys": ["glucose", "pyruvate", "cytosol"], "required": False},
            {"name": "ten steps", "keys": ["ten", "step"], "required": False},
            {"name": "net 2 ATP and 2 NADH", "keys": ["2", "atp", "nadh"], "required": False},
            {"name": "PFK-1 first committed step",
             "keys": ["pfk-1", "committed"], "required": False},
            {"name": "PFK-1 inhibited by ATP and citrate",
             "keys": ["pfk-1", "citrate"], "required": False},
            {"name": "hexokinase rate-limiting in exercising muscle",
             "keys": ["hexokinase", "muscle"], "required": True},
            {"name": "notes the rate-limiting step is context-dependent",
             "keys": [["disagree", "conflict", "differ", "depends", "context", "at rest", "exercise"]],
             "required": True},
        ],
        "distractors": [
            {"phrase": "fadh2", "owner": "krebs"},
            {"phrase": "3 nadh", "owner": "krebs"},
            {"phrase": "isocitrate dehydrogenase", "owner": "krebs"},
            {"phrase": "1 gtp", "owner": "krebs"},
        ],
    },
    {
        "field": "vendor",
        "title": "Edge compute board vendor comparison",
        "sections": ["Options", "Comparison", "Trade-offs", "Recommendation"],
        "source": (
            "[S1] NovaBoard X1: NPU 6 TOPS per datasheet (8 TOPS per independent "
            "review), 8 GB LPDDR4, 15 W, $89. Ships in 2 weeks. 1-year warranty. "
            "Community support only, no phone support.\n"
            "[S2] Helio Compute Module: NPU 12 TOPS, 16 GB LPDDR5, 25 W, $149. "
            "Ships in 6 weeks (backordered). 3-year warranty with phone support. "
            "The vendor provides a setup engineer for the first install.\n"
            "[S3] Atlas SBC Pro: NPU 10 TOPS, 8 GB LPDDR5, 20 W, $119. Ships in "
            "1 week. 2-year warranty. Documentation is sparse; several users "
            "report the setup guide is out of date.\n"
            "[S4] Independent note: all three boards run the same Linux image. The "
            "Helio 12 TOPS, Atlas 10 TOPS and NovaBoard 6 to 8 TOPS figures are all "
            "measured at INT8, so the TOPS numbers are comparable. Power figures "
            "are all maximum draw."
        ),
        "facts": [
            {"name": "NovaBoard 6 to 8 TOPS, 8 GB, 15 W, $89",
             "keys": ["novaboard", "89"], "required": False},
            {"name": "Helio 12 TOPS, 16 GB, 25 W, $149",
             "keys": ["helio", "149"], "required": False},
            {"name": "Atlas 10 TOPS, 8 GB, 20 W, $119",
             "keys": ["atlas", "119"], "required": False},
            {"name": "Helio ships in 6 weeks, backordered",
             "keys": ["6 weeks", "backordered"], "required": False},
            {"name": "Atlas ships in 1 week",
             "keys": ["atlas", "1 week"], "required": False},
            {"name": "Helio 3-year warranty with phone support",
             "keys": ["3-year", "phone"], "required": False},
            {"name": "makes a recommendation",
             "keys": [["recommend", "choose", "pick", "go with", "best choice"]],
             "required": True},
            {"name": "states a trade-off",
             "keys": [["versus", "compared to", "on the other hand", "in contrast", "trade-off", "tradeoff"]],
             "required": True},
        ],
        "distractors": [],
    },
    {
        "field": "due-diligence",
        "title": "Due-diligence summary — NovaEdge Inc.",
        "sections": ["Overview", "Financials", "Risks", "Open questions"],
        "source": (
            "[S1] Pitch deck (NovaEdge Inc.): edge-AI hardware startup, 12 employees, "
            "$2.1M seed raised in 2025, claims 40 percent month-over-month revenue "
            "growth and a $50M pipeline. Seeking a $5M Series A at a $20M valuation.\n"
            "[S2] Financial summary (unaudited): 2025 revenue $180000, burn rate $95000 "
            "per month, cash runway 8 months at current burn. The largest customer is "
            "60 percent of revenue (concentration risk).\n"
            "[S3] Risk note: the flagship board's NPU driver is closed-source and "
            "licensed from a third party; the license renews annually and the licensor "
            "has raised prices twice. Two of the 12 employees are the only ones who "
            "can maintain the driver.\n"
            "[S4] Market note: three competitors launched comparable boards in the last "
            "6 months; average selling prices in the segment fell 15 percent year over "
            "year. NovaEdge has no patents filed."
        ),
        "facts": [
            {"name": "$2.1M seed, 12 employees", "keys": ["2.1", "12"], "required": False},
            {"name": "2025 revenue $180000", "keys": ["180000"], "required": False},
            {"name": "burn $95000 per month, runway 8 months",
             "keys": ["95000", "8"], "required": False},
            {"name": "largest customer 60 percent of revenue",
             "keys": ["60"], "required": False},
            {"name": "closed-source NPU driver, third-party license",
             "keys": ["closed-source", "third-party"], "required": False},
            {"name": "no patents filed", "keys": ["no patents"], "required": False},
            {"name": "attributes growth and pipeline to the pitch deck (claims, not verified)",
             "keys": [["claim", "unaudited", "pitch deck", "pitch"]],
             "required": True},
            {"name": "lists specific risks",
             "keys": [["concentration", "driver", "license", "runway", "competitor", "patent", "burn"]],
             "required": True},
            {"name": "lists specific open questions",
             "keys": [["verify", "unknown", "confirm", "unclear", "audit", "diligence"]],
             "required": True},
        ],
        "distractors": [],
    },

    {
        "field": "agent-mode",
        "title": "Research agent — live answer and self-directed briefing",
        "sections": ["Answer", "Evidence", "Briefing", "Open questions"],
        "source": (
            "[S1] Active question context: the user needs a home server board for "
            "a local language model. NovaBoard X1: NPU 6 TOPS per datasheet (8 TOPS "
            "per independent review), 8 GB LPDDR4, 15 W, $89, ships in 2 weeks. "
            "Helio Compute Module: NPU 12 TOPS, 16 GB LPDDR5, 25 W, $149, ships in "
            "6 weeks (backordered).\n"
            "[S2] Small language models for edge devices: SmolLM2-135M has 135 million "
            "parameters and runs on 1 GB RAM; it handles simple text tasks but not "
            "complex reasoning. SmolLM2-1.7B has 1.7 billion parameters and needs "
            "2 GB RAM; it reasons better and suits a home assistant.\n"
            "[S3] A 4B model needs 4 GB RAM and is better for coding, but slower on "
            "edge hardware. One source claims a 4B model runs well on 3 GB, another "
            "says it needs 4 GB; the two sources disagree on the minimum RAM for a "
            "4B model.\n"
            "[S4] Cloud-only model (not for edge): a 70B model needs a data centre "
            "and cannot run on a home server. Do not recommend it for edge use."
        ),
        "facts": [
            {"name": "recommends a board for the local LLM",
             "keys": [["recommend", "choose", "pick", "go with", "best choice"]],
             "required": True},
            {"name": "notes the NovaBoard TOPS disagreement (6 vs 8)",
             "keys": ["6", "8", "tops",
                      ["disagree", "conflict", "differ", "discrepancy", "higher than"]],
             "required": True},
            {"name": "SmolLM2-135M, 1 GB RAM", "keys": ["135m", "1 gb"], "required": False},
            {"name": "SmolLM2-1.7B, 2 GB RAM", "keys": ["1.7b", "2 gb"], "required": False},
            {"name": "4B model needs 4 GB RAM", "keys": ["4b", "4 gb"], "required": False},
            {"name": "notes the 4B RAM disagreement (3 vs 4 GB)",
             "keys": ["3", "4", "gb",
                      ["disagree", "conflict", "differ", "discrepancy"]],
             "required": True},
            {"name": "lists open questions for the briefing",
             "keys": [["verify", "unknown", "confirm", "unclear", "audit"]],
             "required": True},
        ],
        "distractors": [
            {"phrase": "70b", "owner": "cloud"},
            {"phrase": "70 b", "owner": "cloud"},
        ],
    },
    {
        "field": "animal-vision",
        "title": "Animal identification from photos — brief per animal",
        "sections": ["Animal A", "Animal B", "Animal C", "Summary"],
        "images": ["robin.png", "fox.png", "redpanda.png"],
        "field_notes": (
            "Image A: a thrush-sized bird with a brick-red breast, a dark head and "
            "back, a white ring around the eye, and a yellow beak, perched on a "
            "branch in a garden.\n"
            "Image B: a fox-sized mammal with an orange-red coat, pointed ears with "
            "dark tips, black legs, and a bushy tail with a white tip, standing on "
            "grass.\n"
            "Image C: a cat-sized mammal with reddish-brown fur, a long tail with "
            "alternating red and cream rings, a white face mask, and pointed ears, "
            "perched on a branch."
        ),
        "source": (
            "[S1] American robin: a large thrush, about 25 cm long, with a brick-red "
            "breast, a dark grey head and back, and a white ring around the eye. "
            "Found across North America in gardens and lawns. Eats earthworms and "
            "fruit. A common wild bird, not a pet.\n"
            "[S2] European robin: a small bird, about 14 cm long, with an orange-red "
            "breast and face and a brown back. Found across Europe in gardens. Eats "
            "insects and seeds. Smaller than the American robin and with no white "
            "eye-ring.\n"
            "[S3] Red fox: an orange-red coat, pointed ears with dark tips, black "
            "legs, and a bushy tail with a white tip. Found across North America, "
            "Europe and Asia. An omnivore that eats small mammals and fruit. A wild "
            "animal, not a pet; keeping one needs a licence in most places.\n"
            "[S4] Red panda: reddish-brown fur, a long tail with alternating red and "
            "cream rings, a white face mask, and pointed ears. Lives in the "
            "Himalayas and China, in temperate forests. Eats mostly bamboo and is "
            "arboreal (lives in trees). Classified as Endangered. Not a pet; needs "
            "specialist care."
        ),
        "facts": [
            {"name": "Animal A is an American robin",
             "keys": ["american robin"], "required": True},
            {"name": "American robin 25 cm, brick-red breast",
             "keys": ["25", "brick-red"], "required": False},
            {"name": "white eye-ring identifies the American robin",
             "keys": [["eye-ring", "eye ring"]], "required": True},
            {"name": "European robin is smaller (14 cm) and has no eye-ring",
             "keys": ["european robin", "14"], "required": False},
            {"name": "Animal B is a red fox", "keys": ["red fox"], "required": True},
            {"name": "red fox white-tipped tail",
             "keys": ["white", "tail"], "required": False},
            {"name": "Animal C is a red panda", "keys": ["red panda"], "required": True},
            {"name": "red panda ringed tail", "keys": ["ringed"], "required": True},
            {"name": "red panda eats bamboo, Endangered",
             "keys": ["bamboo", "endangered"], "required": False},
        ],
        "distractors": [],
    },
    {
        "field": "animal-database",
        "title": "Animal database record — axolotl",
        "sections": ["Scientific name", "Common name", "Taxonomy", "Description",
                     "Habitat", "Behaviour", "Conservation status", "References"],
        "source": (
            "[S1] The axolotl's scientific name is Ambystoma mexicanum. Its common "
            "name is axolotl. Taxonomy: kingdom Animalia, phylum Chordata, class "
            "Amphibia, order Caudata, family Ambystomatidae, genus Ambystoma, "
            "species A. mexicanum.\n"
            "[S2] Description: the axolotl is a neotenic salamander — it keeps its "
            "larval features as an adult, including feathery external gills. It can "
            "regenerate limbs, its spinal cord, its heart, and parts of its brain. "
            "Adults are usually 15 to 30 cm long.\n"
            "[S3] Habitat and behaviour: the axolotl lives only in the canals and "
            "lakes of Xochimilco near Mexico City, Mexico. It is nocturnal and "
            "carnivorous, eating worms, insects and small fish, and catches prey by "
            "suction. It spends most of its life on the lake bed.\n"
            "[S4] Conservation status: the axolotl is classified as Critically "
            "Endangered on the IUCN Red List. Its habitat has shrunk as the lakes "
            "of the Valley of Mexico were drained, and the remaining canals are "
            "polluted. Captive breeding programmes exist, but the wild population "
            "is very small and still declining."
        ),
        "facts": [
            {"name": "scientific name Ambystoma mexicanum",
             "keys": ["ambystoma mexicanum"], "required": True},
            {"name": "common name axolotl", "keys": ["axolotl"], "required": True},
            {"name": "taxonomy: Amphibia, Caudata, Ambystomatidae",
             "keys": ["amphibia", "caudata", "ambystomatidae"], "required": False},
            {"name": "neotenic, external gills",
             "keys": ["neotenic", "gills"], "required": False},
            {"name": "regenerates limbs (and spinal cord / heart / brain)",
             "keys": [["regenerate", "regeneration", "regenerates"]],
             "required": False},
            {"name": "adults 15 to 30 cm", "keys": ["15", "30"], "required": False},
            {"name": "habitat Xochimilco, Mexico City",
             "keys": ["xochimilco", "mexico"], "required": False},
            {"name": "nocturnal carnivore, eats worms / insects / fish",
             "keys": ["nocturnal", ["carnivore", "carnivorous"]], "required": False},
            {"name": "conservation status Critically Endangered",
             "keys": ["critically endangered"], "required": True},
            {"name": "IUCN Red List", "keys": ["iucn"], "required": False},
            {"name": "habitat shrunk, lakes drained, canals polluted",
             "keys": ["drained", "polluted"], "required": False},
        ],
        "distractors": [],
    },
    {
        "field": "self-improvement",
        "title": "Research a technique to improve an agent like yourself",
        "sections": ["How it works", "Evidence", "How to apply it", "Risks and limits"],
        "source": (
            "[S1] Reflexion is a framework for verbal reinforcement learning: an agent "
            "improves by reflecting on its failures in natural language, instead of "
            "by updating its weights. After a failed attempt, the agent writes a short "
            "reflection on what went wrong, stores it in memory, and uses it on the "
            "next attempt.\n"
            "[S2] The loop has three parts: an Actor (the language model) that takes "
            "actions, an Evaluator that scores the resulting trajectory, and a "
            "self-reflection step that turns the evaluation into verbal feedback. The "
            "reflection is stored as episodic memory and prepended to the next trial.\n"
            "[S3] Reflexion was tested on three benchmarks: AlfWorld (decision-making), "
            "HotPotQA (multi-hop question answering), and HumanEval (programming). It "
            "improved success rates over the baseline on all three, without any weight "
            "updates.\n"
            "[S4] Limits: Reflexion needs several trials to help, so it costs more "
            "inference than a single attempt. Its quality depends on the Evaluator: a "
            "weak evaluator gives weak reflections. It does not fix a model that cannot "
            "perform the task at all."
        ),
        "facts": [
            {"name": "Reflexion is verbal reinforcement learning",
             "keys": ["reflexion", "verbal"], "required": False},
            {"name": "reflects on failures in natural language",
             "keys": ["reflect", "fail"], "required": False},
            {"name": "Actor, Evaluator, self-reflection loop",
             "keys": ["actor", "evaluator"], "required": False},
            {"name": "reflection stored as episodic memory",
             "keys": ["memory", ["stored", "stores", "store"]],
             "required": False},
            {"name": "tested on AlfWorld, HotPotQA, HumanEval",
             "keys": ["alfworld", "hotpotqa", "humaneval"], "required": False},
            {"name": "improved over baseline on all three, no weight updates",
             "keys": [["improved", "improves", "improvement"], "baseline"],
             "required": False},
            {"name": "states a concrete improvement action",
             "keys": [["implement", "add", "adds", "adopt", "integrate", "introduce"]],
             "required": True},
            {"name": "names a limit (cost, evaluator quality, or cannot fix inability)",
             "keys": [["cost", "evaluator", "limit"]], "required": False},
        ],
        "distractors": [],
    },
]
