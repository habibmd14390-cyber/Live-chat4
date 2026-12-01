# HIMEL MUSIC BOT — Full Source ZIP

এই ZIP আলাদা Music Bot এবং আপনার নিজের Telegram user account-কে voice player হিসেবে ব্যবহার করে। আগের `@HIMEL_TRADER_BDbot`-এর কোনো ফাইল এতে নেই।

## কমান্ড
- `/play <গানের নাম বা YouTube URL>` — গান খুঁজে ডাউনলোড করে চালায়
- `/pause`, `/resume`, `/skip`, `/stop`
- `/queue`, `/volume 1-200`, `/status`
- `/target -1001234567890` — শুধু private chat থেকে default target সেট (ঐচ্ছিক)

## প্রয়োজন
- নতুন BotFather bot token
- my.telegram.org/apps থেকে API_ID ও API_HASH
- নিজের Telegram account দিয়ে তৈরি Pyrogram session string
- Python 3.12+, Linux hosting ও FFmpeg
- target group-এ Voice Chat বা channel-এ Live Stream আগে থেকে চালু থাকতে হবে
- user account-কে target chat-এ যুক্ত করতে হবে এবং call-এ অংশ নেওয়ার permission থাকতে হবে

## Setup
1. ZIP extract করুন।
2. `.env.example` কপি করে `.env` করুন।
3. নতুন bot token, API_ID, API_HASH বসান।
4. `pip install -r requirements.txt` চালান।
5. `python generate_session.py` চালিয়ে নিজের Telegram নম্বর, OTP এবং প্রয়োজনে 2FA password দিয়ে login করুন।
6. তৈরি হওয়া session string `.env`-এর `USER_SESSION_STRING`-এ রাখুন।
7. `python bot.py` চালান।

## Hosting
Railway-তে Dockerfile deploy করুন। Environment Variables-এ BOT_TOKEN, API_ID, API_HASH, OWNER_ID, USER_SESSION_STRING এবং প্রয়োজনে TARGET_CHAT_ID দিন। `.env` বা session কখনো GitHub-এ আপলোড করবেন না। একই session দিয়ে একাধিক worker চালাবেন না।

## একাধিক গ্রুপে ব্যবহার (TARGET_CHAT_ID বারবার বদলাতে হবে না)
- `.env`-এ `TARGET_CHAT_ID=` ফাঁকা রাখুন।
- Music Bot-কে প্রতিটি পছন্দের গ্রুপে যোগ করুন।
- আপনার Telegram user account-টিকেও প্রতিটি গ্রুপে যোগ করুন; সেই account-ই voice chat-এ গান চালাবে।
- যে গ্রুপে গান চালাতে চান, সেই গ্রুপের Voice Chat আগে চালু করুন।
- ওই গ্রুপেই `/play song name` পাঠান। গান ওই গ্রুপেই চলবে।
- অন্য গ্রুপে চালাতে চাইলে সেখানেও একইভাবে `/play` পাঠান। `.env` সম্পাদনা বা Chat ID বদলানোর দরকার নেই।
- `/pause`, `/resume`, `/skip`, `/stop`, `/queue` এবং `/volume`-ও সংশ্লিষ্ট গ্রুপেই পাঠাবেন।
- Bot command ব্যবহার করতে পারবেন শুধু `OWNER_ID`-তে দেওয়া Owner account।
- Private chat থেকে কমান্ড দিলে ঐচ্ছিকভাবে `/target -100...` ব্যবহার করা যায়; একাধিক গ্রুপে ব্যবহারের জন্য এটি প্রয়োজন নেই।

## সীমাবদ্ধতা/নিরাপত্তা
- Bot API bot নিজে voice chat-এ ঢুকতে পারে না; এই package-এর MTProto user session-টি অংশগ্রহণ করে।
- এটি আগে থেকে চালু থাকা group voice chat/channel live-এ যুক্ত হয়ে stream করে; নিজে live শুরু করে না।
- Call join ও playback Telegram permissions, account status এবং PyTgCalls version compatibility-র ওপর নির্ভরশীল। নিজের test group-এ আগে পরীক্ষা করুন।
- শুধু নিজের বা ব্যবহারের অনুমতি থাকা অডিও ব্যবহার করুন; copyright ও platform terms মেনে চলুন।
- OTP, 2FA password, API Hash এবং session string কাউকে দেবেন না।

Official docs:
https://my.telegram.org/apps
https://github.com/pytgcalls/pytgcalls
https://pypi.org/project/py-tgcalls/
https://docs.pyrogram.org/
