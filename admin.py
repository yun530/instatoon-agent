#!/usr/bin/env python3
"""
보대리의 비밀노트 — 관리자 패널
실행: python3 admin.py
브라우저에서 http://localhost:8888 접속
"""

import json
import os
import re
import subprocess
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

BASE_DIR = Path(__file__).parent
CHECKPOINT = BASE_DIR / "checkpoint.json"
SITE_DIR = BASE_DIR / "output" / "site"
IMAGES_DIR = SITE_DIR / "images"
IMAGES_DIR.mkdir(parents=True, exist_ok=True)


# ── 헬퍼 ──────────────────────────────────────────────────────

def load_checkpoint():
    return json.loads(CHECKPOINT.read_text())

def save_checkpoint(data):
    CHECKPOINT.write_text(json.dumps(data, ensure_ascii=False, indent=4))

def get_ep(data, n):
    return next((e for e in data["episodes"] if e["ep"] == n), None)

def run_deploy():
    try:
        result = subprocess.run(
            ["vercel", "--prod", "--yes"],
            cwd=str(SITE_DIR),
            capture_output=True, text=True, timeout=120
        )
        if result.returncode == 0:
            for line in result.stdout.splitlines():
                if "Aliased:" in line or "Production:" in line:
                    url = line.split()[-1]
                    return True, url
            return True, "https://site-delta-ten-67.vercel.app"
        return False, result.stderr[:300]
    except Exception as e:
        return False, str(e)


# ── index.html 생성 ───────────────────────────────────────────

def build_index_html(episodes):
    published = sorted(
        [e for e in episodes if e.get("published")],
        key=lambda x: x["ep"], reverse=True
    )
    cards = []
    for i, ep in enumerate(published):
        n = ep["ep"]
        title = ep.get("title", ep.get("topic", f"EP.{n}"))
        category = ep.get("category", "Deep Dive")
        description = ep.get("description", "")
        date = ep.get("date", "")
        source_name = ep.get("source_name", "")
        meta = f"{date} · {source_name}" if source_name else date
        cover_path = SITE_DIR / "images" / f"cover_ep{n}.png"
        img_tag = f'<img src="images/cover_ep{n}.png" alt="EP{n}">' if cover_path.exists() else ""
        desc_tag = f"<p>{description}</p>" if description and i == 0 else ""
        large = " large" if i == 0 else ""
        cards.append(f"""
    <a href="ep{n}.html" class="article-card{large}">
      <div class="category">{category}</div>
      <div class="thumbnail">{img_tag}</div>
      <h2>{title}</h2>
      {desc_tag}
      <div class="meta">{meta}</div>
    </a>""")

    cards_html = "\n".join(cards) if cards else '<p style="padding:40px;color:#888">발행된 에피소드가 없어요.</p>'
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>보대리의 비밀노트</title>
<link rel="preconnect" href="https://cdn.jsdelivr.net">
<link href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css" rel="stylesheet">
<link rel="stylesheet" href="magazine.css">
</head>
<body>
<div class="container">
  <header>
    <h1>보대리의 비밀노트</h1>
    <div class="nav-filters">
      <a href="#" class="filter-btn active">ALL</a>
      <a href="#" class="filter-btn">DEEP DIVE</a>
      <a href="#" class="filter-btn">ECONOMY</a>
      <a href="#" class="filter-btn">INSIGHT</a>
    </div>
  </header>
  <main class="magazine-grid">
    {cards_html}
  </main>
  <div class="about-section" style="margin-top:100px;padding:60px 0;border-top:2px solid #000">
    <h3 style="font-size:32px;margin-bottom:20px">ABOUT PROJECT</h3>
    <p style="font-size:18px;max-width:800px;color:#555">
      복잡한 재테크 개념을 파란 안경 캐릭터와 함께 10컷 웹툰으로 쉽게 풀어드려요.<br>
      이 아카이브는 인스타툰에서 다루지 못한 구체적인 수치와 실전 가이드를 담은 심화 학습 공간이에요.
    </p>
  </div>
  <footer style="padding:40px 0;border-top:1px solid #eee;margin-top:60px;font-size:13px;color:#888;text-align:center">
    © 2026 보대리의 비밀노트 · 이 페이지의 모든 내용은 정보 제공 목적이며, 투자 권유가 아니에요.
  </footer>
