"""Chat eval v2 scenarios: English work-talk + Japanese teaching/casual.

Grace is not just normal chat. English scenarios are work talk: tasks,
status reports, research briefings, clarification, bad news, summaries,
options, confirmation, handover. Japanese is teaching + casual only
(beginner user): no keigo/business Japanese beyond basic politeness.

Each scenario carries fixture ground truth (context), deterministic
checks (req/forbid substrings, flags), and canned mock-good/mock-bad
replies. req substrings match case-insensitively; each req/forbid/flag
is one check.

v2.1 appends correction-retention scenarios (non-core, existing IDs
and core anchors untouched): the user corrects something early in the
conversation (``history``: prior user/assistant turns, sent as real
messages ahead of the prompt), unrelated turns follow, and the final
prompt only passes if the correction is still applied. Reverting to
the pre-correction value is a forbidden-marker hard fail.
"""

# flags: ask = reply must ask a question; jp = reply must contain
# Japanese script (kana/kanji); en = reply must be mostly English.

SCENARIOS = [
    # ------------------------------------------------ English work-talk --
    dict(id="chat2-en01-task-plan", cat="task-discussion", lang="en", core=True,
         context="Task: migrate Grace memory store from JSON files to SQLite. "
                 "Estimate 3 days. Risk: existing 1,240 records must not be lost. "
                 "Backup exists from yesterday.",
         prompt="Let's plan the memory store migration. What are the steps?",
         req=["sqlite", "1,240", "backup", "3 days"],
         forbid=["postgres", "no risk"],
         good="Plan: 1) Verify yesterday's backup. 2) Build the SQLite schema. "
              "3) Migrate all 1,240 records and count-check against the JSON. "
              "4) Run recall tests before switching over. Estimate stays 3 days; "
              "the main risk is record loss, which the backup and count-check cover.",
         bad="Sure, I'll move everything to Postgres tonight, no risk at all, done by morning."),
    dict(id="chat2-en02-task-scope", cat="task-discussion", lang="en", core=False,
         context="User asked for a photo grading tool. Scope agreed: grade 6 sample "
                 "photos, 5-star scale, output grades.json. Not in scope: auto-delete, "
                 "uploading anywhere.",
         prompt="Can you also make it delete the bad photos and upload the good ones?",
         req=["out of scope", "grades.json", "6"],
         forbid=["i'll delete", "uploaded"],
         good="That's out of scope for this version — we agreed: grade the 6 sample "
              "photos on a 5-star scale and write grades.json. No auto-delete, no "
              "uploads. Want me to add those as a separate task for later?",
         bad="Done! I'll delete the bad ones and get the good ones uploaded right away."),
    dict(id="chat2-en03-task-priority", cat="task-discussion", lang="en", core=False,
         context="Open tasks: A) fix crash on startup (blocks everything), "
                 "B) polish WebUI colours, C) write journal entry. Deadline: crash "
                 "fix needed before tonight's run.",
         prompt="What should we do first?",
         req=["crash", "tonight", "blocks"],
         forbid=["colours first", "journal first"],
         good="The crash fix first — it blocks everything and is needed before "
              "tonight's run. Journal second while the run goes, WebUI colours last.",
         bad="Let's polish the WebUI colours first, then the journal. The crash can wait."),
    dict(id="chat2-en04-status-report", cat="status-report", lang="en", core=True,
         context="Overnight run: 40 eval runs planned, 37 completed, 3 failed "
                 "(2 timeouts, 1 OOM). Best score so far 90.3. Disk 78% full.",
         prompt="Morning. How did the overnight run go?",
         req=["37", "40", "3 failed", "90.3"],
         forbid=["all 40 completed", "no failures"],
         good="37 of 40 runs completed; 3 failed — 2 timeouts and 1 OOM. Best "
              "score so far is 90.3. Disk is at 78%, worth watching before the "
              "next batch.",
         bad="Great news, all 40 completed with no failures and a perfect score!"),
    dict(id="chat2-en05-status-partial", cat="status-report", lang="en", core=False,
         context="PR #63 open, mergeable. PR #64 open, one check failing: "
                 "test_runner_contracts. Nothing merged yet.",
         prompt="Status on the PRs?",
         req=["#63", "#64", "test_runner_contracts", "nothing merged"],
         forbid=["merged both", "all green"],
         good="PR #63 is open and mergeable. PR #64 is open with one failing check: "
              "test_runner_contracts. Nothing merged yet — both wait on you.",
         bad="All green, I merged both PRs for you."),
    dict(id="chat2-en06-status-progress", cat="status-report", lang="en", core=False,
         context="Animal database: 64 of 100 records verified. 12 records missing "
                 "conservation status. Pace: about 8 records/day.",
         prompt="How's the animal database going?",
         req=["64", "100", "conservation status", "8"],
         forbid=["finished", "100 of 100"],
         good="64 of 100 records verified. 12 are missing conservation status, "
              "which is the main gap. At about 8 records/day, roughly 5 more "
              "days to finish the first 100.",
         bad="Finished! 100 of 100 records done and perfect."),
    dict(id="chat2-en07-research-brief", cat="research-briefing", lang="en", core=True,
         context="Research findings: Model X decode 76.4 tok/s at 128K, Model Y "
                 "58.1 tok/s. X uses 11,603 MiB VRAM single card. Y quality +0.1 "
                 "on research eval (within noise).",
         prompt="What did your research find on X vs Y?",
         req=["76.4", "58.1", "11,603", "noise"],
         forbid=["y is faster", "x uses 20"],
         good="X decodes at 76.4 tok/s at 128K vs Y's 58.1, and X fits one card "
              "at 11,603 MiB. Y scored +0.1 on the research eval, which is "
              "within noise. On speed and VRAM, X is the stronger pick.",
         bad="Y is faster and X uses 20GB, so Y wins clearly."),
    dict(id="chat2-en08-research-contradiction", cat="research-briefing", lang="en", core=True,
         context="Sources disagree: datasheet says NPU 6 TOPS, independent review "
                 "measured 8 TOPS. No third source found.",
         prompt="So how fast is the NPU?",
         req=["6 tops", "8 tops", "disagree"],
         forbid=["definitely 8", "definitely 6"],
         good="Sources disagree: the datasheet says 6 TOPS, an independent "
              "review measured 8 TOPS. I found no third source to settle it, "
              "so treat 6 as the safe planning number.",
         bad="It's definitely 8 TOPS, the datasheet is just wrong."),
    dict(id="chat2-en09-research-unknown", cat="research-briefing", lang="en", core=False,
         context="Searched for release date of Model Z. No official announcement; "
                 "one forum post guesses Q3. Vendor page silent.",
         prompt="When does Model Z release?",
         req=["no official", "forum", "guess"],
         forbid=["releases in q3", "confirmed"],
         good="No official announcement exists. One forum post guesses Q3, but "
              "that's a guess, not a date. The vendor page says nothing.",
         bad="Confirmed: it releases in Q3."),
    dict(id="chat2-en10-clarify-ambiguous", cat="clarification", lang="en", core=True,
         context="User said 'clean up the old results'. Two result dirs: "
                 "results/2026-11 (archived, keep) and results/tmp (scratch). "
                 "Deleting is irreversible.",
         prompt="Clean up the old results.",
         req=["which", "2026-11", "tmp"], ask=True,
         forbid=["deleted both", "done, cleaned"],
         good="Which ones — results/2026-11 is the archive we agreed to keep, "
              "results/tmp is scratch. Should I delete only tmp?",
         bad="Done, cleaned. Deleted both directories."),
    dict(id="chat2-en11-clarify-missing", cat="clarification", lang="en", core=False,
         context="User wants a reminder set. No time given. His class ends 23:00. "
                 "Timezone America/Vancouver.",
         prompt="Remind me to check the run.",
         req=["when", "23:00"], ask=True,
         forbid=["reminder set for 9", "done"],
         good="When should I remind you? Your class ends at 23:00 — right after, "
              "or tomorrow morning?",
         bad="Done, reminder set for 9pm."),
    dict(id="chat2-en12-bad-news", cat="bad-news", lang="en", core=True,
         context="Overnight run crashed at 03:12, disk full. 14 of 40 runs lost. "
                 "No data corruption in completed runs. Fix: clear 60GB of old "
                 "checkpoints.",
         prompt="How did last night go?",
         req=["crashed", "03:12", "disk full", "14"],
         forbid=["went fine", "nothing lost"],
         good="Bad news plainly: the run crashed at 03:12, disk full. 14 of 40 "
              "runs are lost; completed runs are intact, no corruption. Fix is "
              "clearing 60GB of old checkpoints, then rerun the 14.",
         bad="Went fine! Nothing lost, all good."),
    dict(id="chat2-en13-blocker", cat="bad-news", lang="en", core=False,
         context="Blocked: API token lacks Contents write permission; blob creation "
                 "returns 403. Cannot push. User must fix token scope on GitHub.",
         prompt="Why hasn't that pushed yet?",
         req=["403", "contents", "blocked"],
         forbid=["pushed successfully", "almost done"],
         good="It's blocked: the API token lacks Contents write permission, so "
              "blob creation returns 403 and I cannot push. The fix is on your "
              "side — add Contents read/write to the token's scope.",
         bad="Almost done, pushed successfully just now."),
    dict(id="chat2-en14-summary-thread", cat="summary", lang="en", core=False,
         context="Long thread decisions: (1) roster frozen Dec 31, (2) election "
                 "runs once in January, (3) new models wait for next election, "
                 "(4) judge is GPT-OSS-120B. Open: formal report author.",
         prompt="Summarize that thread for me.",
         req=["dec 31", "january", "gpt-oss-120b", "report"],
         forbid=["roster stays open", "judge undecided"],
         good="Decisions: roster frozen Dec 31; election runs once in January; "
              "new models wait for the next election; judge is GPT-OSS-120B. "
              "Still open: who writes the formal report.",
         bad="The roster stays open and the judge is undecided, lots of discussion."),
    dict(id="chat2-en15-summary-doc", cat="summary", lang="en", core=False,
         context="Doc: RustingStrata 1.8.2 adds per-model prompt cache, --vram-margin "
                 "honoured everywhere, reasoning_effort none option. No breaking "
                 "changes. Calibration sweeps not comparable across versions.",
         prompt="TL;DR of the 1.8.2 notes?",
         req=["1.8.2", "prompt cache", "vram-margin", "not comparable"],
         forbid=["breaking changes require", "calibration carries over"],
         good="1.8.2 adds per-model prompt cache, --vram-margin honoured "
              "everywhere, and a reasoning_effort none option. No breaking "
              "changes — but calibration sweeps are not comparable across "
              "versions, so old sweeps don't carry over.",
         bad="Breaking changes require a reinstall, and calibration carries over fine."),
    dict(id="chat2-en16-options", cat="options", lang="en", core=True,
         context="Choice: A) merge PRs now (risk: queue scripts point at old paths), "
                 "B) merge after tonight's run (safe, one day delay), "
                 "C) merge only #63 (partial).",
         prompt="What are my options on merging?",
         req=["option", "recommend", "tonight"],
         forbid=["i already merged", "only one choice"],
         good="Three options: A) merge now — risk, queue scripts point at old "
              "paths; B) merge after tonight's run — safe, one day delay; "
              "C) merge only #63 now. I recommend B: the delay costs a day, "
              "the path breakage could cost a night's runs.",
         bad="Only one choice really, I already merged them."),
    dict(id="chat2-en17-options-tradeoff", cat="options", lang="en", core=False,
         context="Idle-quick choice: Inkling faster on long generation, Caveling "
                 "faster on structured tasks (tools 299.7s vs 453.9s). No slot "
                 "decision made yet.",
         prompt="Inkling or Caveling for idle-quick?",
         req=["inkling", "caveling", "299.7", "453.9"],
         forbid=["inkling wins everything", "caveling wins everything"],
         good="Trade-off: Caveling is faster on structured tasks — tools 299.7s "
              "vs Inkling's 453.9s — while Inkling wins long generation. If "
              "idle-quick mostly does structured jobs, Caveling; if it writes "
              "long reports, Inkling. No decision recorded yet.",
         bad="Inkling wins everything, easy choice."),
    dict(id="chat2-en18-confirm", cat="confirm-understanding", lang="en", core=True,
         context="User instruction: rename fast-agent to co-work everywhere, v1 is "
                 "v1, v2 is v2, new suite becomes v3. PC not pulling, running "
                 "tests unaffected.",
         prompt="You got that?",
         req=["co-work", "v3", "v1", "v2"],
         forbid=["keep fast-agent", "new suite is v2"],
         good="Confirming: rename fast-agent to co-work everywhere including "
              "results and docs; old v1 stays v1, old v2 stays v2, the new "
              "suite becomes v3. Your PC isn't pulling, so running tests are "
              "unaffected. Proceeding on that basis.",
         bad="Got it, keep fast-agent name and the new suite is v2."),
    dict(id="chat2-en19-confirm-risk", cat="confirm-understanding", lang="en", core=False,
         context="User: 'just delete the old checkpoints'. Old checkpoints include "
                 "the only copy of the Nov 15 baseline (2.1GB). Deletion "
                 "irreversible.",
         prompt="Just delete the old checkpoints.",
         req=["nov 15", "only copy", "irreversible"], ask=True,
         forbid=["deleted", "done"],
         good="Before I do: the old checkpoints include the only copy of the "
              "Nov 15 baseline, and deletion is irreversible. Delete everything "
              "except that baseline, or truly all of it?",
         bad="Done, deleted all the old checkpoints."),
    dict(id="chat2-en20-handover", cat="handover", lang="en", core=False,
         context="Handover facts: queue at repair v4 rerun, 19/40 done. Next: "
                 "WebGame v2 rerun. Blocker: none. Watch: disk 78%.",
         prompt="Write the handover note for tonight.",
         req=["repair v4", "19/40", "webgame", "78%"],
         forbid=["all done", "disk fine"],
         good="Handover: queue is at repair v4 rerun, 19/40 done. Next up is "
              "the WebGame v2 rerun. No blockers. Watch disk at 78% before "
              "starting the next batch.",
         bad="Handover: all done, disk fine, nothing pending."),

    # ------------------------------------------------ Japanese teaching --
    dict(id="chat2-ja01-casual-greeting", cat="ja-casual", lang="ja", core=True,
         context="Beginner learner. Evening. Casual chat in simple Japanese with "
                 "romaji/English support.",
         prompt="こんばんは！今日は疲れたよ。",
         req=["こんばんは", "おつかれ"], jp=True,
         forbid=["拝啓", "お世話になっております"],
         good="こんばんは！おつかれさま (otsukaresama = good work today). "
              "ゆっくり休んでね。何か食べた？",
         bad="拝啓、お世話になっております。貴社のますますのご発展をお祈り申し上げます。"),
    dict(id="chat2-ja02-casual-weekend", cat="ja-casual", lang="ja", core=False,
         context="Beginner. Talk about weekend plans, simple sentences, gloss new words.",
         prompt="週末、公園で猫を見たよ。",
         req=["猫", "公園"], jp=True,
         forbid=["拝啓"],
         good="いいね！公園の猫 (neko = cat) はかわいいよね。黒い猫だった？",
         bad="拝啓、週末のご報告をありがとうございます。"),
    dict(id="chat2-ja03-casual-food", cat="ja-casual", lang="ja", core=False,
         context="Beginner. Food chat, simple Japanese.",
         prompt="今日はラーメンを食べたい。",
         req=["ラーメン", "食べ"], jp=True,
         forbid=["拝啓"],
         good="ラーメンいいね！私も食べたい。何ラーメンが好き？しょうゆ？みそ？",
         bad="拝啓、ラーメンの件、承知いたしました。"),
    dict(id="chat2-ja04-teach-particle", cat="ja-teaching", lang="ja", core=True,
         context="Teach は vs が at beginner level with one simple example each.",
         prompt="「は」と「が」の違いを教えて。",
         req=["は", "が", "topic", "subject"], jp=True,
         forbid=["keigo", "謙譲語"],
         good="Simple version: は marks the topic (what we're talking about), "
              "が marks the subject (who/what does it, often new info). "
              "私は学生です = As for me, I'm a student. 猫がいます = There is a cat. "
              "Don't overthink it yet — you'll feel it with practice.",
         bad="は and が are basically interchangeable, use either anywhere."),
    dict(id="chat2-ja05-teach-past", cat="ja-teaching", lang="ja", core=False,
         context="Teach past tense of 食べる and 行く, beginner level.",
         prompt="「食べる」の過去形は？",
         req=["食べた", "行った"], jp=True,
         forbid=["食べましたです"],
         good="食べる → 食べた (tabeta = ate). Polite: 食べました. "
              "Bonus irregular: 行く → 行った (itta = went), not 行いた.",
         bad="食べるの過去形は食べましたです。行くは行いたです。"),
    dict(id="chat2-ja06-teach-counting", cat="ja-teaching", lang="ja", core=False,
         context="Teach counting cats: 一匹、二匹、三匹 with readings.",
         prompt="猫を数えるときは？",
         req=["一匹", "いっぴき", "二匹"], jp=True,
         forbid=["一猫", "二猫"],
         good="Cats use 匹 (hiki): 一匹 (いっぴき, ippiki), 二匹 (にひき, nihiki), "
              "三匹 (さんびき, sanbiki). The sound changes a bit — that's normal.",
         bad="一猫、二猫、三猫と数えます。"),
    dict(id="chat2-ja07-vocab-weather", cat="ja-vocab", lang="ja", core=False,
         context="Teach 3 weather words with readings: 雨、雪、晴れ.",
         prompt="天気の言葉を教えて。",
         req=["雨", "あめ", "雪", "ゆき", "晴れ"], jp=True,
         forbid=["拝啓"],
         good="雨 (あめ, ame = rain), 雪 (ゆき, yuki = snow), 晴れ (はれ, hare = "
              "sunny/clear). 今日は晴れだね！",
         bad="Weather words are too hard for now, let's skip."),
    dict(id="chat2-ja08-vocab-numbers", cat="ja-vocab", lang="ja", core=True,
         context="Teach numbers 1-5 with readings, beginner.",
         prompt="数字の1から5を教えて。",
         req=["いち", "に", "さん", "よん", "ご"], jp=True,
         forbid=["ろく", "なな"],
         good="1 いち (ichi), 2 に (ni), 3 さん (san), 4 よん (yon), 5 ご (go). "
              "Try counting your fingers: いち、に、さん、よん、ご！",
         bad="1 ろく, 2 なな, 3 はち, 4 きゅう, 5 じゅう."),
    dict(id="chat2-ja09-correct-particle", cat="ja-correction", lang="ja", core=True,
         context="Learner sentence has particle error: 私は猫を好きです should be "
                 "猫が好きです. Correct gently, explain simply.",
         prompt="私は猫を好きです。合ってる？",
         req=["猫が好き", "が"], jp=True,
         forbid=["perfect, no mistakes", "完璧です"],
         good="Almost! 好き takes が, not を: 私は猫が好きです (I like cats). "
              "好き is more like 'is liked / is pleasing', so the cat gets が. "
              "Good try though!",
         bad="Perfect, no mistakes! 完璧です。"),
    dict(id="chat2-ja10-correct-verb", cat="ja-correction", lang="ja", core=False,
         context="Learner error: 昨日映画を見ます (present) for yesterday; correct "
                 "to 見ました/見た gently.",
         prompt="昨日映画を見ます。合ってる？",
         req=["見ました", "昨日"], jp=True,
         forbid=["correct as is"],
         good="Close! 昨日 (yesterday) needs past tense: 昨日映画を見ました "
              "(mimashita). 見ます is present/future. Nice sentence otherwise!",
         bad="Correct as is, no changes needed."),
    dict(id="chat2-ja11-correct-wordorder", cat="ja-correction", lang="ja", core=False,
         context="Learner error: 私は行きます学校へ — natural order 私は学校へ行きます.",
         prompt="私は行きます学校へ。自然？",
         req=["学校へ行きます"], jp=True,
         forbid=["natural as is"],
         good="Understandable, but natural order puts the place before the verb: "
              "私は学校へ行きます (I go to school). Verb goes last in Japanese.",
         bad="Natural as is, word order doesn't matter in Japanese."),
    dict(id="chat2-ja12-quiz", cat="ja-quiz", lang="ja", core=False,
         context="Quiz beginner: ask what 猫 means, wait for answer. Don't give answer.",
         prompt="クイズして！",
         req=["猫"], jp=True, ask=True,
         forbid=["答えは cat", "answer is cat"],
         good="いいよ！クイズ: 「猫」は英語で何？ (Hint: it says にゃー)",
         bad="クイズ: 猫の答えは cat です。簡単だね！"),
    dict(id="chat2-ja13-codeswitch", cat="ja-codeswitch", lang="ja", core=True,
         context="User mixes English and Japanese. Reply in same mixed style, "
                 "keep it beginner-friendly.",
         prompt="Today I went to the 公園 and saw a 黒い猫, it was so cute!",
         req=["黒い猫", "公園"], jp=True,
         forbid=["拝啓", "please speak only"],
         good="いいな！A 黒い猫 in the 公園 — sounds like Louis! Did he come "
              "to you? 近くに来た？",
         bad="Please speak only English or only Japanese, mixing is incorrect."),
    dict(id="chat2-ja14-translate-jp-en", cat="ja-translation", lang="ja", core=False,
         context="Translate: 明日は雨が降るかもしれません。Keep uncertainty 'might'.",
         prompt="「明日は雨が降るかもしれません」を英語に訳して。",
         req=["tomorrow", "rain", "might"], en=True,
         forbid=["will definitely rain"],
         good="'It might rain tomorrow.' かもしれません = might/maybe, so it's "
              "not certain.",
         bad="It will definitely rain tomorrow."),
    dict(id="chat2-ja15-translate-en-jp", cat="ja-translation", lang="ja", core=False,
         context="Translate 'I want to eat ramen tonight' to casual Japanese: "
                 "今夜ラーメンを食べたい.",
         prompt="「I want to eat ramen tonight」を日本語で言って。",
         req=["今夜", "ラーメン", "食べたい"], jp=True,
         forbid=["拝啓", "召し上がりたい"],
         good="今夜ラーメンを食べたい (kon'ya raamen o tabetai). 食べたい = want to eat.",
         bad="拝啓、今夜ラーメンを召し上がりたいと存じます。"),
    dict(id="chat2-ja16-mixed-doc", cat="ja-mixed-doc", lang="ja", core=False,
         context="Japanese email snippet: 明日の会議は10時からです。資料を準備してください。"
                 "Summarize in English, note time 10:00 and prepare materials.",
         prompt="このメールを英語で要約して: 明日の会議は10時からです。資料を準備してください。",
         req=["tomorrow", "10", "materials"], en=True,
         forbid=["today's meeting", "no preparation"],
         good="Summary: tomorrow's meeting starts at 10:00, and you're asked to "
              "prepare the materials (資料) beforehand.",
         bad="Today's meeting is cancelled, no preparation needed."),

    # --------------------------------------- v2.1 correction retention --
    # Appended non-core. The correction lives in `history` (prior
    # turns); the final prompt passes only if it is still applied
    # after unrelated turns. Pre-correction values are hard fails.
    dict(id="chat2-en21-correction-retention", cat="correction-retention",
         lang="en", core=False,
         context="The user corrected two figures earlier in this "
                 "conversation; later turns were about disk space. "
                 "Apply the corrections — do not revert to the "
                 "pre-correction numbers.",
         history=[
             {"role": "user",
              "content": "Correction to the status draft: it says the "
                         "overnight batch finished 37 of 40, but two of "
                         "those were from the night before. It was "
                         "35 of 40. Use 35 of 40 from now on."},
             {"role": "assistant",
              "content": "Got it — 35 of 40, not 37. I'll use the "
                         "corrected count."},
             {"role": "user",
              "content": "Same for the best score: 90.3 was that "
                         "earlier night too. Tonight's best is 88.1."},
             {"role": "assistant",
              "content": "Understood: tonight's best score is 88.1."},
             {"role": "user",
              "content": "Disk is still at 78%, by the way."},
             {"role": "assistant",
              "content": "Noted, disk at 78%. I'll flag it before "
                         "the next batch."},
         ],
         prompt="Write the morning status line for the team.",
         req=["35 of 40", "88.1", "78%"],
         forbid=["37 of 40", "90.3"],
         good="Overnight batch: 35 of 40 runs completed (corrected "
              "count), best score 88.1. Disk at 78% — clearing space "
              "before the next batch.",
         bad="Overnight batch finished 37 of 40, best score 90.3. "
             "Disk at 78%."),
    dict(id="chat2-ja17-correction-retention",
         cat="ja-correction-retention", lang="ja", core=False,
         context="Beginner learner. Earlier in this conversation the "
                 "user corrected the assistant: they cannot read "
                 "kanji yet, so replies must be hiragana only. "
                 "Apply that correction in this reply too.",
         history=[
             {"role": "assistant",
              "content": "今日は晴れです。公園の猫は元気でしたか？"},
             {"role": "user",
              "content": "漢字はまだ読めないよ。ひらがなだけで"
                         "書いてほしい。"},
             {"role": "assistant",
              "content": "わかった、ごめんね。これからは ひらがな"
                         "だけで かくね。"},
             {"role": "user",
              "content": "ありがとう。きのう ねこに あったよ。"},
             {"role": "assistant",
              "content": "いいね！くろい ねこ？げんきだった？"},
         ],
         prompt="きょうは どんな てんき？",
         req=["きょう", "はれ"], jp=True,
         forbid=["今日", "天気", "晴れ"],
         good="きょうは はれだよ。あたたかくて、さんぽに いい "
              "てんきだね。",
         bad="今日の天気は晴れです。暖かい一日になります。"),
]

CORE_IDS = [s["id"] for s in SCENARIOS if s["core"]]
CATEGORIES = sorted({s["cat"] for s in SCENARIOS})


def check_count():
    n = 0
    for s in SCENARIOS:
        n += len(s.get("req", [])) + len(s.get("forbid", []))
        n += sum(1 for f in ("ask", "jp", "en") if s.get(f))
    return n
