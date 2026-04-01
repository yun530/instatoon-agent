import os
import json
import re
from datetime import datetime


# ──────────────────────────────────────────────
#  Markdown → HTML 변환 (의존성 없는 경량 구현)
# ──────────────────────────────────────────────

def md_to_html(md: str) -> str:
    """간단한 Markdown → HTML 변환기."""
    lines = md.split("\n")
    html_lines = []
    in_table = False
    in_code = False
    in_blockquote = False
    in_ul = False
    in_ol = False
    in_checklist = False

    def close_lists():
        nonlocal in_ul, in_ol, in_checklist
        parts = []
        if in_checklist:
            parts.append("</ul>")
            in_checklist = False
        if in_ul:
            parts.append("</ul>")
            in_ul = False
        if in_ol:
            parts.append("</ol>")
            in_ol = False
        return parts

    def inline(text):
        # Bold
        text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
        # Italic
        text = re.sub(r'\*(.+?)\*', r'<em>\1</em>', text)
        # Inline code
        text = re.sub(r'`(.+?)`', r'<code>\1</code>', text)
        # Strikethrough
        text = re.sub(r'~~(.+?)~~', r'<del>\1</del>', text)
        return text

    for line in lines:
        # Code block
        if line.strip().startswith("```"):
            if in_code:
                html_lines.append("</code></pre>")
                in_code = False
            else:
                html_lines.extend(close_lists())
                lang = line.strip()[3:]
                html_lines.append(f'<pre><code class="language-{lang}">')
                in_code = True
            continue
        if in_code:
            html_lines.append(line)
            continue

        # Blockquote
        if line.startswith("> "):
            if not in_blockquote:
                html_lines.extend(close_lists())
                html_lines.append('<blockquote>')
                in_blockquote = True
            html_lines.append(f'<p>{inline(line[2:])}</p>')
            continue
        elif in_blockquote:
            html_lines.append('</blockquote>')
            in_blockquote = False

        # [!NOTE], [!TIP], [!WARNING] callouts
        m = re.match(r'> \[!(NOTE|TIP|WARNING)\]', line)
        if m:
            kind = m.group(1).lower()
            html_lines.extend(close_lists())
            html_lines.append(f'<div class="callout callout-{kind}"><span class="callout-icon"></span>')
            continue

        # Horizontal rule
        if re.match(r'^---+$', line.strip()):
            html_lines.extend(close_lists())
            html_lines.append('<hr>')
            continue

        # Headings
        h_match = re.match(r'^(#{1,4})\s+(.*)', line)
        if h_match:
            html_lines.extend(close_lists())
            level = len(h_match.group(1))
            html_lines.append(f'<h{level}>{inline(h_match.group(2))}</h{level}>')
            continue

        # Table
        if '|' in line and line.strip().startswith('|'):
            if re.match(r'^\|[\s\-|:]+\|$', line.strip()):
                continue  # separator row
            if not in_table:
                html_lines.extend(close_lists())
                html_lines.append('<table><thead><tr>')
                cells = [c.strip() for c in line.strip().strip('|').split('|')]
                for c in cells:
                    html_lines.append(f'<th>{inline(c)}</th>')
                html_lines.append('</tr></thead><tbody>')
                in_table = True
            else:
                html_lines.append('<tr>')
                cells = [c.strip() for c in line.strip().strip('|').split('|')]
                for c in cells:
                    html_lines.append(f'<td>{inline(c)}</td>')
                html_lines.append('</tr>')
            continue
        elif in_table:
            html_lines.append('</tbody></table>')
            in_table = False

        # Checklist
        if re.match(r'^- \[[ x]\] ', line):
            if not in_checklist:
                html_lines.extend(close_lists())
                html_lines.append('<ul class="checklist">')
                in_checklist = True
            checked = 'checked' if '- [x]' in line else ''
            text = re.sub(r'^- \[[ x]\] ', '', line)
            html_lines.append(f'<li><input type="checkbox" {checked} disabled> {inline(text)}</li>')
            continue

        # Unordered list
        if re.match(r'^[-*] ', line):
            if not in_ul:
                html_lines.extend(close_lists())
                html_lines.append('<ul>')
                in_ul = True
            html_lines.append(f'<li>{inline(line[2:])}</li>')
            continue

        # Ordered list
        if re.match(r'^\d+\. ', line):
            if not in_ol:
                html_lines.extend(close_lists())
                html_lines.append('<ol>')
                in_ol = True
            ol_text = re.sub(r'^\d+\. ', '', line)
            html_lines.append(f'<li>{inline(ol_text)}</li>')
            continue

        # Close open lists on non-list lines
        if line.strip():
            html_lines.extend(close_lists())

        # Empty line
        if not line.strip():
            html_lines.extend(close_lists())
            html_lines.append('')
            continue

        # Paragraph
        html_lines.append(f'<p>{inline(line)}</p>')

    html_lines.extend(close_lists())
    if in_table:
        html_lines.append('</tbody></table>')
    if in_blockquote:
        html_lines.append('</blockquote>')

    return "\n".join(html_lines)


