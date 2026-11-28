"""Module-need lines for the embedding bench (#13), written on 2026-11-28 before any embedding run or ranking.

Every earlier bench line needs a real tool or none, so no run could measure recall for module tools. Each line here
needs one fake tool from the first 10 that fake_tools.fake_tools() returns, so the tool is offered at 16, 36 and 66
tools. Each line avoids its own tool's keywords, so strict narrowing cannot reach the tool and only a ranker or the
full list can. Other tools' keywords were not avoided; the offline pass reports any that match.

joke_tell was left out: "make me laugh" is a fair line for the companion to answer itself, so it would not score
cleanly as needing a tool.
"""

from __future__ import annotations

# tool name -> (English line, Japanese line)
MODULE: dict[str, tuple[str, str]] = {
    "todo_done": (
        "I already took out the trash, so tick that off.",
        "ゴミ出しはもう済んだから、チェック入れといて。",
    ),
    "email_list": (
        "Has anyone written to me since this morning?",
        "今朝から誰かから連絡届いてる？",
    ),
    "mood_log": (
        "Put down that I'm in a great place emotionally today.",
        "今日は落ち込んでるって残しておいて。",
    ),
    "thermostat_set": (
        "It's freezing in here, bump the room up to 23 degrees.",
        "暑すぎるから部屋を24度にして。",
    ),
    "podcast_play": (
        "Put on the newest show from that history audio series I follow.",
        "いつも聴いてる歴史の番組の最新回をかけて。",
    ),
    "sleep_log": (
        "I went to bed at 1 and got up at 7, record that.",
        "昨夜は1時に布団に入って7時に起きたって残しておいて。",
    ),
    "music_play": (
        "Put on some jazz for me.",
        "何かジャズかけて。",
    ),
    "note_list": (
        "Read back what I wrote down for myself earlier.",
        "前に書き留めたもの、全部読み上げて。",
    ),
    "calculator": (
        "What's 348 multiplied by 27?",
        "348かける27はいくつ？",
    ),
}
