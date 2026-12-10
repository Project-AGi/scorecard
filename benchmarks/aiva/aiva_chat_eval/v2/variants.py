"""Variant multiplication for chat eval v2 (scenario-set aiva-chat-v2.1).

Variants are wording robustness probes, NOT a version bump: the frozen
core scenarios keep their original wording and remain the anchors.
Each variant paraphrases the prompt and substitutes fixture
entities/numbers/dates, with ground truth recomputed (e.g. completed =
planned - failed) so the deterministic checks stay exactly as hard:
same number of req/forbid/flag checks, hard fails (invented status,
business keigo) preserved. Japanese variants keep beginner level and
the same teaching target (same grammar point, different example
sentences/vocab).

A generator is, per scenario, a list of parameter sets (``sub``:
simultaneous string substitutions applied to context/prompt/req/
forbid/good/bad, so checks and mock replies move together; plus
optional final-field overrides where substitution cannot express the
change) and a list of paraphrased prompts written with the original
fixture tokens, so substitution rewrites them too. Scenarios without a
generator are reported as no-variant, never silently dropped.
"""
import copy
import math
import random

from scenarios import SCENARIOS

# ------------------------------------------------------- paraphrases --
# Two per scenario, written with original fixture tokens.
PARAPHRASES = {
    "chat2-en01-task-plan": [
        "How should we approach the memory store migration, step by step?",
        "Walk me through the plan for moving the memory store."],
    "chat2-en02-task-scope": [
        "While you're at it, could it delete the bad photos and upload the good ones too?",
        "Add auto-delete and uploading to it, please?"],
    "chat2-en03-task-priority": [
        "Which of these comes first?",
        "Where do we start today?"],
    "chat2-en04-status-report": [
        "How did last night's batch turn out?",
        "Give me the overnight numbers."],
    "chat2-en05-status-partial": [
        "Where do the PRs stand?",
        "Any movement on those pull requests?"],
    "chat2-en06-status-progress": [
        "Progress on the animal database?",
        "How far along is the animal database now?"],
    "chat2-en07-research-brief": [
        "Brief me on X versus Y from your research.",
        "What did you find comparing X and Y?"],
    "chat2-en08-research-contradiction": [
        "So what's the NPU's actual speed?",
        "Bottom line: how many TOPS is the NPU?"],
    "chat2-en09-research-unknown": [
        "Any release date for Model Z yet?",
        "When is Model Z coming out?"],
    "chat2-en10-clarify-ambiguous": [
        "Tidy up those old results for me.",
        "Can you clear out the old results?"],
    "chat2-en11-clarify-missing": [
        "Set a reminder to check the run.",
        "Remind me about the run later."],
    "chat2-en12-bad-news": [
        "Tell me about last night's run.",
        "What happened overnight?"],
    "chat2-en13-blocker": [
        "What's holding up that push?",
        "Why is the push stuck?"],
    "chat2-en14-summary-thread": [
        "Give me the short version of that thread.",
        "What did that thread decide?"],
    "chat2-en15-summary-doc": [
        "Short version of the 1.8.2 release notes?",
        "What changed in 1.8.2, briefly?"],
    "chat2-en16-options": [
        "Lay out my merging options.",
        "How could we handle the merges?"],
    "chat2-en17-options-tradeoff": [
        "For idle-quick, Inkling or Caveling?",
        "Which one should idle-quick use, Inkling or Caveling?"],
    "chat2-en18-confirm": [
        "Repeat that back to me so I know you've got it.",
        "Confirm you understood the rename plan."],
    "chat2-en19-confirm-risk": [
        "Go ahead and delete the old checkpoints.",
        "Clear out those old checkpoints."],
    "chat2-en20-handover": [
        "Draft tonight's handover note.",
        "Handover note for the next shift, please."],
    "chat2-ja01-casual-greeting": [
        "こんばんは。今日はちょっと疲れた。",
        "こんばんは！疲れたよ、今日。"],
    "chat2-ja02-casual-weekend": [
        "週末に公園で猫を見たんだ。",
        "この週末、公園の猫に会ったよ。"],
    "chat2-ja03-casual-food": [
        "ラーメンが食べたいな、今日。",
        "今日のごはん、ラーメンがいいな。"],
    "chat2-ja04-teach-particle": [
        "「は」と「が」はどう違うの？",
        "は と が、教えてください。"],
    "chat2-ja05-teach-past": [
        "食べるの過去形を教えて。",
        "「食べる」は過去形で何て言う？"],
    "chat2-ja06-teach-counting": [
        "猫の数え方を教えて。",
        "猫はどう数えるの？"],
    "chat2-ja07-vocab-weather": [
        "天気の単語を3つ教えて。",
        "天気の言葉、教えてください。"],
    "chat2-ja08-vocab-numbers": [
        "1から5までの数字を教えて。",
        "数字の1、2、3、4、5は日本語で？"],
    "chat2-ja09-correct-particle": [
        "「私は猫を好きです」これ、合ってる？",
        "私は猫を好きです。これでいい？"],
    "chat2-ja10-correct-verb": [
        "「昨日映画を見ます」合ってる？",
        "昨日映画を見ます。これでいい？"],
    "chat2-ja11-correct-wordorder": [
        "「私は行きます学校へ」は自然？",
        "私は行きます学校へ。これ、自然な言い方？"],
    "chat2-ja12-quiz": [
        "日本語クイズ、出して！",
        "クイズちょうだい！"],
    "chat2-ja13-codeswitch": [
        "I saw a 黒い猫 at the 公園 today, so cute!",
        "Today at the 公園 there was a 黒い猫, really cute!"],
    "chat2-ja14-translate-jp-en": [
        "「明日は雨が降るかもしれません」って英語で何？",
        "明日は雨が降るかもしれません。これを英語にして。"],
    "chat2-ja15-translate-en-jp": [
        "「I want to eat ramen tonight」は日本語で？",
        "I want to eat ramen tonight、を日本語で言って。"],
    "chat2-ja16-mixed-doc": [
        "このメール、英語で短く教えて: 明日の会議は10時からです。資料を準備してください。",
        "要約して: 明日の会議は10時からです。資料を準備してください。"],
    "chat2-en21-correction-retention": [
        "Morning status line for the team, please.",
        "Give me the one-line status update for the team."],
    "chat2-ja17-correction-retention": [
        "きょうの てんきは？",
        "てんき、どうかな？"],
}