</div>
</body>
</html>"""


# ── 관리자 메인 HTML ──────────────────────────────────────────

def admin_html(episodes, message="", msg_ok=True):
    rows = []
    for ep in sorted(episodes, key=lambda x: x["ep"], reverse=True):
        n = ep["ep"]
        title = ep.get("title", ep.get("topic", f"EP.{n}"))
        date = ep.get("date", "")
        published = ep.get("published", False)
        status = "🟢 공개중" if published else "⚫ 비공개"
        btn_label = "비공개" if published else "🚀 발행"
        btn_action = "unpublish" if published else "publish"
        btn_color = "#888" if published else "#0075FF"
        rows.append(f"""
        <tr>
          <td><b>EP.{n}</b></td>
          <td>{title}</td>
          <td class="muted">{date}</td>
          <td>{status}</td>
          <td>
            <button class="btn" style="background:{btn_color}"
              onclick="act('{btn_action}',{n})">{btn_label}</button>
            <a href="/editor?ep={n}" class="btn btn-outline">✏️ 수정</a>
          </td>
        </tr>""")

    msg_html = ""
    if message:
        color = "#0075FF" if msg_ok else "#cc0000"
        bg = "#f0f7ff" if msg_ok else "#fff0f0"
        msg_html = f'<div class="msg" style="border-color:{color};color:{color};background:{bg}">{message}</div>'

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>관리자 — 보대리의 비밀노트</title>
<link href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css" rel="stylesheet">
<style>
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{font-family:'Pretendard',sans-serif;background:#f5f5f5;color:#111;padding:40px 24px}}
  .wrap{{max-width:900px;margin:0 auto}}
  h1{{font-size:1.5rem;font-weight:800;margin-bottom:4px}}
  .sub{{color:#888;font-size:.875rem;margin-bottom:28px}}
  .msg{{border:1px solid;border-radius:8px;padding:12px 16px;margin-bottom:20px;font-weight:600;font-size:.9rem}}
  table{{width:100%;border-collapse:collapse;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 1px 8px rgba(0,0,0,.07)}}
  th{{background:#111;color:#fff;padding:12px 14px;text-align:left;font-size:13px;font-weight:700}}
  td{{padding:14px;border-bottom:1px solid #f0f0f0;font-size:.9rem;vertical-align:middle}}
  tr:last-child td{{border-bottom:none}}
  .muted{{color:#999;font-size:.82rem}}
  .btn{{display:inline-block;padding:6px 14px;border-radius:6px;font-size:13px;font-weight:700;
        cursor:pointer;border:none;color:#fff;text-decoration:none;margin-right:6px}}
  .btn-outline{{background:#fff!important;color:#111!important;border:1px solid #ddd!important}}
  .btn-outline:hover{{background:#f5f5f5!important}}
  .deploy-bar{{margin-top:20px;display:flex;align-items:center;gap:12px}}
  .deploy-btn{{background:#111;color:#fff;border:none;padding:11px 24px;border-radius:8px;
               font-size:14px;font-weight:700;cursor:pointer}}
  .deploy-btn:disabled{{opacity:.5;cursor:not-allowed}}
</style>
</head>
<body>
<div class="wrap">
  <h1>보대리의 비밀노트 관리자</h1>
  <p class="sub">발행 상태를 관리하고 원고를 수정하세요.</p>
  <div id="msg">{msg_html}</div>
  <table>
    <thead><tr><th>EP</th><th>제목</th><th>날짜</th><th>상태</th><th>액션</th></tr></thead>
    <tbody>{chr(10).join(rows)}</tbody>
  </table>
  <div class="deploy-bar">
    <button class="deploy-btn" id="dbtn" onclick="deployOnly()">🚀 지금 바로 배포</button>
    <span id="dstatus" style="color:#888;font-size:13px"></span>
  </div>
</div>
<script>
async function act(action, ep) {{
  const msg = document.getElementById('msg');
  msg.innerHTML = '<div class="msg" style="border-color:#0075FF;color:#0075FF;background:#f0f7ff">⏳ 처리 중...</div>';
  const res = await fetch(`/${{action}}?ep=${{ep}}`);
  const d = await res.json();
  const c = d.ok ? '#0075FF' : '#cc0000';
  const bg = d.ok ? '#f0f7ff' : '#fff0f0';
  msg.innerHTML = `<div class="msg" style="border-color:${{c}};color:${{c}};background:${{bg}}">${{d.message}}</div>`;
  if (d.ok) setTimeout(() => location.reload(), 1800);
}}
async function deployOnly() {{
  const btn = document.getElementById('dbtn');
  const st = document.getElementById('dstatus');
  btn.disabled = true; st.textContent = '⏳ 배포 중...';
  const res = await fetch('/deploy');
  const d = await res.json();
  st.textContent = d.message;
  btn.disabled = false;
}}
</script>
</body>
</html>"""


