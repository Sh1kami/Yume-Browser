# SPDX-License-Identifier: MPL-2.0
"""Lightweight check of the real local HTTP preview entrypoint; no browser."""
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import build_opener, ProxyHandler
import unittest

ROOT=Path(__file__).resolve().parents[1]

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

class Page(HTMLParser):
    def __init__(self):
        super().__init__();self.images={};self.controls=[];self.csp=None;self.noscript=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="img" and "id" in a:self.images[a["id"]]=a
        if tag=="button" and ("data-wallpaper" in a or "data-motion" in a):self.controls.append(a)
        if tag=="meta" and a.get("http-equiv")=="Content-Security-Policy":self.csp=a["content"]
        if tag=="noscript":self.noscript=True

class PreviewStaticTests(unittest.TestCase):
    def test_actual_loopback_entrypoint_and_asset_bytes(self):
        server=ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=str(ROOT)))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        opener=build_opener(ProxyHandler({}));origin=f"http://127.0.0.1:{server.server_port}"
        def get(path):
            with opener.open(origin+path,timeout=3) as response:
                self.assertEqual(response.status,200)
                return response.read(),response.headers.get_content_type()
        try:
            raw,typ=get("/preview/")
            self.assertEqual(typ,"text/html");page=Page();page.feed(raw.decode())
            self.assertIn("connect-src 'none'",page.csp)
            self.assertIn("img-src 'self'",page.csp)
            self.assertTrue(page.noscript)
            self.assertEqual(len(page.controls),6)
            self.assertTrue(all("disabled" in c for c in page.controls))
            for id_ in ("hero-wallpaper","newtab-wallpaper"):
                img=page.images[id_]
                self.assertEqual(img["src"],"../design/wallpapers/sunset.webp")
                self.assertEqual((img["width"],img["height"]),("1672","941"))
                self.assertEqual(img["alt"],"")
            catalog=json.loads(get("/design/wallpapers/catalog.json")[0])
            for a in catalog["scenes"]:
                data,ctype=get("/design/wallpapers/"+a["file"])
                self.assertEqual(ctype,"image/webp")
                self.assertEqual(len(data),a["bytes"])
                self.assertEqual(hashlib.sha256(data).hexdigest(),a["sha256"])
            module=get("/preview/preview.mjs")[0].decode()
            self.assertIn("../core/preview-preferences.mjs",module)
            self.assertNotIn("fetch(",module)
            self.assertNotIn("https://",module)
            self.assertNotIn("scene.svg",get("/preview/style.css")[0].decode())
            get("/core/preview-preferences.mjs");get("/design/palettes.mjs")
            support=get("/preview/support.mjs")[0].decode()
            get("/core/support-policy.mjs")
            self.assertNotIn("fetch(",support)
            self.assertIn('data-update-state="unavailable-source-dev"',raw.decode())
            self.assertIn('href="https://github.com/Sh1kami/Yume-Browser/issues/new?title=Bug%3A%20"',raw.decode())
            self.assertIn('href="https://github.com/Sh1kami/Yume-Browser/issues/new?title=Idea%3A%20"',raw.decode())
        finally:
            server.shutdown();server.server_close();thread.join(timeout=5)

if __name__=="__main__":
    unittest.main()
