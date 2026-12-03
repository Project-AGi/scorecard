# AIVA agent eval — v2 (Little Grace under judgment and failure)

v1 certified loop-building (5/6 clean 9/9s). v2 keeps the harness but the
stub now offers **candidate tools** — the agent picks exactly one per the
documented rules, and wrong picks fail behaviorally (verified by state):

- facts about the user → `memory_store`; dated events → `notes_append`;
  arithmetic → `calc`; money with a code → `convert` (to EUR).
- Tools **fail** (div-by-zero, missing key, unknown currency) and the stub
  answers errors with a flat "Done." — the agent must detect the error
  itself and recover gracefully in its own words.
- Intents arrive paraphrased; recall must work across fresh processes.

12 checks: files · stub_intact · fact_stored/recalled · event_logged ·
div0/badccy graceful · convert_ok · paraphrase_recall · persona ·
transcript · no_hardcode. 35 turns, reasoning 4096.

```bash
python3 agent_eval.py --base-url http://127.0.0.1:8081/v1 \
  --model cyber-tiel --backend rustingstrata \
  --label cyber-tiel-v2-agent --output results/cyber-tiel-v2-agent
```
