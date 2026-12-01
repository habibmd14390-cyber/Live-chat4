# Run locally on your own device. Never share the generated session string.
import asyncio,os
from dotenv import load_dotenv
from pyrogram import Client
load_dotenv()
api_id=int(os.getenv("API_ID","0") or 0); api_hash=os.getenv("API_HASH","")
if not api_id or not api_hash: raise SystemExit("Set API_ID and API_HASH in .env")
async def main():
    async with Client("himel_music_user",api_id=api_id,api_hash=api_hash) as app:
        print("\nPRIVATE SESSION STRING — DO NOT SHARE:\n")
        print(await app.export_session_string())
asyncio.run(main())
