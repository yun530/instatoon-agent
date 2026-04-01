/* =============================================
   Instatoon Deep Dive — Inline Editor
   ============================================= */

(function () {
  'use strict';

  const STORAGE_KEY = 'instatoon_edit_' + location.pathname;
  let editMode = false;

  // ── 1. 툴바 생성 ──────────────────────────────
  function createToolbar() {
    const bar = document.createElement('div');
    bar.id = 'editor-toolbar';
    bar.innerHTML = `
      <div class="et-group">
        <button id="et-toggle" class="et-btn et-primary">✏️ 편집 모드</button>
      </div>
      <div class="et-group" id="et-edit-tools" style="display:none">
        <button id="et-img" class="et-btn">🖼️ 사진 추가</button>
        <button id="et-save" class="et-btn et-success">💾 저장</button>
        <button id="et-export" class="et-btn">⬇️ HTML 내보내기</button>
        <button id="et-reset" class="et-btn et-danger">↩️ 초기화</button>
      </div>
      <span id="et-status" class="et-status"></span>
      <input id="et-file-input" type="file" accept="image/*" style="display:none" multiple>
    `;
    document.body.prepend(bar);

    // 툴바 높이만큼 body에 패딩 추가
    document.body.style.paddingTop = '56px';
  }

  // ── 2. 편집 가능 영역 설정 ──────────────────────
  function getEditableEls() {
    return document.querySelectorAll(
      '.card, .callout, blockquote, .ep-card-body, ' +
      '.about-box, .page-header h1, .page-header p, ' +
      '.ep-title, .ep-desc, .ep-tags, .footer-cta, ' +
      'h2, h3, p, li, td, th'
    );
  }

  function enableEdit() {
    getEditableEls().forEach(el => {
      el.contentEditable = 'true';
      el.classList.add('et-editable');
    });
    // 이미지도 클릭해서 삭제 가능하게
    document.querySelectorAll('.et-inserted-img').forEach(attachImgControls);
    setStatus('✏️ 편집 중 — 텍스트를 클릭해서 바로 수정하세요');
  }

  function disableEdit() {
    getEditableEls().forEach(el => {
      el.contentEditable = 'false';
      el.classList.remove('et-editable');
    });
    setStatus('');
  }

  // ── 3. 이미지 삽입 ────────────────────────────
  function insertImages(files) {
    if (!editMode) { alert('편집 모드를 먼저 켜주세요!'); return; }

    Array.from(files).forEach(file => {
      const reader = new FileReader();
      reader.onload = (e) => {
        const wrapper = document.createElement('div');
        wrapper.className = 'et-img-wrapper';
        wrapper.innerHTML = `
          <img src="${e.target.result}" class="et-inserted-img" alt="${file.name}">
          <div class="et-img-controls">
            <button class="et-img-btn" data-action="up">↑ 위로</button>
            <button class="et-img-btn" data-action="left">← 왼쪽</button>
            <button class="et-img-btn" data-action="center">가운데</button>
            <button class="et-img-btn" data-action="right">오른쪽 →</button>
            <button class="et-img-btn et-danger" data-action="delete">🗑️ 삭제</button>
          </div>
        `;
        // 선택된 위치 또는 main 끝에 삽입
        const sel = window.getSelection();
        let insertTarget = document.querySelector('main') || document.querySelector('.container');
        if (sel && sel.rangeCount && editMode) {
          const range = sel.getRangeAt(0);
          const node = range.commonAncestorContainer;
          const card = node.closest ? node.closest('.card, .callout, main, .container') : null;
          if (card) insertTarget = card;
        }
        insertTarget.appendChild(wrapper);
        attachImgControls(wrapper);
        autoSave();
        setStatus('✅ 사진이 추가됐어요');
      };
      reader.readAsDataURL(file);
    });
  }

  function attachImgControls(wrapper) {
    wrapper.querySelectorAll('.et-img-btn').forEach(btn => {
      btn.onclick = (e) => {
        e.stopPropagation();
        const img = wrapper.querySelector('img');
        const action = btn.dataset.action;
        if (action === 'delete') { wrapper.remove(); autoSave(); }
        else if (action === 'left')   { img.style.cssText = 'float:left;margin:0 16px 12px 0;max-width:50%'; }
        else if (action === 'right')  { img.style.cssText = 'float:right;margin:0 0 12px 16px;max-width:50%'; }
        else if (action === 'center') { img.style.cssText = 'display:block;margin:12px auto;max-width:100%;float:none'; }
        else if (action === 'up') {
          const prev = wrapper.previousElementSibling;
          if (prev) wrapper.parentNode.insertBefore(wrapper, prev);
        }
        autoSave();
      };
    });
  }

  // ── 4. 자동저장 & 불러오기 ─────────────────────
  function autoSave() {
    const container = document.querySelector('main, .container');
    if (!container) return;
    localStorage.setItem(STORAGE_KEY, container.innerHTML);
    flashStatus('💾 자동저장 완료');
  }

  function loadSaved() {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (!saved) return false;
    const container = document.querySelector('main, .container');
    if (container) {
      container.innerHTML = saved;
      // 저장된 이미지에 컨트롤 재연결
      container.querySelectorAll('.et-img-wrapper').forEach(attachImgControls);
    }
    return true;
  }

  function resetSaved() {
    if (!confirm('저장된 내용을 모두 지우고 원본으로 돌아갈까요?')) return;
    localStorage.removeItem(STORAGE_KEY);
    location.reload();
  }

  // ── 5. HTML 내보내기 ──────────────────────────
  function exportHTML() {
    // 컨트롤 버튼 숨기고 export
    document.querySelectorAll('.et-img-controls').forEach(c => c.style.display = 'none');
    document.querySelectorAll('.et-editable').forEach(el => {
      el.contentEditable = 'false';
      el.classList.remove('et-editable');
    });

    const clone = document.documentElement.cloneNode(true);
    // 툴바 제거
    clone.querySelector('#editor-toolbar')?.remove();
    // editor.js 스크립트 태그 제거
    clone.querySelectorAll('script').forEach(s => {
      if (s.src && s.src.includes('editor.js')) s.remove();
      if (s.textContent.includes('editor')) s.remove();
    });
    // body padding 제거
    clone.querySelector('body').style.paddingTop = '';

    const html = '<!DOCTYPE html>\n' + clone.outerHTML;
    const blob = new Blob([html], { type: 'text/html;charset=utf-8' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = location.pathname.split('/').pop() || 'deep_dive.html';
    a.click();

    // 컨트롤 복원
    document.querySelectorAll('.et-img-controls').forEach(c => c.style.display = '');
    if (editMode) enableEdit();
    setStatus('⬇️ 다운로드 완료!');
  }

  // ── 6. 상태 메시지 ────────────────────────────
  let statusTimer;
  function setStatus(msg) {
    document.getElementById('et-status').textContent = msg;
  }
  function flashStatus(msg) {
    setStatus(msg);
    clearTimeout(statusTimer);
    statusTimer = setTimeout(() => setStatus(editMode ? '✏️ 편집 중 — 텍스트를 클릭해서 바로 수정하세요' : ''), 2000);
  }

  // ── 7. 이벤트 바인딩 ──────────────────────────
  function bindEvents() {
    document.getElementById('et-toggle').onclick = () => {
      editMode = !editMode;
      const btn = document.getElementById('et-toggle');
      const tools = document.getElementById('et-edit-tools');
      if (editMode) {
        btn.textContent = '✅ 편집 완료';
        btn.classList.add('et-active');
        tools.style.display = 'flex';
        enableEdit();
      } else {
        btn.textContent = '✏️ 편집 모드';
        btn.classList.remove('et-active');
        tools.style.display = 'none';
        disableEdit();
        autoSave();
      }
    };

    document.getElementById('et-img').onclick = () => {
      document.getElementById('et-file-input').click();
    };

    document.getElementById('et-file-input').onchange = (e) => {
      insertImages(e.target.files);
      e.target.value = '';
    };

    // 드래그 앤 드롭으로도 이미지 삽입
    document.addEventListener('dragover', e => e.preventDefault());
    document.addEventListener('drop', e => {
      e.preventDefault();
      if (editMode && e.dataTransfer.files.length) {
        insertImages(e.dataTransfer.files);
      }
    });

    document.getElementById('et-save').onclick = () => { autoSave(); };
    document.getElementById('et-export').onclick = exportHTML;
    document.getElementById('et-reset').onclick = resetSaved;
  }

  // ── 8. 스타일 주입 ────────────────────────────
  function injectStyles() {
    const style = document.createElement('style');
    style.textContent = `
      #editor-toolbar {
        position: fixed;
        top: 0; left: 0; right: 0;
        z-index: 9999;
        background: #1a1a2e;
        color: white;
        padding: 0 16px;
        height: 56px;
        display: flex;
        align-items: center;
        gap: 10px;
        box-shadow: 0 2px 12px rgba(0,0,0,0.3);
        flex-wrap: nowrap;
        overflow-x: auto;
      }
      .et-group { display: flex; gap: 6px; align-items: center; }
      .et-btn {
        background: #2d2d4e;
        color: white;
        border: 1px solid #444;
        border-radius: 7px;
        padding: 5px 12px;
        font-size: 0.82rem;
        font-weight: 600;
        cursor: pointer;
        white-space: nowrap;
        transition: background 0.15s;
      }
      .et-btn:hover { background: #3d3d6e; }
      .et-btn.et-primary { background: #5B5EA6; border-color: #7b7ec4; }
      .et-btn.et-primary:hover { background: #7b7ec4; }
      .et-btn.et-active { background: #22c55e; border-color: #16a34a; }
      .et-btn.et-success { background: #166534; border-color: #22c55e; }
      .et-btn.et-success:hover { background: #22c55e; }
      .et-btn.et-danger { background: #7f1d1d; border-color: #ef4444; }
      .et-btn.et-danger:hover { background: #ef4444; }
      .et-status {
        font-size: 0.78rem;
        color: #9ca3af;
        margin-left: auto;
        white-space: nowrap;
      }

      /* 편집 중 하이라이트 */
      .et-editable:hover {
        outline: 2px dashed #5B5EA6;
        outline-offset: 2px;
        border-radius: 4px;
      }
      .et-editable:focus {
        outline: 2px solid #5B5EA6;
        outline-offset: 2px;
        border-radius: 4px;
        background: rgba(91,94,166,0.04);
      }

      /* 삽입된 이미지 */
      .et-img-wrapper {
        position: relative;
        margin: 16px 0;
        clear: both;
      }
      .et-inserted-img {
        max-width: 100%;
        border-radius: 10px;
        display: block;
        margin: 0 auto;
        box-shadow: 0 4px 16px rgba(0,0,0,0.12);
      }
      .et-img-controls {
        display: flex;
        gap: 6px;
        flex-wrap: wrap;
        margin-top: 8px;
        padding: 8px;
        background: #f0f0f5;
        border-radius: 8px;
      }
      .et-img-btn {
        background: white;
        border: 1px solid #d1d5db;
        border-radius: 6px;
        padding: 3px 10px;
        font-size: 0.75rem;
        cursor: pointer;
        transition: background 0.1s;
      }
      .et-img-btn:hover { background: #e5e7eb; }
      .et-img-btn.et-danger { color: #dc2626; border-color: #fca5a5; }
      .et-img-btn.et-danger:hover { background: #fee2e2; }
    `;
    document.head.appendChild(style);
  }

  // ── 9. 초기화 ─────────────────────────────────
  function init() {
    injectStyles();
    createToolbar();
    bindEvents();

    // 저장된 내용 있으면 불러오기
    if (localStorage.getItem(STORAGE_KEY)) {
      const restored = loadSaved();
      if (restored) {
        setTimeout(() => setStatus('💾 이전에 저장한 내용을 불러왔어요'), 300);
      }
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