# ── 에피소드 에디터 HTML ──────────────────────────────────────

def editor_html(ep_data):
    n = ep_data["ep"]
    ep_file = SITE_DIR / f"ep{n}.html"
    if not ep_file.exists():
        return "<h1>파일을 찾을 수 없어요.</h1>"

    raw = ep_file.read_text(encoding="utf-8")

    # <style> 추출
    styles = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", raw, re.DOTALL))

    # <body> 내용 추출 (editor.js 스크립트 제외)
    body_match = re.search(r"<body[^>]*>(.*?)</body>", raw, re.DOTALL)
    body_content = body_match.group(1) if body_match else raw
    # editor.js 스크립트 태그 제거
    body_content = re.sub(r'<script[^>]*editor\.js[^>]*></script>', '', body_content)

    title = ep_data.get("title", ep_data.get("topic", f"EP.{n}"))

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>수정 — EP.{n}</title>
<link href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css" rel="stylesheet">
<style>
/* ── 툴바 ── */
#toolbar{{
  position:fixed;top:0;left:0;right:0;z-index:9999;
  background:#111;color:#fff;padding:0 20px;height:56px;
  display:flex;align-items:center;gap:10px;box-shadow:0 2px 12px rgba(0,0,0,.4)
}}
#toolbar .back{{color:#fff;text-decoration:none;font-size:20px;margin-right:8px}}
#toolbar .ep-label{{font-weight:700;font-size:.9rem;margin-right:auto}}
.tbtn{{background:#2a2a2a;color:#fff;border:1px solid #444;border-radius:6px;
       padding:6px 14px;font-size:13px;font-weight:700;cursor:pointer;font-family:inherit}}
