import asyncio, json, logging, os
from collections import defaultdict, deque
from pathlib import Path
from dotenv import load_dotenv
from pyrogram import Client
from pytgcalls import PyTgCalls, filters as call_filters
from pytgcalls.types import MediaStream, StreamEnded
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from downloader import download_track

load_dotenv()
logging.basicConfig(level=os.getenv("LOG_LEVEL","INFO"), format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("himel-music")
BOT_TOKEN=os.getenv("BOT_TOKEN","").strip()
API_ID=int(os.getenv("API_ID","0") or 0)
API_HASH=os.getenv("API_HASH","").strip()
OWNER_ID=int(os.getenv("OWNER_ID","8350956429") or 0)
SESSION=os.getenv("USER_SESSION_STRING","").strip()
SESSION_NAME=os.getenv("SESSION_NAME","himel_music_user")
DEFAULT_TARGET=os.getenv("TARGET_CHAT_ID","").strip()
DATA=Path("data.json")
if not BOT_TOKEN: raise RuntimeError("BOT_TOKEN missing in .env")
if not API_ID or not API_HASH: raise RuntimeError("API_ID/API_HASH missing in .env")

user=Client(SESSION_NAME, api_id=API_ID, api_hash=API_HASH, session_string=SESSION or None)
calls=PyTgCalls(user)
queues=defaultdict(deque)
current={}
locks=defaultdict(asyncio.Lock)
suppressed_end=set()
targets={}

def load_data():
    global targets
    try: targets={int(k):int(v) for k,v in json.loads(DATA.read_text()).get("targets",{}).items()}
    except (OSError,ValueError,TypeError): targets={}
def save_data():
    DATA.write_text(json.dumps({"targets":{str(k):v for k,v in targets.items()}},indent=2))
def owner(u): return bool(u.effective_user and u.effective_user.id==OWNER_ID)
def target(u):
    # In a group/supergroup, always use the chat where the command was sent.
    # No TARGET_CHAT_ID editing is needed when switching between groups.
    c = u.effective_chat
    if c and c.type in ("group", "supergroup"):
        return c.id
    # In private chat, use an optional saved default target.
    return targets.get(OWNER_ID) or (int(DEFAULT_TARGET) if DEFAULT_TARGET else None)
async def say(u,t):
    if u.effective_message: await u.effective_message.reply_text(t,disable_web_page_preview=True)

async def boot(app):
    load_data()
    await user.start()
    await calls.start()
    me=await user.get_me()
    log.info("User session connected: %s (%s)",me.first_name,me.id)
async def shutdown(app):
    for cid in list(current):
        try: await calls.leave_call(cid)
        except Exception: pass
    try: await calls.stop()
    except Exception: pass
    await user.stop()

async def start_track(cid,track):
    async with locks[cid]:
        current[cid]=track
        try: await calls.play(cid,MediaStream(track["file"],video_flags=MediaStream.Flags.IGNORE))
        except Exception:
            current.pop(cid,None)
            raise

async def next_track(cid):
    async with locks[cid]:
        old=current.pop(cid,None)
        if old: Path(old["file"]).unlink(missing_ok=True)
        if queues[cid]:
            nxt=queues[cid].popleft()
            current[cid]=nxt
            try: await calls.play(cid,MediaStream(nxt["file"],video_flags=MediaStream.Flags.IGNORE))
            except Exception:
                current.pop(cid,None)
                log.exception("Queued playback failed")
                asyncio.create_task(next_track(cid))

@calls.on_update(call_filters.stream_end())
async def ended(_:PyTgCalls, update:StreamEnded):
    if update.chat_id in suppressed_end:
        suppressed_end.discard(update.chat_id)
        return
    await next_track(update.chat_id)

async def cmd_start(u,c):
    await say(u,"🎵 Himel Music Bot প্রস্তুত!\n/play <গানের নাম বা YouTube URL>\n/pause /resume /skip /stop\n/queue /volume 1-200 /status\n/target -100... (private chat)\n\nপ্রতিটি গ্রুপে আলাদা করে TARGET_CHAT_ID বসাতে হবে না। গ্রুপে কমান্ড দিলে সেই গ্রুপেই গান চলবে। Voice Chat/Live আগে থেকে চালু রাখুন।")
async def cmd_target(u,c):
    if not owner(u): return await say(u,"শুধু Owner এই সেটিং বদলাতে পারবেন।")
    if not c.args: return await say(u,"ব্যবহার: /target -1001234567890")
    try: cid=int(c.args[0])
    except ValueError: return await say(u,"সঠিক numeric chat ID দিন।")
    targets[OWNER_ID]=cid; save_data()
    await say(u,f"ডিফল্ট target সেট হয়েছে: {cid}")
async def cmd_play(u,c):
    if not owner(u): return await say(u,"এই কমান্ড ব্যবহারের অনুমতি নেই।")
    if not c.args: return await say(u,"ব্যবহার: /play <গানের নাম বা YouTube URL>")
    cid=target(u)
    if not cid: return await say(u,"গ্রুপে কমান্ড দিন অথবা private chat-এ /target CHAT_ID সেট করুন।")
    msg=await u.effective_message.reply_text("🔎 গান খোঁজা ও প্রস্তুত করা হচ্ছে...")
    try:
        track=await download_track(" ".join(c.args))
        if current.get(cid):
            queues[cid].append(track)
            await msg.edit_text(f"➕ Queue-তে যোগ হয়েছে: {track['title']} (#{len(queues[cid])})")
        else:
            await start_track(cid,track)
            await msg.edit_text(f"▶️ এখন চলছে: {track['title']}")
    except Exception as e:
        log.exception("play error")
        await msg.edit_text(f"চালানো যায়নি: {str(e)[:600]}")

async def control(u,action):
    if not owner(u): return await say(u,"এই কমান্ড ব্যবহারের অনুমতি নেই।")
    cid=target(u)
    if not cid: return await say(u,"Target নেই। গ্রুপে কমান্ড দিন অথবা /target সেট করুন।")
    try:
        if action=="pause": await calls.pause(cid); text="⏸️ Pause করা হয়েছে।"
        elif action=="resume": await calls.resume(cid); text="▶️ Resume করা হয়েছে।"
        elif action=="skip":
            suppressed_end.add(cid)
            await calls.leave_call(cid); await next_track(cid); text="⏭️ Skip করা হয়েছে।"
        else:
            queues[cid].clear(); old=current.pop(cid,None)
            suppressed_end.add(cid)
            await calls.leave_call(cid)
            if old: Path(old["file"]).unlink(missing_ok=True)
            text="⏹️ Playback বন্ধ, Queue খালি।"
        await say(u,text)
    except Exception as e: await say(u,f"কমান্ড সম্পন্ন হয়নি: {str(e)[:400]}")
async def cmd_pause(u,c): await control(u,"pause")
async def cmd_resume(u,c): await control(u,"resume")
async def cmd_skip(u,c): await control(u,"skip")
async def cmd_stop(u,c): await control(u,"stop")
async def cmd_queue(u,c):
    if not owner(u): return await say(u,"অনুমতি নেই।")
    cid=target(u)
    if not cid: return await say(u,"Target সেট করা নেই।")
    lines=[]
    if cid in current: lines.append("🎧 চলছে: "+current[cid]["title"])
    lines += [f"{i}. {x['title']}" for i,x in enumerate(list(queues[cid])[:15],1)]
    await say(u,"\n".join(lines) if lines else "Queue খালি।")
async def cmd_volume(u,c):
    if not owner(u): return await say(u,"অনুমতি নেই।")
    cid=target(u)
    if not cid: return await say(u,"Target সেট করা নেই।")
    if not c.args or not c.args[0].isdigit() or not 1<=int(c.args[0])<=200:
        return await say(u,"ব্যবহার: /volume 100 (সীমা 1-200)")
    try: await calls.change_volume_call(cid,int(c.args[0])); await say(u,f"🔊 Volume {c.args[0]}%")
    except Exception as e: await say(u,f"ভলিউম বদলানো যায়নি: {str(e)[:400]}")
async def cmd_status(u,c):
    if not owner(u): return await say(u,"অনুমতি নেই।")
    cid=target(u)
    if not cid: return await say(u,"Target সেট করা নেই।")
    t=current.get(cid)
    await say(u,f"Target: {cid}\nNow: {t['title'] if t else 'কিছু চলছে না'}\nQueue: {len(queues[cid])}")

def main():
    app=Application.builder().token(BOT_TOKEN).post_init(boot).post_shutdown(shutdown).build()
    for name,fn in [("start",cmd_start),("help",cmd_start),("target",cmd_target),("play",cmd_play),("pause",cmd_pause),("resume",cmd_resume),("skip",cmd_skip),("stop",cmd_stop),("queue",cmd_queue),("volume",cmd_volume),("status",cmd_status)]:
        app.add_handler(CommandHandler(name,fn))
    app.run_polling(drop_pending_updates=True)
if __name__=="__main__": main()