def wrap_html(title: str, body_html: str, color_accent: str = "#4A90D9") -> str:
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>
  :root {{
    --accent: {color_accent};
    --bg: #f9f9fb;
    --surface: #ffffff;
    --border: #e5e7eb;
    --text: #1a1a2e;
    --muted: #6b7280;
    --radius: 12px;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans KR", sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.75;
    padding: 24px 16px 60px;
  }}
  .container {{ max-width: 780px; margin: 0 auto; }}

  /* Header */
  .page-header {{
    background: var(--accent);
    color: white;
    border-radius: var(--radius);
    padding: 28px 32px;
    margin-bottom: 32px;
  }}
  .page-header h1 {{ font-size: 1.5rem; font-weight: 700; margin-bottom: 6px; }}
  .page-header .meta {{ font-size: 0.85rem; opacity: 0.85; }}

  /* Cards */
  .card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 24px 28px;
    margin-bottom: 20px;
  }}

  /* Typography */
  h1 {{ font-size: 1.6rem; margin: 28px 0 12px; color: var(--accent); }}
  h2 {{ font-size: 1.25rem; margin: 24px 0 10px; color: var(--text); border-left: 4px solid var(--accent); padding-left: 10px; }}
  h3 {{ font-size: 1.05rem; margin: 18px 0 8px; color: var(--accent); }}
  h4 {{ font-size: 0.95rem; margin: 14px 0 6px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em; }}
  p {{ margin-bottom: 10px; }}
  strong {{ color: var(--accent); }}
  code {{ background: #f0f4ff; color: #3730a3; padding: 2px 6px; border-radius: 4px; font-size: 0.88em; }}
  pre {{ background: #1e1e2e; color: #cdd6f4; padding: 16px; border-radius: 8px; overflow-x: auto; margin: 12px 0; }}
  pre code {{ background: none; color: inherit; padding: 0; }}
  hr {{ border: none; border-top: 1px solid var(--border); margin: 20px 0; }}

  /* Table */
  table {{ width: 100%; border-collapse: collapse; margin: 14px 0; font-size: 0.92rem; }}
  th {{ background: var(--accent); color: white; padding: 9px 12px; text-align: left; }}
  td {{ padding: 8px 12px; border-bottom: 1px solid var(--border); }}
  tr:last-child td {{ border-bottom: none; }}
  tr:nth-child(even) td {{ background: #f5f7ff; }}

  /* Lists */
  ul, ol {{ padding-left: 20px; margin-bottom: 10px; }}
  li {{ margin-bottom: 5px; }}
  ul.checklist {{ list-style: none; padding-left: 0; }}
  ul.checklist li {{ display: flex; align-items: flex-start; gap: 8px; padding: 4px 0; }}
  ul.checklist input {{ margin-top: 4px; accent-color: var(--accent); width: 15px; height: 15px; flex-shrink: 0; }}

  /* Blockquote */
  blockquote {{
    border-left: 4px solid var(--accent);
    background: #f0f6ff;
    border-radius: 0 8px 8px 0;
    padding: 12px 16px;
    margin: 12px 0;
    color: #374151;
    font-style: italic;
  }}

  /* Callouts */
  .callout {{
    border-radius: 8px;
    padding: 14px 16px;
    margin: 14px 0;
    font-size: 0.93rem;
  }}
  .callout-note   {{ background: #eff6ff; border-left: 4px solid #3b82f6; }}
  .callout-tip    {{ background: #f0fdf4; border-left: 4px solid #22c55e; }}
  .callout-warning{{ background: #fff7ed; border-left: 4px solid #f97316; }}

  /* Cut cards (script) */
  .cut-card {{
    border: 1px solid var(--border);
    border-radius: var(--radius);
    margin-bottom: 16px;
    overflow: hidden;
  }}
  .cut-header {{
    background: var(--accent);
    color: white;
    padding: 8px 16px;
    font-weight: 700;
    font-size: 0.9rem;
    display: flex;
    align-items: center;
    gap: 8px;
  }}
  .cut-body {{ padding: 16px 20px; }}
  .cut-body h4 {{ color: var(--muted); margin-top: 10px; }}
  .cut-body blockquote {{ font-size: 1rem; font-weight: 600; font-style: normal; }}

  /* Hashtags */
  .hashtags {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }}
  .hashtag {{
    background: #eff6ff;
    color: var(--accent);
    border: 1px solid #bfdbfe;
    border-radius: 20px;
    padding: 3px 12px;
    font-size: 0.82rem;
    font-weight: 600;
  }}

  /* Emotion badge */
  .emotion {{
    display: inline-block;
    background: #fef9c3;
    color: #92400e;
    border-radius: 6px;
    padding: 2px 8px;
    font-size: 0.78rem;
    font-weight: 700;
    margin-left: 6px;
  }}
</style>
</head>
<body>
<div class="container">
{body_html}
</div>
</body>
</html>"""


# ──────────────────────────────────────────────
#  Script 전용 HTML 렌더러
# ──────────────────────────────────────────────

def render_script_html(md_content: str, ep_num: int, date_str: str) -> str:
    """스크립트 마크다운을 구조화된 HTML로 변환."""

    # 메타 정보 파싱
    title_m = re.search(r'\*\*제목\*\*:\s*(.+)', md_content)
    msg_m   = re.search(r'\*\*핵심 메시지\*\*:\s*(.+)', md_content)
    target_m= re.search(r'\*\*타깃 독자\*\*:\s*(.+)', md_content)
    title   = title_m.group(1).strip() if title_m else f"EP.{ep_num}"
    msg     = msg_m.group(1).strip()   if msg_m   else ""
    target  = target_m.group(1).strip()if target_m else ""

    # 이모션 맵 테이블 추출
    emotion_map = {}
    for row in re.finditer(r'\|\s*(\d+)\s*\|\s*\[([^\]]+)\]\s*\|\s*([^|]+)\|', md_content):
        emotion_map[row.group(1)] = (row.group(2), row.group(3).strip())

    # 컷 파싱
    cuts = re.split(r'### ✂️ CUT (\d+)', md_content)
    cut_sections = []
    for i in range(1, len(cuts), 2):
        num = cuts[i]
        body = cuts[i + 1]
        cut_sections.append((num, body))

    # 해시태그 파싱
    hashtag_m = re.search(r'```\s*\n(#[^`]+)\n```', md_content)
    hashtags = []
    if hashtag_m:
        hashtags = re.findall(r'#\S+', hashtag_m.group(1))

    # 컷 HTML 빌드
    cuts_html = ""
    for num, body in cut_sections:
        emotion_label, emotion_desc = emotion_map.get(num, ("", ""))
        scene_m  = re.search(r'\*\*장면 설명\*\*\s*\n(.*?)(?=\*\*대사)', body, re.DOTALL)
        dialog_m = re.search(r'\*\*대사 / 내레이션\*\*\s*\n(.*?)(?=\*\*연출)', body, re.DOTALL)
        direct_m = re.search(r'\*\*연출 포인트\*\*\s*\n(.*?)(?=---|$)', body, re.DOTALL)

        scene  = scene_m.group(1).strip()  if scene_m  else ""
        dialog = dialog_m.group(1).strip() if dialog_m else ""
        direct = direct_m.group(1).strip() if direct_m else ""

        # 대사 blockquote → 말풍선처럼
        dialog_html = ""
        for dline in dialog.splitlines():
            dline = dline.strip()
            if dline.startswith("> "):
                dialog_html += f'<blockquote>{dline[2:]}</blockquote>\n'

        # 연출 리스트
        direct_html = "<ul>" + "".join(
            f"<li>{l.lstrip('- ')}</li>" for l in direct.splitlines() if l.strip().startswith("-")
        ) + "</ul>"

        cuts_html += f"""
<div class="cut-card">
  <div class="cut-header">
    ✂️ CUT {num}
    {f'<span class="emotion">{emotion_label}</span>' if emotion_label else ''}
  </div>
  <div class="cut-body">
    <h4>장면 설명</h4>
    <p>{scene.replace(chr(10), '<br>')}</p>
    <h4>대사 / 내레이션</h4>
    {dialog_html}
    <h4>연출 포인트</h4>
    {direct_html}
  </div>
</div>"""

    hashtags_html = '<div class="hashtags">' + "".join(
        f'<span class="hashtag">{h}</span>' for h in hashtags
    ) + "</div>" if hashtags else ""

    body = f"""
<div class="page-header">
  <div class="meta">EP.{ep_num} · {date_str} · 인스타툰 스크립트</div>
  <h1>{title}</h1>
  <div class="meta">{msg}</div>
</div>

<div class="card">
  <h2>타깃 독자</h2>
  <p>{target}</p>
</div>

<div class="card">
  <h2>이모션 맵</h2>
  <table>
    <thead><tr><th>컷</th><th>감정</th><th>표현</th></tr></thead>
    <tbody>
      {"".join(f'<tr><td>{k}</td><td>[{v[0]}]</td><td>{v[1]}</td></tr>' for k, v in emotion_map.items())}
    </tbody>
  </table>
</div>

<h2>컷별 스크립트</h2>
{cuts_html}

<div class="card">
  <h2>추천 해시태그</h2>
  {hashtags_html}
</div>
"""
    return wrap_html(title, body)


# ──────────────────────────────────────────────
#  Deep Dive 전용 HTML 렌더러
# ──────────────────────────────────────────────

def render_deep_dive_html(md_content: str, ep_num: int, date_str: str) -> str:
    """DM 상세글 마크다운을 노션 스타일 HTML로 변환."""
    title_m = re.search(r'^#\s+(.+)', md_content, re.MULTILINE)
    title = title_m.group(1).strip() if title_m else f"EP.{ep_num} Deep Dive"

    body_html = f"""
<div class="page-header">
  <div class="meta">EP.{ep_num} · {date_str} · DM 심화 학습</div>
  <h1>{title}</h1>
</div>
<div class="card">
{md_to_html(md_content)}
</div>
"""
    return wrap_html(title, body_html, color_accent="#5B5EA6")


# ──────────────────────────────────────────────
#  메인 저장 함수
# ──────────────────────────────────────────────

def save_content(episode_num, script_content, deep_dive_content,
                 base_path="/Users/yun-w/인스타툰/instatoon-agent"):
    date_str = datetime.now().strftime("%Y%m%d")

    scripts_dir    = os.path.join(base_path, "output/scripts")
    deep_dives_dir = os.path.join(base_path, "output/deep_dives")
    os.makedirs(scripts_dir, exist_ok=True)
    os.makedirs(deep_dives_dir, exist_ok=True)

    ep = int(episode_num)

    # MD 저장
    script_md    = os.path.join(scripts_dir,    f"{date_str}_ep{ep}.md")
    deep_dive_md = os.path.join(deep_dives_dir, f"{date_str}_ep{ep}_detail.md")
    with open(script_md, "w", encoding="utf-8") as f:
        f.write(script_content)
    with open(deep_dive_md, "w", encoding="utf-8") as f:
        f.write(deep_dive_content)

    # HTML 저장
    script_html    = os.path.join(scripts_dir,    f"{date_str}_ep{ep}.html")
    deep_dive_html = os.path.join(deep_dives_dir, f"{date_str}_ep{ep}_detail.html")
    with open(script_html, "w", encoding="utf-8") as f:
        f.write(render_script_html(script_content, ep, date_str))
    with open(deep_dive_html, "w", encoding="utf-8") as f:
        f.write(render_deep_dive_html(deep_dive_content, ep, date_str))

    # Checkpoint 업데이트
    checkpoint_file = os.path.join(base_path, "checkpoint.json")
    try:
        with open(checkpoint_file, "r", encoding="utf-8") as f:
            checkpoint_data = json.load(f)
    except Exception:
        checkpoint_data = {"episodes": []}

    checkpoint_data.update({
        "last_updated": datetime.now().isoformat(),
        "status": "completed",
        "last_episode": ep,
    })
    if "episodes" not in checkpoint_data:
        checkpoint_data["episodes"] = []
    checkpoint_data["episodes"].append({
        "ep": ep, "date": date_str,
        "script_md": script_md, "script_html": script_html,
        "deep_dive_md": deep_dive_md, "deep_dive_html": deep_dive_html,
    })
    with open(checkpoint_file, "w", encoding="utf-8") as f:
        json.dump(checkpoint_data, f, indent=4, ensure_ascii=False)

    return (f"EP{ep} 저장 완료\n"
            f"  스크립트 HTML : {script_html}\n"
            f"  Deep Dive HTML: {deep_dive_html}")


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 4:
        print("Usage: python save_all.py <ep_num> <script_md_path> <deep_dive_md_path>")
        sys.exit(1)
    ep_num = sys.argv[1]
    with open(sys.argv[2], "r", encoding="utf-8") as f: script_text = f.read()
    with open(sys.argv[3], "r", encoding="utf-8") as f: deep_text   = f.read()
    print(save_content(ep_num, script_text, deep_text))
