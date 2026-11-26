"""Yerel video dÃ¶kÃ¼m uygulamasÄ±. Python 3.11+."""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent
LOCK = threading.Lock()
MAX_BYTES = 1024 ** 3
MODEL = None

def timing(seconds):
    millis = round(seconds * 1000)
    minutes, ms = divmod(millis, 60000)
    hours, minute = divmod(minutes, 60)
    return f"{hours:02}:{minute:02}:{ms // 1000:02},{ms % 1000:03}"

def outputs(rows):
    if not rows:
        raise ValueError("KonuÅŸma bulunamadÄ±.")
    return {"txt": "\n".join(t for _, _, t in rows), "srt": "\n\n".join(
        f"{i}\n{timing(a)} --> {timing(b)}\n{t}" for i, (a,b,t) in enumerate(rows, 1))}

def captions(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    rows = []
    for event in data.get("events", []):
        text = html.unescape("".join(x.get("utf8", "") for x in event.get("segs", []))).strip()
        if text:
            start = event["tStartMs"] / 1000
            rows.append((start, start + max(1,event.get("dDurationMs", 0))/1000, text))
    return rows

def youtube_url(value):
    url = urlsplit(value.strip())
    host = url.hostname
    if host == "youtu.be":
        key = url.path.strip("/")
    elif host in {"youtube.com","www.youtube.com","m.youtube.com"}:
        key = parse_qs(url.query).get("v",[""])[0] if url.path == "/watch" else url.path.split("/")[-1] if url.path.startswith(("/shorts/","/live/")) else ""
    else:
        key = ""
    if url.scheme not in {"https","http"} or not re.fullmatch(r"[\w-]{11}",key,re.ASCII):
        raise ValueError("Tek bir YouTube videosunun baÄŸlantÄ±sÄ±nÄ± gir.")
    return "https://www.youtube.com/watch?v=" + key

def download(args,folder):
    runtime = ["--js-runtimes","node"] if shutil.which("node") else []
    return subprocess.run([sys.executable,"-m","yt_dlp","--ignore-config","--no-playlist","--socket-timeout","20","--retries","1",*runtime,*args],cwd=folder,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=900)

def from_video(path):
    global MODEL
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise ValueError("Ses modeli kurulu deÄŸil. Uygulama klasÃ¶rÃ¼nde Kur.cmd Ã§alÄ±ÅŸtÄ±r.")
    if MODEL is None:
        MODEL = WhisperModel("small",device="cpu",compute_type="int8")
    segments,_ = MODEL.transcribe(str(path),language="tr",task="transcribe",beam_size=5)
    result = outputs([(s.start,s.end,s.text.strip()) for s in segments if s.text.strip()])
    return dict(result,source="Ses dÃ¶kÃ¼mÃ¼ Â· Whisper small")

def from_url(value,folder):
    from importlib.util import find_spec
    url = youtube_url(value)
    if not find_spec("yt_dlp"):
        raise ValueError("YouTube bileÅŸeni kurulu deÄŸil. Kur.cmd Ã§alÄ±ÅŸtÄ±r veya YouTube konuÅŸma metnini Metin sekmesine yapÄ±ÅŸtÄ±r.")
    download(["--skip-download","--write-subs","--write-auto-subs","--sub-langs","tr,tr-orig","--sub-format","json3","-o","video.%(ext)s",url],folder)
    for p in sorted(folder.glob("*.json3")):
        rows = captions(p)
        if rows:
            return dict(outputs(rows),source="YouTube Â· TÃ¼rkÃ§e altyazÄ±")
    dl = download(["--max-filesize","1G","-f","bestaudio/best","-o","media.%(ext)s",url],folder)
    files = [p for p in folder.glob("media.*") if p.suffix not in {".part",".ytdl"}]
    if dl.returncode or not files:
        raise ValueError("YouTube sesi alÄ±namadÄ±. Yerel video dosyasÄ±nÄ± seÃ§ebilir veya YouTube konuÅŸma metnini yapÄ±ÅŸtÄ±rabilirsin.")
    return from_video(files[0])

class Handler(BaseHTTPRequestHandler):
    def send_data(self,status,data,kind):
        self.send_response(status)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path != "/":
            self.send_error(404)
            return
        self.send_data(200,(ROOT/"index.html").read_bytes(),"text/html; charset=utf-8")

    def do_POST(self):
        origin = self.headers.get("Origin")
        address = f"127.0.0.1:{self.server.server_port}"
        if self.headers.get("Host") != address or (origin and origin != "http://"+address):
            self.send_error(403)
            return
        if self.path not in {"/file","/url"}:
            self.send_error(404)
            return
        if not LOCK.acquire(blocking=False):
            self.send_data(409,b'{"error":"Devam eden bir islem var."}',"application/json")
            return
        try:
            length = int(self.headers.get("Content-Length","0"))
            if not 0 < length <= (8192 if self.path == "/url" else MAX_BYTES):
                raise ValueError("GeÃ§ersiz boyut. Video sÄ±nÄ±rÄ± 1 GB.")
            with tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                if self.path == "/url":
                    result = from_url(self.rfile.read(length).decode("utf-8"), folder)
                else:
                    path = folder/"input.media"
                    with path.open("wb") as out:
                        while length:
                            block = self.rfile.read(min(length,1024**2))
                            if not block:
                                raise ValueError("Dosya aktarÄ±mÄ± kesildi.")
                            out.write(block)
                            length -= len(block)
                    result = from_video(path)
            status = 200
        except Exception as exc:
            status,result = 400,{"error":str(exc)}
        finally:
            LOCK.release()
        self.send_data(status,json.dumps(result).encode(),"application/json")

if __name__ == "__main__":
    port = int(os.environ.get("DOKUM_PORT","18743"))
    with ThreadingHTTPServer(("127.0.0.1",port),Handler) as server:
        print(f"http://127.0.0.1:{port}",flush=True)
        server.serve_forever()
