"""Read-only production monitor with two user-triggered desktop shortcuts."""
import os, re, json, time, secrets, subprocess, webbrowser, threading, wave
from functools import lru_cache
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from director import BASE,BLENDER
import numpy as np

LIBRARY=BASE/'films'
def get(path,default=None):
    try:return json.loads(path.read_text(encoding='utf-8-sig'))
    except (ValueError,OSError):return default

def projects():
    if not LIBRARY.exists():return {}
    return {r.name:r for r in sorted(LIBRARY.iterdir(),reverse=True)
            if re.fullmatch(r'\d{8}-\d{6}-[0-9a-f]{5}',r.name) and r.resolve().parent==LIBRARY.resolve()
            and ((r/'production.json').exists() or (r/'storyboard.json').exists())}

@lru_cache(32)
def waveform(path,stamp):
    with wave.open(str(path)) as src:
        samples=np.frombuffer(src.readframes(src.getnframes()),'<i2').astype(float)
    peaks=np.array([np.abs(x).max(initial=0) for x in np.array_split(samples,210)])
    return np.round(100*np.sqrt(peaks/max(1,peaks.max()))).tolist()

def title(r):
    return get(r/'production.json',{}).get('title','Windows draft · '+r.name[:15])
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,data,mime='application/json'):
        self.send_response(200)
        for k,v in [('Content-Type',mime),('Content-Length',len(data)),('Cache-Control','no-store'),('Referrer-Policy','no-referrer'),('X-Frame-Options','DENY')]:self.send_header(k,str(v))
        self.end_headers()
        self.wfile.write(data)
    def authorized(self):
        return self.headers.get('Host')==self.server.host and self.path.startswith('/'+self.server.token+'/')