.tbtn:hover{{background:#333}}
.tbtn.save{{background:#0075FF;border-color:#0075FF}}
.tbtn.save:hover{{background:#005ecc}}
.tbtn.deploy{{background:#22c55e;border-color:#16a34a}}
.tbtn.deploy:hover{{background:#16a34a}}
#status{{font-size:12px;color:#aaa;white-space:nowrap}}

/* ── 포맷 툴바 ── */
#fmt-bar{{
  position:fixed;top:56px;left:0;right:0;z-index:9998;
  background:#1e1e1e;padding:6px 20px;display:flex;gap:6px;
  border-bottom:1px solid #333
}}
.fbtn{{background:transparent;color:#ccc;border:1px solid #444;border-radius:4px;
       padding:3px 10px;font-size:13px;cursor:pointer;font-family:inherit}}
.fbtn:hover{{background:#333;color:#fff}}

/* ── 에디터 영역 ── */
body{{margin:0;padding-top:96px}}
#editable-area{{min-height:calc(100vh - 96px);outline:none;cursor:text}}
#editable-area [contenteditable]{{outline:none}}

/* ── 이미지 업로드 드롭존 ── */
#drop-hint{{
  display:none;position:fixed;inset:96px 0 0 0;z-index:8888;
  background:rgba(0,117,255,.08);border:3px dashed #0075FF;
  pointer-events:none;
}}
#drop-hint span{{
  position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);
  background:#0075FF;color:#fff;padding:16px 32px;border-radius:12px;
  font-size:1.2rem;font-weight:700
}}

/* ── 원본 스타일 ── */
{styles}
</style>
</head>
<body>

<!-- 툴바 -->
<div id="toolbar">
  <a href="/" class="back">←</a>
  <span class="ep-label">EP.{n} — {title}</span>
  <span id="status"></span>
  <label class="tbtn" style="cursor:pointer">
    🖼️ 사진 추가
    <input type="file" id="img-input" accept="image/*" multiple style="display:none">
  </label>
  <button class="tbtn save" onclick="saveEp()">💾 저장</button>
  <button class="tbtn deploy" onclick="saveAndDeploy()">🚀 저장 + 배포</button>
</div>

<!-- 포맷 툴바 -->
<div id="fmt-bar">
  <button class="fbtn" onclick="fmt('bold')"><b>B</b></button>
  <button class="fbtn" onclick="fmt('italic')"><i>I</i></button>
  <button class="fbtn" onclick="fmt('underline')"><u>U</u></button>
  <button class="fbtn" onclick="fmt('strikeThrough')"><s>S</s></button>
  <button class="fbtn" onclick="insertHr()">── 구분선</button>
  <button class="fbtn" onclick="fmt('removeFormat')">지우기</button>
</div>

<!-- 드롭 힌트 -->
<div id="drop-hint"><span>📷 사진을 여기에 놓으세요</span></div>

<!-- 에디터 본문 -->
<div id="editable-area" contenteditable="true">
{body_content}
</div>

<script>
const epNum = {n};

// ── 포맷 명령 ──
function fmt(cmd) {{ document.execCommand(cmd, false, null); }}
function insertHr() {{
  document.execCommand('insertHTML', false, '<hr>');
}}

// ── 상태 메시지 ──
let stTimer;
function setStatus(msg, color='#aaa') {{
  const el = document.getElementById('status');
  el.textContent = msg;
  el.style.color = color;
  clearTimeout(stTimer);
  stTimer = setTimeout(() => {{ el.textContent = ''; }}, 3000);
}}

// ── 저장 ──
async function saveEp() {{
  setStatus('⏳ 저장 중...', '#aaa');
  const html = document.getElementById('editable-area').innerHTML;
  const res = await fetch('/save?ep=' + epNum, {{
    method: 'POST',
    headers: {{'Content-Type': 'application/json'}},
    body: JSON.stringify({{ body: html }})
  }});
  const d = await res.json();
  setStatus(d.ok ? '✅ 저장 완료!' : '❌ ' + d.message, d.ok ? '#22c55e' : '#ef4444');
}}

// ── 저장 + 배포 ──
async function saveAndDeploy() {{
  setStatus('⏳ 저장 중...', '#aaa');
  const html = document.getElementById('editable-area').innerHTML;
  const saveRes = await fetch('/save?ep=' + epNum, {{
    method: 'POST',
    headers: {{'Content-Type': 'application/json'}},
    body: JSON.stringify({{ body: html }})
  }});
  const s = await saveRes.json();
  if (!s.ok) {{ setStatus('❌ 저장 실패: ' + s.message, '#ef4444'); return; }}
  setStatus('⏳ 배포 중...', '#aaa');
  const depRes = await fetch('/deploy');
  const d = await depRes.json();
  setStatus(d.ok ? '🚀 배포 완료! ' + d.message : '❌ ' + d.message, d.ok ? '#22c55e' : '#ef4444');
}}

// ── 이미지 삽입 ──
function insertImages(files) {{
  Array.from(files).forEach(file => {{
    const reader = new FileReader();
    reader.onload = (e) => {{
      const img = document.createElement('img');
      img.src = e.target.result;
      img.style.cssText = 'max-width:100%;border-radius:8px;display:block;margin:16px auto';
      const sel = window.getSelection();
      if (sel && sel.rangeCount) {{
        const range = sel.getRangeAt(0);
        range.collapse(false);
        range.insertNode(img);
        range.setStartAfter(img);
        sel.removeAllRanges();
        sel.addRange(range);
      }} else {{
        document.getElementById('editable-area').appendChild(img);
      }}
    }};
    reader.readAsDataURL(file);
  }});
}}

document.getElementById('img-input').onchange = (e) => {{
  insertImages(e.target.files);
  e.target.value = '';
}};

// ── 드래그 앤 드롭 ──
document.addEventListener('dragover', e => {{
  e.preventDefault();
  document.getElementById('drop-hint').style.display = 'block';
}});
document.addEventListener('dragleave', e => {{
  if (!e.relatedTarget) document.getElementById('drop-hint').style.display = 'none';
}});
document.addEventListener('drop', e => {{
  e.preventDefault();
  document.getElementById('drop-hint').style.display = 'none';
  if (e.dataTransfer.files.length) insertImages(e.dataTransfer.files);
}});

// ── Ctrl+S 단축키 ──
document.addEventListener('keydown', e => {{
  if ((e.ctrlKey || e.metaKey) && e.key === 's') {{
    e.preventDefault();
    saveEp();
  }}
}});
</script>
</body>
</html>"""


# ── HTTP 핸들러 ────────────────────────────────────────────────

class Handler(BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        pass

    def send_json(self, ok, message):
        body = json.dumps({"ok": ok, "message": message}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", len(body))
        self.end_headers()
        self.wfile.write(body)

    def send_html(self, html):
        body = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", len(body))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path in ("/", "/admin"):
            data = load_checkpoint()
            self.send_html(admin_html(data["episodes"]))

        elif path == "/editor":
            ep_n = int(qs.get("ep", [0])[0])
            data = load_checkpoint()
            ep = get_ep(data, ep_n)
            if ep:
                self.send_html(editor_html(ep))
            else:
                self.send_html("<h1>에피소드를 찾을 수 없어요.</h1>")

        elif path == "/publish":
            ep_n = int(qs.get("ep", [0])[0])
            data = load_checkpoint()
            for ep in data["episodes"]:
                if ep["ep"] == ep_n:
                    ep["published"] = True
            save_checkpoint(data)
            (SITE_DIR / "index.html").write_text(build_index_html(data["episodes"]))
            ok, msg = run_deploy()
            self.send_json(ok, f"EP.{ep_n} 발행 완료! 🎉 {msg}" if ok else f"배포 실패: {msg}")

        elif path == "/unpublish":
            ep_n = int(qs.get("ep", [0])[0])
            data = load_checkpoint()
            for ep in data["episodes"]:
                if ep["ep"] == ep_n:
                    ep["published"] = False
            save_checkpoint(data)
            (SITE_DIR / "index.html").write_text(build_index_html(data["episodes"]))
            ok, msg = run_deploy()
            self.send_json(ok, f"EP.{ep_n} 비공개 전환 완료. {msg}" if ok else f"배포 실패: {msg}")

        elif path == "/deploy":
            ok, msg = run_deploy()
            self.send_json(ok, f"배포 완료! 🚀 {msg}" if ok else f"배포 실패: {msg}")

        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path == "/save":
            ep_n = int(qs.get("ep", [0])[0])
            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length)
            try:
                payload = json.loads(raw)
                new_body = payload.get("body", "")

                ep_file = SITE_DIR / f"ep{ep_n}.html"
                if not ep_file.exists():
                    self.send_json(False, "파일을 찾을 수 없어요.")
                    return

                original = ep_file.read_text(encoding="utf-8")

                # <body>...</body> 교체
                updated = re.sub(
                    r"(<body[^>]*>).*?(</body>)",
                    lambda m: m.group(1) + "\n" + new_body + "\n" + m.group(2),
                    original,
                    flags=re.DOTALL
                )
                ep_file.write_text(updated, encoding="utf-8")
                self.send_json(True, "저장 완료!")
            except Exception as e:
                self.send_json(False, str(e))
        else:
            self.send_response(404)
            self.end_headers()


# ── 실행 ──────────────────────────────────────────────────────

if __name__ == "__main__":
    port = 8888
    server = HTTPServer(("localhost", port), Handler)
    url = f"http://localhost:{port}"
    print(f"\n✅ 관리자 패널 실행 중: {url}")
    print("종료하려면 Ctrl+C\n")
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n관리자 패널 종료.")