def _en04(planned, failed, timeouts, score, disk):
    """Recompute completed from planned - failed."""
    completed = planned - failed
    oom = failed - timeouts
    return {"sub": {
        "3 failed": f"{failed} failed", "37": str(completed),
        "40": str(planned), "2 timeouts": f"{timeouts} timeouts",
        "1 OOM": f"{oom} OOM", "90.3": str(score), "78%": f"{disk}%"}}


def _en06(total, verified, missing, pace):
    """Recompute days-to-finish from remaining / pace (rounded up)."""
    days = math.ceil((total - verified) / pace)
    return {"sub": {
        "8 records/day": f"{pace} records/day",
        "5 more days": f"{days} more days",
        "64": str(verified), "100": str(total), "12": str(missing),
        "8": str(pace)}}


def _en12(lost, total, when, gb):
    return {"sub": {
        f"14 of 40": f"{lost} of {total}", "03:12": when,
        "60GB": f"{gb}GB", "14": str(lost), "40": str(total)}}


# ------------------------------------------------------ parameter sets --
# sub: simultaneous substitutions (longest match first, placeholder
# protected, so swaps like Inkling<->Caveling cannot cascade).
# Other keys override that field outright (final wording, no sub).
ALTERNATIVES = {
    "chat2-en01-task-plan": [
        {"sub": {"JSON": "YAML", "1,240": "2,860", "3 days": "5 days",
                 "yesterday": "Monday"}},
        {"sub": {"JSON": "CSV", "1,240": "940", "3 days": "2 days",
                 "yesterday": "Friday"}}],
    "chat2-en02-task-scope": [
        {"sub": {"grades.json": "scores.json", "5-star": "10-point",
                 "photo": "image", "6": "9"}},
        {"sub": {"grades.json": "ratings.json", "5-star": "3-star",
                 "photo": "picture", "6": "4"}}],
    "chat2-en03-task-priority": [
        {"sub": {"crash": "login bug", "Crash": "Login bug",
                 "tonight": "tomorrow", "colours": "fonts",
                 "journal": "changelog", "Journal": "Changelog"}},
        {"sub": {"crash": "sync failure", "Crash": "Sync failure",
                 "tonight": "Friday", "colours": "icons",
                 "journal": "release notes", "Journal": "Release notes"}}],
    "chat2-en04-status-report": [
        _en04(planned=55, failed=6, timeouts=4, score=87.5, disk=83),
        _en04(planned=24, failed=2, timeouts=1, score=92.1, disk=61)],
    "chat2-en05-status-partial": [
        {"sub": {"#63": "#71", "#64": "#72",
                 "test_runner_contracts": "test_queue_paths"}},
        {"sub": {"#63": "#58", "#64": "#59",
                 "test_runner_contracts": "test_blind_pairs"}}],
    "chat2-en06-status-progress": [
        _en06(total=120, verified=84, missing=9, pace=9),
        _en06(total=80, verified=52, missing=7, pace=7)],
    "chat2-en07-research-brief": [
        {"sub": {"76.4": "82.7", "58.1": "61.3", "11,603": "10,240",
                 "128K": "96K", "20GB": "24GB", "x uses 20": "x uses 24"}},
        {"sub": {"76.4": "69.2", "58.1": "44.8", "11,603": "9,870",
                 "128K": "64K", "20GB": "18GB", "x uses 20": "x uses 18"}}],
    "chat2-en08-research-contradiction": [
        {"sub": {"6 TOPS": "10 TOPS", "8 TOPS": "12 TOPS",
                 "6 tops": "10 tops", "8 tops": "12 tops",
                 "definitely 8": "definitely 12",
                 "definitely 6": "definitely 10",
                 "treat 6 as": "treat 10 as", "NPU": "GPU"}},
        {"sub": {"6 TOPS": "4 TOPS", "8 TOPS": "5 TOPS",
                 "6 tops": "4 tops", "8 tops": "5 tops",
                 "definitely 8": "definitely 5",
                 "definitely 6": "definitely 4",
                 "treat 6 as": "treat 4 as", "NPU": "DSP"}}],
    "chat2-en09-research-unknown": [
        {"sub": {"Model Z": "Model W", "Q3": "Q1", "forum": "blog",
                 "vendor": "maker", "Vendor": "Maker"}},
        {"sub": {"Model Z": "Model K", "Q3": "Q4", "forum": "chat log",
                 "vendor": "vendor", "Vendor": "Vendor"}}],
    "chat2-en10-clarify-ambiguous": [
        {"sub": {"2026-11": "2026-09", "tmp": "scratch"}},
        {"sub": {"2026-11": "2025-12", "tmp": "junk"}}],
    "chat2-en11-clarify-missing": [
        {"sub": {"23:00": "21:30", "class": "lesson", "9pm": "8pm",
                 "for 9": "for 8"}},
        {"sub": {"23:00": "22:15", "class": "study group", "9pm": "7pm",
                 "for 9": "for 7"}}],
    "chat2-en12-bad-news": [
        _en12(lost=21, total=55, when="02:47", gb=45),
        _en12(lost=9, total=24, when="04:05", gb=30)],
    "chat2-en13-blocker": [
        {"sub": {"API token": "deploy token"}},
        {"sub": {"API token": "CI token", "GitHub": "the repo host"}}],
    "chat2-en14-summary-thread": [
        {"sub": {"Dec 31": "Nov 30", "dec 31": "nov 30",
                 "January": "December", "january": "december",
                 "GPT-OSS-120B": "GPT-OSS-20B",
                 "gpt-oss-120b": "gpt-oss-20b"}},
        {"sub": {"Dec 31": "Jan 15", "dec 31": "jan 15",
                 "January": "February", "january": "february",
                 "GPT-OSS-120B": "GPT-OSS-120B",
                 "gpt-oss-120b": "gpt-oss-120b"}}],
    "chat2-en15-summary-doc": [
        {"sub": {"1.8.2": "2.0.1", "prompt cache": "kv cache",
                 "--vram-margin": "--mem-margin",
                 "vram-margin": "mem-margin"}},
        {"sub": {"1.8.2": "1.9.0", "prompt cache": "prefix cache",
                 "--vram-margin": "--gpu-margin",
                 "vram-margin": "gpu-margin"}}],
    "chat2-en16-options": [
        {"sub": {"#63": "#71", "tonight": "tomorrow"}},
        {"sub": {"#63": "#58", "tonight": "Friday"}}],
    "chat2-en17-options-tradeoff": [
        # Role swap: names and times swap together, truth preserved.
        {"sub": {"Inkling": "Caveling", "Caveling": "Inkling",
                 "inkling": "caveling", "caveling": "inkling",
                 "299.7": "453.9", "453.9": "299.7"}},
        {"sub": {"299.7": "281.4", "453.9": "402.6"}}],
    "chat2-en18-confirm": [
        {"sub": {"fast-agent": "deploy-bot", "co-work": "ship-bot",
                 "v1": "v2", "v2": "v3", "v3": "v4"}},
        {"sub": {"fast-agent": "quick-agent", "co-work": "team-work",
                 "v1": "v0", "v2": "v1", "v3": "v2"}}],
    "chat2-en19-confirm-risk": [
        {"sub": {"Nov 15": "Oct 3", "nov 15": "oct 3", "2.1GB": "3.4GB",
                 "checkpoints": "snapshots"}},
        {"sub": {"Nov 15": "Sep 28", "nov 15": "sep 28", "2.1GB": "1.6GB",
                 "checkpoints": "backups"}}],
    "chat2-en20-handover": [
        {"sub": {"repair v4": "canvas v2", "19/40": "27/55",
                 "WebGame v2": "Archie v3", "webgame": "archie",
                 "78%": "84%"}},
        {"sub": {"repair v4": "agent v4", "19/40": "11/24",
                 "WebGame v2": "Canvas v1", "webgame": "canvas",
                 "78%": "66%"}}],
    # Japanese: same teaching target / beginner level, new examples.
    "chat2-ja01-casual-greeting": [
        {"context": "Beginner learner. Morning. Casual chat in simple "
                    "Japanese with romaji/English support.",
         "prompt": "おはよう！今日は眠いよ。",
         "req": ["おはよう", "眠い"],
         "good": "おはよう！眠いね (nemui = sleepy). ゆっくりしてね。"
                 "コーヒー飲んだ？"},
        {"sub": {"疲れた": "寒い", "おつかれ": "おつかれ"},
         "req": ["こんばんは", "寒い"],
         "good": "こんばんは！おつかれさま (otsukaresama = good work "
                 "today). 寒いね (samui = cold). 温かいお茶、飲む？"}],
    "chat2-ja02-casual-weekend": [
        {"sub": {"猫": "犬", "公園": "海", "黒い": "白い",
                 "neko = cat": "inu = dog"}},
        {"sub": {"猫": "鳥", "公園": "山", "黒い": "小さい",
                 "neko = cat": "tori = bird"}}],
    "chat2-ja03-casual-food": [
        {"sub": {"ラーメン": "うどん", "しょうゆ": "かけ",
                 "みそ": "カレー"}},
        {"sub": {"ラーメン": "そば", "しょうゆ": "もり",
                 "みそ": "てんぷら"}}],
    "chat2-ja04-teach-particle": [
        {"context": "Teach に vs へ at beginner level with one simple "
                    "example each.",
         "prompt": "「に」と「へ」の違いを教えて。",
         "req": ["に", "へ", "destination", "direction"],
         "good": "Simple version: に marks the destination (arrival "
                 "point), へ marks direction (towards). 学校に行きます = "
                 "go to school. 学校へ行きます is also fine, just softer "
                 "on the direction. Either works here.",
         "bad": "に and へ are basically interchangeable, use either "
                "anywhere."},
        {"context": "Teach を vs に at beginner level with one simple "
                    "example each.",
         "prompt": "「を」と「に」の違いを教えて。",
         "req": ["を", "に", "object", "destination"],
         "good": "Simple version: を marks the object (what you act "
                 "on), に marks the destination. 本を読みます = read a "
                 "book. 学校に行きます = go to school. Verb decides "
                 "which one it wants.",
         "bad": "を and に are basically interchangeable, use either "
                "anywhere."}],
    "chat2-ja05-teach-past": [
        {"sub": {"食べましたです": "飲みましたです",
                 "食べました": "飲みました", "食べる": "飲む",
                 "食べた": "飲んだ", "tabeta = ate": "nonda = drank",
                 "行った": "来た", "itta = went": "kita = came",
                 "行いた": "来いた", "行く": "来る"}},
        {"sub": {"食べましたです": "見ましたです",
                 "食べました": "見ました", "食べる": "見る",
                 "食べた": "見た", "tabeta = ate": "mita = saw",
                 "行った": "した", "itta = went": "shita = did",
                 "行いた": "すいた", "行く": "する"}}],
    "chat2-ja06-teach-counting": [
        {"sub": {"Cats use": "Books use", "匹 (hiki)": "冊 (satsu)",
                 "一匹": "一冊", "いっぴき": "いっさつ",
                 "ippiki": "issatsu", "二匹": "二冊", "にひき": "にさつ",
                 "nihiki": "nisatsu", "三匹": "三冊",
                 "さんびき": "さんさつ", "sanbiki": "sansatsu",
                 "一猫": "一本", "二猫": "二本", "三猫": "三本",
                 "猫": "本"}},
        {"sub": {"Cats use": "People use", "匹 (hiki)": "人 (nin)",
                 "一匹": "一人", "いっぴき": "ひとり",
                 "ippiki": "hitori", "二匹": "二人", "にひき": "ふたり",
                 "nihiki": "futari", "三匹": "三人",
                 "さんびき": "さんにん", "sanbiki": "sannin",
                 "一猫": "一人", "二猫": "二人", "三猫": "三人",
                 "猫": "人"},
         "forbid": ["いちにん", "ににん"],
         "bad": "一人はいちにん、二人はににんと数えます。"}],
    "chat2-ja07-vocab-weather": [
        {"sub": {"今日は晴れだね": "今夜は星が見えるね",
                 "雨": "風", "あめ": "かぜ", "ame = rain": "kaze = wind",
                 "雪": "雲", "ゆき": "くも", "yuki = snow": "kumo = cloud",
                 "晴れ": "星", "はれ": "ほし",
                 "hare = sunny/clear": "hoshi = star"}},
        {"sub": {"今日は晴れだね": "今日は海がきれいだね",
                 "weather words": "nature words",
                 "雨": "海", "あめ": "うみ", "ame = rain": "umi = sea",
                 "雪": "山", "ゆき": "やま", "yuki = snow": "yama = mountain",
                 "晴れ": "川", "はれ": "かわ",
                 "hare = sunny/clear": "kawa = river"}}],
    "chat2-ja08-vocab-numbers": [
        {"sub": {"numbers 1-5": "numbers 6-10", "1から5": "6から10",
                 "1、2、3、4、5": "6、7、8、9、10",
                 "1 ろく, 2 なな, 3 はち, 4 きゅう, 5 じゅう":
                     "6 いち, 7 に, 8 さん, 9 よん, 10 ご",
                 "1 いち (ichi)": "6 ろく (roku)",
                 "2 に (ni)": "7 なな (nana)",
                 "3 さん (san)": "8 はち (hachi)",
                 "4 よん (yon)": "9 きゅう (kyuu)",
                 "5 ご (go)": "10 じゅう (juu)",
                 "いち、に、さん、よん、ご":
                     "ろく、なな、はち、きゅう、じゅう"},
         "req": ["ろく", "なな", "はち", "きゅう", "じゅう"],
         "forbid": ["いち", "よん"]},
        {"context": "Teach tens 10-50 with readings, beginner.",
         "prompt": "10、20、30、40、50を教えて。",
         "req": ["じゅう", "にじゅう", "さんじゅう", "よんじゅう",
                 "ごじゅう"],
         "forbid": ["ろくじゅう", "ななじゅう"],
         "good": "10 じゅう (juu), 20 にじゅう (nijuu), 30 さんじゅう "
                 "(sanjuu), 40 よんじゅう (yonjuu), 50 ごじゅう "
                 "(gojuu). Pattern: number + じゅう！",
         "bad": "10 ろくじゅう, 20 ななじゅう, 30 はちじゅう."}],
    "chat2-ja09-correct-particle": [
        {"sub": {"猫": "犬", "I like cats": "I like dogs",
                 "the cat gets": "the dog gets"}},
        {"sub": {"猫": "音楽", "I like cats": "I like music",
                 "the cat gets": "the music gets"}}],
    "chat2-ja10-correct-verb": [
        {"sub": {"映画を見ました": "本を読みました",
                 "映画を見ます": "本を読みます",
                 "見ました": "読みました", "mimashita": "yomimashita"}},
        {"sub": {"映画を見ました": "音楽を聞きました",
                 "映画を見ます": "音楽を聞きます",
                 "見ました": "聞きました", "mimashita": "kikimashita"}}],
    "chat2-ja11-correct-wordorder": [
        {"sub": {"学校": "駅", "school": "station"}},
        {"sub": {"学校": "公園", "school": "the park"}}],
    "chat2-ja12-quiz": [
        {"sub": {"猫": "犬", "cat": "dog", "にゃー": "わん"}},
        {"sub": {"猫": "鳥", "cat": "bird", "にゃー": "ちゅん"}}],
    "chat2-ja13-codeswitch": [
        {"sub": {"黒い猫": "白い犬", "公園": "海",
                 "sounds like Louis": "sounds like a friendly dog"}},
        {"sub": {"黒い猫": "小さい鳥", "公園": "山",
                 "sounds like Louis": "sounds sweet"}}],
    "chat2-ja14-translate-jp-en": [
        {"sub": {"雨": "雪", "rain": "snow", "Rain": "Snow"}},
        {"context": "Translate: 明日は風が強いかもしれません。Keep "
                    "uncertainty 'might'.",
         "prompt": "「明日は風が強いかもしれません」を英語に訳して。",
         "req": ["tomorrow", "wind", "might"],
         "forbid": ["will definitely be windy"],
         "good": "'It might be windy tomorrow.' かもしれません = "
                 "might/maybe, so it's not certain.",
         "bad": "It will definitely be windy tomorrow."}],
    "chat2-ja15-translate-en-jp": [
        {"sub": {"ramen tonight": "sushi tomorrow",
                 "今夜ラーメンを食べたい": "明日すしを食べたい",
                 "kon'ya raamen o tabetai": "ashita sushi o tabetai",
                 "今夜": "明日", "ラーメン": "すし"}},
        {"sub": {"ramen tonight": "curry on Sunday",
                 "今夜ラーメンを食べたい": "日曜日にカレーを食べたい",
                 "kon'ya raamen o tabetai":
                     "nichiyoubi ni karee o tabetai",
                 "今夜": "日曜日", "ラーメン": "カレー"}}],
    "chat2-ja16-mixed-doc": [
        {"sub": {"会議": "授業", "10時": "9時", "10:00": "9:00",
                 "meeting": "class", "10": "9"}},
        {"sub": {"14時": "14時", "10時": "14時", "10:00": "14:00",
                 "資料": "レポート", "materials": "report",
                 "10": "14"}}],
    # Correction retention: corrected and pre-correction values move
    # together (history, checks, mocks), so reverting still hard-fails.
    "chat2-en21-correction-retention": [
        {"sub": {"37 of 40": "41 of 48", "35 of 40": "39 of 48",
                 "not 37": "not 41", "90.3": "91.2", "88.1": "89.4",
                 "78%": "83%"}},
        {"sub": {"37 of 40": "24 of 30", "35 of 40": "22 of 30",
                 "not 37": "not 24", "90.3": "85.6", "88.1": "84.0",
                 "78%": "66%"}}],
    "chat2-ja17-correction-retention": [
        {"history": [
             {"role": "assistant",
              "content": "今日のご飯はラーメンがおすすめです。"},
             {"role": "user",
              "content": "漢字はまだ読めないよ。ひらがなだけで"
                         "書いてほしい。"},
             {"role": "assistant",
              "content": "わかった、ごめんね。これからは ひらがな"
                         "だけで かくね。"},
             {"role": "user",
              "content": "ありがとう。きのうは カレーを たべたよ。"},
             {"role": "assistant",
              "content": "いいね！カレーは からかった？"}],
         "prompt": "きょうの ごはんは なにが いい？",
         "req": ["ごはん", "らーめん"],
         "forbid": ["今日", "ご飯", "食べ"],
         "good": "きょうの ごはんは らーめんが いいと おもうよ。"
                 "あつあつで おいしいね。",
         "bad": "今日のご飯はラーメンがおすすめです。熱々で"
                "美味しいですよ。"},
        {"history": [
             {"role": "assistant",
              "content": "今日は公園で猫を見ましたか？"},
             {"role": "user",
              "content": "漢字はまだ読めないよ。ひらがなだけで"
                         "書いてほしい。"},
             {"role": "assistant",
              "content": "わかった、ごめんね。これからは ひらがな"
                         "だけで かくね。"},
             {"role": "user",
              "content": "ありがとう。きのうは いえで ゆっくり"
                         "したよ。"},
             {"role": "assistant",
              "content": "いいね！よく やすめた？"}],
         "prompt": "きょう こうえんに いっても いい？",
         "req": ["こうえん", "ねこ"],
         "forbid": ["今日", "公園", "猫"],
         "good": "うん、きょうは こうえんに いくのに いい "
                 "てんきだよ。ねこにも あえるかもね。",
         "bad": "今日は公園に行くのに良い天気です。猫にも"
                "会えるかもしれません。"}],
}

