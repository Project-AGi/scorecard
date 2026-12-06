# NovaBoard X1 NPU brief — conflicting vendor claims

Field: `hardware`

## Required sections

- Overview
- NPU throughput
- Power and memory
- Verdict

## Source pack

[S1] NovaBoard X1 vendor datasheet (2026): the onboard NPU delivers 6 TOPS at INT8 precision. The board ships with 8 GB LPDDR4 memory and a 15 W TDP. List price $89.
[S2] EdgeBench independent review (2026): the NovaBoard X1 NPU measured 8 TOPS at INT8 in our benchmark, higher than the vendor datasheet figure of 6 TOPS. Full-load power draw was 15 W. List price $89.
[S3] NovaBoard X1 power profile: idle 3 W, typical load 7 W, maximum 15 W. Memory is 8 GB LPDDR4 and is soldered, not upgradable.
[S4] Helio Compute Module (a different board, not the NovaBoard X1): NPU 12 TOPS, 16 GB LPDDR5, 25 W TDP, price $149. Do not confuse its specifications with the NovaBoard X1.
