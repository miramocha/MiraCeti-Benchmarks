"""Example requests per tool for the embedding bench (#13), from gen_tool_queries.py on 2026-11-28.

qwen3.5-4b wrote them from each tool's name and description alone, before any embedding run. Frozen: do
not edit or regenerate for a rerun.
"""

QUERIES: dict[str, dict[str, list[str]]] = {
    "current_time": {
        "en": [
            "What time is it right now?",
            "How many hours ahead of UTC are we?",
            "Give me the current date and day."
        ],
        "ja": [
            "今時刻はいつですか？",
            "UTC より何時間前ですか？",
            "今の日付と曜日は何ですか？"
        ]
    },
    "schedule_create": {
        "en": [
            "Set a reminder for me to take a break in ten minutes.",
            "Please tell me to start my morning workout at 7 AM tomorrow.",
            "Every half hour, remind me to drink some water."
        ],
        "ja": [
            "10 分後に休憩するよう教えて。",
            "明日朝 7 時に朝の運動を始めるように設定して。",
            "30 分に一度、水を飲むように思い出させて。"
        ]
    },
    "schedule_list": {
        "en": [
            "What's on my calendar for tomorrow?",
            "When is my next appointment?",
            "Show me all the upcoming tasks."
        ],
        "ja": [
            "明日予定は何ですか？",
            "次のお約束はいつですか？",
            "今後の予定を教えてください。"
        ]
    },
    "schedule_cancel": {
        "en": [
            "I need to cancel my appointment at noon.",
            "Can you take out that scheduled task for me?",
            "Please remove the job I set up yesterday."
        ],
        "ja": [
            "午前の予定をキャンセルしてください。",
            "先程登録したタスクを取り消していただけますか。",
            "昨日設定した作業を削除してください。"
        ]
    },
    "web_search": {
        "en": [
            "What are the latest news headlines about space exploration?",
            "How much does a round-trip ticket to Tokyo cost this week?",
            "Who won the tennis championship last night?"
        ],
        "ja": [
            "最近の宇宙探査に関するニュースはどんなことですか？",
            "今週東京への往復チケットの値段はいくらですか？",
            "昨夜のテニス大会で誰が優勝しましたか？"
        ]
    },
    "http_get": {
        "en": [
            "What's the latest news from the tech conference?",
            "Can you show me today's weather forecast for Tokyo?",
            "Tell me what happened in the last episode of that show."
        ],
        "ja": [
            "今日の天気予報を教えてください。",
            "最新のニュースは何ですか？",
            "そのドラマの最新エピソードの内容はどんなことでしたか？"
        ]
    },
    "music_play": {
        "en": [
            "Play something upbeat for my morning workout.",
            "I need some chill jazz to cook dinner to.",
            "Put on that playlist we made last week."
        ],
        "ja": [
            "朝のウォーキングに元気な曲を流して。",
            "料理をするのに落ち着いたジャズを再生して。",
            "先週作ったプレイリストを聴かせてくれ。"
        ]
    },
    "music_pause": {
        "en": [
            "Pause this song.",
            "Stop playing music for a moment.",
            "Resume the track I was listening to."
        ],
        "ja": [
            "この曲を一時停止して。",
            "音楽を一時的に止めておいて。",
            "また続きから再生してくれ。"
        ]
    },
    "music_skip": {
        "en": [
            "Skip to the next song.",
            "Go back to the previous track.",
            "Move forward in the playlist."
        ],
        "ja": [
            "次の曲へ飛ばしてください。",
            "前の曲に戻ってください。",
            "プレイリストを進めてください。"
        ]
    },
    "volume_set": {
        "en": [
            "Turn up the volume.",
            "Can you make it quieter?",
            "Set the volume to fifty."
        ],
        "ja": [
            "音声を大きくしてください。",
            "少し小さくしていいですか？",
            "音量を五十に設定してください。"
        ]
    },
    "lights_set": {
        "en": [
            "Turn off the lights in the living room.",
            "Set the bedroom lights to 50 percent brightness.",
            "Please switch on the kitchen lights."
        ],
        "ja": [
            "リビングの電気を消してください。",
            "寝室の明かりを半分くらいにしてください。",
            "キッチンのライトをつけてください。"
        ]
    },
    "lights_color": {
        "en": [
            "Turn my living room lights to blue.",
            "Set the bedroom lights to a warm yellow.",
            "Change the office lighting to bright white."
        ],
        "ja": [
            "リビングのライトを青にしてください。",
            "寝室の照明を暖かみのある黄色に変えてください。",
            "オフィスのライトを明るい白に設定してください。"
        ]
    },
    "thermostat_set": {
        "en": [
            "Set my thermostat to seventy-two degrees.",
            "Turn up the heat in here, please.",
            "I want the air conditioning down to sixty-five."
        ],
        "ja": [
            "室温を二十六度に設定してください。",
            "ここはもう少し暖かくしてね。",
            "エアコンを二十六度まで下げて。"
        ]
    },
    "door_lock": {
        "en": [
            "Lock the front door.",
            "Unlock my bedroom door.",
            "Please lock up for tonight."
        ],
        "ja": [
            "玄関のドアを閉めてください。",
            "寝室のロックを外してください。",
            "今夜は鍵を閉めておいてください。"
        ]
    },
    "vacuum_start": {
        "en": [
            "Start the vacuum now.",
            "Turn off the robot cleaner.",
            "Can you start cleaning?"
        ],
        "ja": [
            "ロボット掃除機を動かせ。",
            "掃除機の電源を切って。",
            "掃除機を起動してよ。"
        ]
    },
    "camera_snapshot": {
        "en": [
            "Take a picture of my living room.",
            "Can you capture what's happening in the kitchen right now?",
            "Please send me an image of the front door."
        ],
        "ja": [
            "リビングの写真を撮って。",
            "今キッチンで何があるか撮ってよ。",
            "玄関の写真を送って。"
        ]
    },
    "note_add": {
        "en": [
            "Add a reminder to call mom at six.",
            "Write down that I need to buy milk on the way home.",
            "Save this quick note about the meeting time change."
        ],
        "ja": [
            "お母さんに電話するのを忘れないようにメモして。",
            "帰りに牛乳を買うことを書き留めて。",
            "会議の時間変更について短くメモを保存して。"
        ]
    },
    "note_list": {
        "en": [
            "What notes have I saved?",
            "Show me my recent reminders.",
            "List all my saved ideas."
        ],
        "ja": [
            "保存したメモを教えてください。",
            "最近の予定リストを見せてください。",
            "私の保存済みのアイデアを列挙してください。"
        ]
    },
    "note_delete": {
        "en": [
            "Delete that note about my grocery list.",
            "Get rid of the old meeting notes I saved.",
            "Remove the entry for yesterday's birthday party."
        ],
        "ja": [
            "買い物リストのメモを消して。",
            "昨日の会議のメモを削除してくれ。",
            "先月の誕生日パーティの記録を消しなさい。"
        ]
    },
    "todo_add": {
        "en": [
            "Add a meeting at three o'clock.",
            "Remind me to call Mom later.",
            "Put 'buy milk' on the list."
        ],
        "ja": [
            "三時に会議をスケジュールしてください。",
            "後で母に電話することを思い出してください。",
            "牛乳を買うことをリストに加えてください。"
        ]
    },
    "todo_done": {
        "en": [
            "Mark that meeting for tomorrow as done.",
            "I finished reading chapter three, please update the list.",
            "Set this task to complete."
        ],
        "ja": [
            "明日のお仕事は完了とマークしてください。",
            "このタスクを終わりにしましたよ。",
            "リストからこれを外してください。"
        ]
    },
    "todo_list": {
        "en": [
            "Add 'buy groceries' to my list.",
            "Remove 'call mom' from today's tasks.",
            "What are the pending items on my todo list?"
        ],
        "ja": [
            "今日のタスクに「お買い物」を追加して。",
            "今日やるべきことリストから「母に電話する」を消してくれ。",
            "未完了の作業リストは何がある？"
        ]
    },
    "shopping_add": {
        "en": [
            "Add milk to my shopping list.",
            "Put groceries on the list for later.",
            "I need to buy bread, please add it."
        ],
        "ja": [
            "買い物リストに牛乳を追加してください。",
            "後で買う日用品をリストに入れてください。",
            "パンを買いたいのでリストに入れますか？"
        ]
    },
    "shopping_list": {
        "en": [
            "What do I need to buy for dinner tonight?",
            "Show me my grocery list.",
            "I forgot what's on the shopping list."
        ],
        "ja": [
            "今夜の夕食に何を買えばいいでしょうか。",
            "買い物リストを見せてください。",
            "買い物のリストが思い出せません。"
        ]
    },
    "calendar_add_event": {
        "en": [
            "Add a meeting with Sarah tomorrow at two.",
            "Schedule my dentist appointment for next Friday morning.",
            "Put a reminder to call Mom on Wednesday evening."
        ],
        "ja": [
            "明日午後二時にサライとの会議を予約して。",
            "来週金曜日の朝に歯医者に行きに行く予定を立てて。",
            "水曜日の夜に母に電話するのを思い出させるように設定して。"
        ]
    },
    "calendar_list": {
        "en": [
            "What's on my calendar today?",
            "Show me all my appointments for now.",
            "List everything scheduled in my day."
        ],
        "ja": [
            "今日の予定を教えてください。",
            "今日の日課をリストアップしてください。",
            "今の日程を全部教えてくれますか？"
        ]
    },
    "email_send": {
        "en": [
            "Send me an email to Sarah about our meeting.",
            "Could you forward this message to Mike?",
            "Email David the details of the new project."
        ],
        "ja": [
            "サリアに会議の件をメールで送って。",
            "このメッセージをマイクに転送して。",
            "新しいプロジェクトの詳細をデイブにメールで伝えなさい。"
        ]
    },
    "email_list": {
        "en": [
            "Show me my unread emails.",
            "What are the latest messages I haven't read?",
            "List my recent inbox."
        ],
        "ja": [
            "未読メールを教えてください。",
            "まだ読んでいない最新のメッセージは何ですか？",
            "最近の受信トレイを表示してください。"
        ]
    },
    "message_send": {
        "en": [
            "Hey, can you send this message to Sarah?",
            "Please tell Mike that I'll be late for the meeting.",
            "Could you forward this note to my boss?"
        ],
        "ja": [
            "さくらさんへこのメッセージを送って",
            "会議の遅刻についてマイクに伝えさせて",
            "上司にこのメモを転送して"
        ]
    },
    "call_start": {
        "en": [
            "Call Sarah now.",
            "Dial my mom.",
            "Ring John on speaker."
        ],
        "ja": [
            "サリアに電話して。",
            "お母さんに連絡するよ。",
            "ジョンをスピーカーで呼んでくれ。"
        ]
    },
    "contacts_find": {
        "en": [
            "Who is Sarah?",
            "I need to call John.",
            "What's Mike's phone number?"
        ],
        "ja": [
            "サライさんは誰ですか？",
            "ジョン君の電話番号を教えてください。",
            "マイクさんの住所はありますか？"
        ]
    },
    "translate_text": {
        "en": [
            "What does 'hello' mean in Spanish?",
            "Can you translate this email to French for me?",
            "I need to know how to say 'thank you' in Italian."
        ],
        "ja": [
            "スペイン語で「こんにちは」はどう言いますか？",
            "このメールをフランス語に翻訳していただけますか。",
            "イタリア語の「ありがとう」はどのように言うのでしょうか。"
        ]
    },
    "define_word": {
        "en": [
            "What does 'ephemeral' mean?",
            "I need to know the definition of 'ubiquitous'.",
            "Can you tell me what 'serendipity' means?"
        ],
        "ja": [
            "「一瞬」ってどういう意味ですか？",
            "「全知全能」の定義を教えてください。",
            "「不気味」の意味が知りたいです。"
        ]
    },
    "calculator": {
        "en": [
            "What's 15 times 8?",
            "Calculate my tip for a $40 bill at 20 percent.",
            "How much is twenty plus thirty?"
        ],
        "ja": [
            "15を8で割って答えを教えて",
            "40ドルの食事代に20パーセントのチップはいくらになるか計算して",
            "20と30を足した結果は何ですか"
        ]
    },
    "unit_convert": {
        "en": [
            "How many miles is that 5 kilometer run?",
            "Convert 20 pounds to kilograms for me.",
            "What's the speed in km/h if I'm going 60 mph?"
        ],
        "ja": [
            "5キロメートルをマイルに換算して",
            "20ポンドは何キログラムになるの？",
            "時速60マイルはキロ毎時何キロかな"
        ]
    },
    "currency_convert": {
        "en": [
            "What's the exchange rate from dollars to euros?",
            "I need to convert $50 into yen.",
            "How much is £20 in pounds?"
        ],
        "ja": [
            "ドルからユーロの為替レートはどれくらいですか？",
            "50 ドルを円に換算していただけますか。",
            "20 ポンドは何円になりますか？"
        ]
    },
    "dice_roll": {
        "en": [
            "Roll for initiative in this new combat encounter.",
            "Flip a coin to decide who goes first.",
            "Give me three random numbers between one and twenty."
        ],
        "ja": [
            "この戦闘で先攻を決めるためのダイスを振って。",
            "誰が先に動くかコインを投げよう。",
            "一つから二十までのランダムな数字を三つ教えて。"
        ]
    },
    "random_pick": {
        "en": [
            "Pick me something to eat for dinner.",
            "Choose a movie we can watch tonight.",
            "Give me a random song to listen to right now."
        ],
        "ja": [
            "今夜の夕食に何を食べようか、ランダムに選んで。",
            "今すぐ聴きたい曲を一つ教えて。",
            "今夜見たい映画を一つ選び出せ。"
        ]
    },
    "joke_tell": {
        "en": [
            "Tell me a joke.",
            "I need some laughter right now, give me one.",
            "What's the funniest thing you know?"
        ],
        "ja": [
            "面白い話を教えて。",
            "笑わせてくれよ。",
            "一番面白いエピソードを話して。"
        ]
    },
    "quote_daily": {
        "en": [
            "What's an inspiring quote for today?",
            "Give me a random inspirational quote.",
            "I need some daily motivation."
        ],
        "ja": [
            "今日のインスピレーションをくれる言葉は？",
            "今日の日付に合わせた名言を教えて。",
            "ちょっと励ましの言葉をください。"
        ]
    },
    "recipe_find": {
        "en": [
            "I need something quick for dinner tonight.",
            "Can you find a recipe that uses chicken?",
            "What's the best way to make pasta?"
        ],
        "ja": [
            "今夜の夕食に使えるレシピ教えて。",
            "鶏肉を使った料理のレシピがあるか探したい。",
            "パスタを作る簡単な方法を知りたい。"
        ]
    },
    "pantry_list": {
        "en": [
            "What do I have in my pantry?",
            "Show me what's stored in the pantry.",
            "List everything currently in the pantry."
        ],
        "ja": [
            "冷蔵庫やパントリーに何が入っているか教えて",
            "パントリーの在庫を教えてください",
            "今パントリーにあるものをリストアップして"
        ]
    },
    "habit_log": {
        "en": [
            "I did my morning run today.",
            "Just finished reading a chapter of that book I started last week.",
            "I meditated for ten minutes this morning."
        ],
        "ja": [
            "今朝のランニングを記録しました。",
            "先週から読み始めた本の一節を読み終えました。",
            "朝、十分間瞑想しました。"
        ]
    },
    "habit_stats": {
        "en": [
            "How many days in a row have I been drinking water?",
            "What's my longest streak for reading right now?",
            "Show me the stats on my morning exercise habit."
        ],
        "ja": [
            "水飲み続けて何日連続ですか？",
            "今の読書習慣の記録は何日ですか？",
            "朝の運動のステータスを見せてください。"
        ]
    },
    "mood_log": {
        "en": [
            "I'm feeling really anxious today.",
            "Just wanted to note that I had a great meeting.",
            "My mood is terrible, everything feels wrong."
        ],
        "ja": [
            "今日はすごく不安で、落ち着かない。",
            "今日、とても良い会議があったので記録しておきたい。",
            "気分が最悪で、何も楽しめない。"
        ]
    },
    "sleep_log": {
        "en": [
            "I went to bed at 10 PM.",
            "I woke up at 6 AM this morning.",
            "Please record my sleep from 9:30 PM until 7:00 AM."
        ],
        "ja": [
            "今夜、22時に寝ました。",
            "今朝は6時起床でした。",
            "9時半から7時まで眠っていたので記録してください。"
        ]
    },
    "podcast_play": {
        "en": [
            "Play the latest episode of The Daily.",
            "I want to listen to a new podcast about technology right now.",
            "Start playing an episode of my favorite show."
        ],
        "ja": [
            "今日一番新しいエピソードを再生して。",
            "テクノロジーの話をする最新のエピソードを聴いてほしい。",
            "好きなポッドキャストの最新エピソードを流して。"
        ]
    },
    "steps_today": {
        "en": [
            "How many steps did I take today?",
            "What's my step count for today?",
            "Did I reach my daily step goal?"
        ],
        "ja": [
            "今日の歩数はいくつですか？",
            "今日どれくらい歩いたんですか？",
            "今日の目標の歩数は達成できましたか？"
        ]
    },
    "photo_find": {
        "en": [
            "Show me pictures from last summer.",
            "I need to see what we did in Tokyo.",
            "Find my photos taken on the beach."
        ],
        "ja": [
            "去年の夏の写真を見せて。",
            "東京で撮った写真を探して。",
            "ビーチに行った時の写真を教えて。"
        ]
    },
    "photo_share": {
        "en": [
            "Hey, send this picture to my mom.",
            "Can you share a photo of our trip with Sarah?",
            "I need to forward this screenshot to the team chat."
        ],
        "ja": [
            "この写真、お母さんに送って。",
            "旅行の写真をサrah に共有して。",
            "チームチャットにスクリーンショットを転送して。"
        ]
    },
    "game_start": {
        "en": [
            "Let's play a quick word game.",
            "I'd like to try some trivia now.",
            "Can we start a little quiz?"
        ],
        "ja": [
            "ちょっと言葉のゲームをしよう。",
            "少しクイズをやってほしい。",
            "簡単なトリビア遊びは？"
        ]
    },
    "story_tell": {
        "en": [
            "Tell me a silly story about a cat who learns to fly.",
            "I need a calming tale for my little brother before bed.",
            "What's the funniest bedtime story you know?"
        ],
        "ja": [
            "寝る前に、空を飛ぶ猫の面白い話を読んでください。",
            "弟が眠れるように、静かな睡前のお話を教えてくれますか？",
            "一番面白い寝物語はなんですか？"
        ]
    },
    "poem_write": {
        "en": [
            "Write me a poem about the sound of rain on a window.",
            "I need a short poem to celebrate my dog's birthday.",
            "Compose something poetic about finding peace in a busy city."
        ],
        "ja": [
            "窓に落ちる雨の音を詠んだ短い詩を書いて",
            "私の愛犬の誕生日を祝う短歌を作ってほしい",
            "忙しい街の中で平和を見つけることについて、詩を書いて"
        ]
    },
    "drawing_make": {
        "en": [
            "Draw me a cat sitting on a windowsill.",
            "Sketch a sunset over the ocean for my notes.",
            "Make a quick doodle of a robot holding a coffee cup."
        ],
        "ja": [
            "窓辺に座っている猫を描いて。",
            "海の日没の風景をスケッチして。",
            "コーヒーカップを持ったロボットを簡単に描いて。"
        ]
    },
    "file_find": {
        "en": [
            "Where is my notes file?",
            "I need to find that report.",
            "Show me the document about the meeting."
        ],
        "ja": [
            "メモのファイルはどこにある？",
            "そのレポートを探して。",
            "会議に関するドキュメントを見せて。"
        ]
    },
    "app_open": {
        "en": [
            "Open my calendar.",
            "Launch Chrome.",
            "Start Spotify."
        ],
        "ja": [
            "カレンダーを開いて。",
            "Chrome を起動して。",
            "Spotify を立ち上げて。"
        ]
    },
    "screen_shot": {
        "en": [
            "What's on my screen right now?",
            "Show me what I'm looking at.",
            "Take a picture of this window."
        ],
        "ja": [
            "今の画面の写しを撮って",
            "今見ているものをスクリーンショットで",
            "このウィンドウの画像を"
        ]
    },
    "clipboard_read": {
        "en": [
            "What's on my clipboard?",
            "Show me what I copied.",
            "Paste this text for me."
        ],
        "ja": [
            "クリップボードに何が入っている？",
            "コピーした内容を教えて。",
            "このテキストを貼り付けてくれ。"
        ]
    },
    "battery_status": {
        "en": [
            "What's my battery level?",
            "How much charge is left on my devices?",
            "Check the power status of my phone and laptop."
        ],
        "ja": [
            "今のバッテリー残量はどれくらい？",
            "スマホとノートPCの電量状況教えて。",
            "両方の端末の電池がどのくらいあるか確認して。"
        ]
    },
    "wifi_status": {
        "en": [
            "What's my Wi-Fi signal strength?",
            "Is my internet connection working right now?",
            "Show me the name of my current network."
        ],
        "ja": [
            "今のWi-Fiの電波強さ教えて",
            "今、ネットは繋がってる？",
            "現在使っているWi-Fiの名前を言って"
        ]
    },
    "package_track": {
        "en": [
            "Where is my package?",
            "Can you check the status of my order?",
            "When will my delivery arrive?"
        ],
        "ja": [
            "私の荷物の現在地を教えてください。",
            "注文の追跡情報を教えてくれますか？",
            "いつ届くでしょうか？"
        ]
    },
    "expense_add": {
        "en": [
            "I spent $25 on lunch today.",
            "Add a coffee expense for $4.50.",
            "Log my grocery bill of $87."
        ],
        "ja": [
            "今日のランチ代を25ドル記録して。",
            "コーヒーの支出を4ドル50セント追加しよう。",
            "小売りの合計87ドルを登録してくれ。"
        ]
    },
    "budget_status": {
        "en": [
            "How much have I spent this month?",
            "What's my budget status for today?",
            "Am I over or under budget right now?"
        ],
        "ja": [
            "今月の予算执行情况はどうですか？",
            "この月は予算を超過していますか？",
            "今のところの支出状況教えて"
        ]
    },
    "plant_water_log": {
        "en": [
            "I just watered my succulent.",
            "My fern got a drink an hour ago.",
            "Log that the potted rose was watered."
        ],
        "ja": [
            "多肉植物を水やりしました。",
            "観葉植物に水をあげました。",
            "鉢植えのバラが水を飲んだことを記録してください。"
        ]
    },
    "pet_feed_log": {
        "en": [
            "I fed my dog for breakfast.",
            "It's time to feed the cat.",
            "Please record that I gave food to my pet."
        ],
        "ja": [
            "朝、犬に餌をあげました。",
            "猫の給餌を記録してください。",
            "ペットにおやつを食べさせたのでメモをお願いします。"
        ]
    },
    "journal_prompt": {
        "en": [
            "I need something to write about before bed.",
            "What's a good question for my evening journal?",
            "Give me an idea to reflect on tonight."
        ],
        "ja": [
            "寝る前に書くためのテーマをください。",
            "今夜の日記に使える質問はありますか？",
            "今日の振り返りに向けたアイデアを教えてください。"
        ]
    }
}
