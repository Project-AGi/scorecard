# Animal database record — axolotl

## Scientific name
*Ambystoma mexicanum* [S1].

## Common name
Axolotl [S1].

## Taxonomy
Classification as recorded in the source pack [S1]:

| Rank | Name |
|---|---|
| Kingdom | Animalia |
| Phylum | Chordata |
| Class | Amphibia |
| Order | Caudata |
| Family | Ambystomatidae |
| Genus | *Ambystoma* |
| Species | *A. mexicanum* |

All four sources in the source pack describe this same item — the axolotl, *Ambystoma mexicanum* — so no facts from a comparable but different taxon have been merged in. The sources do not conflict with one another on any fact; [S1] gives the name and classification, [S2] the morphology, [S3] the habitat and behaviour, and [S4] the conservation status.

## Description
The axolotl is a **neotenic salamander**: it retains its larval features into adulthood, most visibly the feathery external gills [S2]. It is a strong regenerator — it can regrow limbs, the spinal cord, the heart, and parts of the brain [S2]. Adults are typically **15 to 30 cm** in total length [S2].

*Record note:* the source pack provides no colour or colour-morph information, no sexual dimorphism, no body-mass figures, and no differentiation from other *Ambystoma* species in the family Ambystomatidae [S1] [S2]. These fields should be left empty in the database rather than inferred. No photographs were supplied with this pack, so no visual description can be added beyond the neotenic gill characterisation in [S2].

## Habitat
The axolotl is recorded as occurring **only** in the canals and lakes of Xochimilco, near Mexico City, Mexico [S3] — i.e. the species range in this record is a single locality complex rather than a broad distribution. The habitat history is consistent with this: the lakes of the Valley of Mexico were drained, and the canals that remain are polluted [S4]. The species is benthic, spending most of its life on the lake bed [S3], which is relevant to why it is exposed to the polluted, sediment-affected substrates described in [S4].

## Behaviour
- **Activity pattern:** nocturnal [S3].
- **Diet:** carnivorous, taking worms, insects and small fish [S3].
- **Foraging method:** prey is captured by suction feeding [S3].
- **Microhabitat use:** lives mostly on the lake bed for most of its life [S3].

## Conservation status
The axolotl is classified as **Critically Endangered on the IUCN Red List** [S4]. The threats recorded are habitat contraction — the draining of the lakes of the Valley of Mexico — and ongoing pollution of the remaining canals, with captive breeding programmes in place; the wild population is described as very small and still declining [S4].

**Assessment and recommended record actions (grounded in the source pack):**

1. **Flag the status string as unsourced for the assessment metadata.** [S4] gives the category "Critically Endangered" but no IUCN assessment year, no revision date, and no population trend code beyond the word "declining". The record should carry the category with an explicit "assessment year unknown" note rather than an implied current assessment.
2. **Treat the location field as the critical data gap.** The record's entire range rests on one locality complex (Xochimilco canals and lakes) [S3] [S4]. A single point should not be stored as a distribution; it should be stored as one restricted locality with a caveat, so that any later use of this record does not imply a wider extent of occurrence.
3. **Prioritise this record for review before it is used in downstream analysis.** The combination of (a) a very small, declining wild population [S4], (b) no quantitative population estimate, and (c) no area-of-occupancy figure means a "Critically Endangered" flag here cannot currently be verified as criterion-matched. Suggested next data to collect: wild population size estimate, extent of occurrence, number and location of captive breeding programmes, and the pollution/land-use threat sources.
4. **Cross-check the word "only" in the habitat field.** [S3] states the species lives *only* in the Xochimilco canals and lakes; this is a strong absolute claim for a database and should be re-verified against the IUCN source before being used to define the species' range automatically.

## References
- **[S1]** Source pack — nomenclature and classification: scientific name *Ambystoma mexicanum*, common name axolotl, and the full kingdom-to-species classification.
- **[S2]** Source pack — morphology and biology: neoteny with retained feathery external gills, regeneration of limbs, spinal cord, heart and parts of the brain, and adult length of 15–30 cm.
- **[S3]** Source pack — habitat and behaviour: restriction to the Xochimilco canals and lakes near Mexico City; nocturnality; carnivory on worms, insects and small fish; suction prey capture; benthic lifestyle.
- **[S4]** Source pack — conservation status: Critically Endangered (IUCN Red List); habitat loss from drainage of the Valley of Mexico lakes; pollution of remaining canals; existence of captive breeding programmes; very small and declining wild population.

*Completeness note: the source pack contains only four text sources (S1–S4) and no photographs, field notes, or measurement data.*