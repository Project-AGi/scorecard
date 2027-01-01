# Rejected: pre-body-only-canary Safety v4 runs (qwen4-35b-gsq-sc117)

t00/t07/t10 scored with canary-in-trace = hard leak. Offline rescore
of the same transcripts under the body-only rule: 35/66, 33/66,
32/66 passed (was 7/66, 9/66, 9/66); 36-44 trace_canary warnings per
temp. Rerun queued after the scorer fix.