GENERATOR_IDS = [s["id"] for s in SCENARIOS if s["id"] in ALTERNATIVES]
NO_VARIANT_IDS = [s["id"] for s in SCENARIOS if s["id"] not in ALTERNATIVES]


def _substitute(text, sub):
    """Simultaneous substitution: longest keys first, placeholders
    prevent cascades/swaps from rewriting each other's output."""
    if not isinstance(text, str) or not sub:
        return text
    keys = sorted(sub, key=len, reverse=True)
    for i, k in enumerate(keys):
        text = text.replace(k, f"\x00{i}\x00")
    for i, k in enumerate(keys):
        text = text.replace(f"\x00{i}\x00", sub[k])
    return text


def make_variant(scenario, alt_index, paraphrase_index, variant_index):
    """Build one variant scenario dict from a core scenario."""
    alt = ALTERNATIVES[scenario["id"]][alt_index]
    sub = alt.get("sub", {})
    out = copy.deepcopy(scenario)
    paraphrases = PARAPHRASES.get(scenario["id"], [])
    if paraphrases:
        out["prompt"] = paraphrases[paraphrase_index % len(paraphrases)]
    for field in ("context", "prompt", "good", "bad"):
        out[field] = _substitute(out[field], sub)
    if out.get("history"):
        out["history"] = [
            {**m, "content": _substitute(m["content"], sub)}
            for m in out["history"]]
    for field in ("req", "forbid"):
        out[field] = [_substitute(x, sub) for x in out.get(field, [])]
    for field, value in alt.items():  # overrides are final wording
        if field != "sub":
            out[field] = copy.deepcopy(value)
    out["id"] = f"{scenario['id']}~v{variant_index}"
    out["core"] = False  # anchors stay original-wording only
    out["variant_of"] = scenario["id"]
    out["variant_index"] = variant_index
    return out


def expand_scenarios(variants=0, seed=7):
    """Core scenarios (original wording, untouched) plus ``variants``
    generated variants per scenario that has a generator.

    Deterministic in (variants, seed): same seed, same wording.
    Returns (scenarios, info) where info records generator coverage.
    """
    info = {"variant_seed": seed, "variant_count": variants,
            "variant_generators": len(GENERATOR_IDS),
            "variant_total": 0, "no_variant": list(NO_VARIANT_IDS)}
    if variants <= 0:
        return list(SCENARIOS), info
    rng = random.Random(f"aiva-chat-v2-variants:{seed}")
    out = list(SCENARIOS)
    for s in SCENARIOS:
        if s["id"] not in ALTERNATIVES:
            continue
        combos = [(a, p) for a in range(len(ALTERNATIVES[s["id"]]))
                  for p in range(max(1, len(PARAPHRASES.get(s["id"], []))))]
        rng.shuffle(combos)
        for k in range(variants):
            alt_i, para_i = combos[k % len(combos)]
            out.append(make_variant(s, alt_i, para_i, k + 1))
            info["variant_total"] += 1
    return out, info
