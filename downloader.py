import asyncio,re
from pathlib import Path
from yt_dlp import YoutubeDL
OUT=Path("downloads"); OUT.mkdir(exist_ok=True)
YT=re.compile(r"^(https?://)?(www\.)?(youtube\.com|youtu\.be)/",re.I)
def _get(query):
    q=query.strip()
    if not q: raise ValueError("গানের নাম বা YouTube URL দিন।")
    if q.startswith("http") and not YT.match(q): raise ValueError("এখানে শুধু YouTube URL অথবা গানের নাম দিন।")
    src=q if YT.match(q) else "ytsearch1:"+q
    opts={"format":"bestaudio/best","outtmpl":str(OUT/"%(id)s.%(ext)s"),"noplaylist":True,"quiet":True,"no_warnings":True,"restrictfilenames":True,"max_filesize":50*1024*1024,"socket_timeout":25,"retries":2}
    with YoutubeDL(opts) as y:
        info=y.extract_info(src,download=True)
        if info and "entries" in info: info=next((x for x in info["entries"] if x),None)
        if not info: raise RuntimeError("কোনো ফলাফল পাওয়া যায়নি।")
        if info.get("duration") and info["duration"]>1200: raise ValueError("সর্বোচ্চ ২০ মিনিটের অডিও চালানো যাবে।")
        path=Path(y.prepare_filename(info))
        if not path.exists():
            files=list(OUT.glob(str(info.get("id",""))+".*"))
            if not files: raise FileNotFoundError("ডাউনলোড করা অডিও পাওয়া যায়নি।")
            path=files[0]
        return {"title":info.get("title","Unknown"),"file":str(path.resolve()),"url":info.get("webpage_url",src)}
async def download_track(query): return await asyncio.to_thread(_get,query)
