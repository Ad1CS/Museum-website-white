// Admin split view: the public page beside the admin form, kept in step with it.
(function () {
  'use strict';

  var split = document.getElementById('mp-split');
  if (!split) return;

  var stage = split.querySelector('.mp-split-preview');
  var frame = document.getElementById('mp-preview-frame');
  var handle = document.getElementById('mp-split-handle');
  var pathLabel = document.getElementById('mp-preview-path');
  var openLink = document.getElementById('mp-preview-open');
  var saveButton = document.getElementById('mp-preview-save');
  var liveStatus = document.getElementById('mp-live-status');
  var liveUrl = split.dataset.liveUrl;
  var body = document.body;

  var listPage = split.classList.contains('mp-split--list');
  var timeline = document.getElementById('ht-editor') && window.initHistoryEditor(stage, frame);
  var KEY_OPEN = listPage ? 'mp-list-preview-open' : 'mp-preview-open';
  if (timeline) KEY_OPEN = 'mp-history-preview-open';
  var mobile = matchMedia('(max-width: 1100px)');
  var KEY_WIDTH = 'mp-preview-width';
  var KEY_MODE = 'mp-preview-mode';
  var DESKTOP_WIDTH = 1440;
  var PHONE_WIDTH = 390;
  var LIVE_DELAY = 700; // ms after the last keystroke

  function store(key, value) {
    try { localStorage.setItem(key, value); } catch (e) { /* private mode */ }
  }
  function load(key) {
    try { return localStorage.getItem(key); } catch (e) { return null; }
  }

  // ── Desktop / phone view ──────────────────────────────────────────────────
  // "Computer" renders the page at full desktop width and scales it down to the
  // panel, so it looks exactly like the real site on a computer.
  var mode = load(KEY_MODE) || (mobile.matches ? 'phone' : 'desktop');
  var modeButtons = document.createElement('span');
  modeButtons.className = 'mp-preview-modes';
  [['desktop', 'Компьютер'], ['phone', 'Телефон']].forEach(function (pair) {
    var button = document.createElement('button');
    button.type = 'button';
    button.className = 'mp-btn mp-mode';
    button.dataset.mode = pair[0];
    button.textContent = pair[1];
    button.addEventListener('click', function () {
      mode = pair[0];
      store(KEY_MODE, mode);
      fit();
    });
    modeButtons.appendChild(button);
  });
  pathLabel.parentNode.insertBefore(modeButtons, pathLabel);

  function fitFrame(target) {
    var available = stage.clientWidth;
    if (!available) return;
    var height = stage.clientHeight - frame.offsetTop;
    var width = mode === 'phone' ? PHONE_WIDTH : DESKTOP_WIDTH;
    var scale = Math.min(1, available / width);
    target.style.width = width + 'px';
    target.style.height = (height / scale) + 'px';
    target.style.transform = 'scale(' + scale + ')';
    target.style.marginLeft = Math.max(0, (available - width * scale) / 2) + 'px';
  }
  function fit() {
    if (timeline) timeline.fit(mode === 'phone' ? PHONE_WIDTH : DESKTOP_WIDTH);
    else fitFrame(frame);
    Array.prototype.forEach.call(modeButtons.children, function (button) {
      button.classList.toggle('is-active', button.dataset.mode === mode);
    });
  }
  window.addEventListener('resize', fit);

  // ── Show / hide ───────────────────────────────────────────────────────────
  function loadSavedPage() {
    if (!frame.hasAttribute('src') && !frame.hasAttribute('srcdoc')) {
      frame.src = split.dataset.previewUrl;
    }
  }

  function setOpen(open) {
    body.classList.toggle('mp-preview-hidden', !open);
    if (!mobile.matches) store(KEY_OPEN, open ? '1' : '0');
    if (open) {
      fit();
      if (needsRefresh) refreshLive();
      else loadSavedPage();
    } else {
      clearTimeout(liveTimer);
    }
  }
  document.getElementById('mp-preview-hide').addEventListener('click', function () { setOpen(false); });
  document.getElementById('mp-preview-show').addEventListener('click', function () { setOpen(true); });
  document.addEventListener('keydown', function (event) {
    if (mobile.matches && event.key === 'Escape') setOpen(false);
  });

  // ── Width (drag the divider) ──────────────────────────────────────────────
  function setWidth(px) {
    var max = split.getBoundingClientRect().width - 420;
    var width = Math.max(320, Math.min(px, max));
    split.style.setProperty('--mp-preview-width', width + 'px');
    return width;
  }
  var savedWidth = parseInt(load(KEY_WIDTH), 10);
  if (savedWidth) setWidth(savedWidth);

  handle.addEventListener('pointerdown', function (event) {
    event.preventDefault();
    handle.setPointerCapture(event.pointerId);
    body.classList.add('mp-dragging');
    function move(e) {
      setWidth(split.getBoundingClientRect().right - e.clientX);
      fit();
    }
    function up(e) {
      handle.releasePointerCapture(e.pointerId);
      body.classList.remove('mp-dragging');
      handle.removeEventListener('pointermove', move);
      handle.removeEventListener('pointerup', up);
      store(KEY_WIDTH, String(setWidth(split.getBoundingClientRect().right - e.clientX)));
    }
    handle.addEventListener('pointermove', move);
    handle.addEventListener('pointerup', up);
  });

  // ── Keep the scroll position across saves, reloads and live updates ───────
  var pagePath = split.dataset.previewUrl;

  function scrollKey(path) { return 'mp-scroll:' + path; }
  function savedScroll() { return parseInt(sessionStorage.getItem(scrollKey(pagePath)), 10) || 0; }

  function onFrameLoad(target) {
    if (timeline) {
      timeline.attach();
      return;
    }
    var win;
    try { win = target.contentWindow; win.document; } catch (e) { return; }
    // A live preview has no address of its own; <base> carries the real one.
    var url = new URL(win.document.baseURI);
    if (url.origin === location.origin) {
      pagePath = url.pathname + url.search;
      pathLabel.textContent = pagePath;
      openLink.href = pagePath;
    }
    var pane = win.document.getElementById('main-content') || win.document.scrollingElement;
    var y = savedScroll();
    if (y) {
      pane.scrollTop = y;
      // Images above may still be loading and push the content down.
      setTimeout(function () { pane.scrollTop = y; }, 400);
    }
    var timer;
    pane.addEventListener('scroll', function () {
      clearTimeout(timer);
      timer = setTimeout(function () {
        try { sessionStorage.setItem(scrollKey(pagePath), String(Math.round(pane.scrollTop))); } catch (e) { /* full */ }
      }, 150);
    }, { passive: true });
  }
  frame.addEventListener('load', function () { onFrameLoad(frame); });

  document.getElementById('mp-preview-reload').addEventListener('click', function () {
    if (frame.hasAttribute('srcdoc')) {
      refreshLive();
    } else {
      try { frame.contentWindow.location.reload(); } catch (e) { frame.src = frame.src; }
    }
  });

  // ── Live preview of unsaved changes ───────────────────────────────────────
  var form = document.querySelector('#content-main form');

  function setStatus(text, state) {
    if (!liveStatus) return;
    liveStatus.textContent = text;
    liveStatus.dataset.state = state || '';
  }

  // Swap in the new page only once it has loaded, so the panel never flashes blank.
  function showHtml(html) {
    var next = document.createElement('iframe');
    next.title = frame.title;
    next.className = 'mp-preview-loading';
    fitFrame(next);
    next.style.top = frame.offsetTop + 'px';
    next.addEventListener('load', function () {
      onFrameLoad(next);
      next.className = '';
      next.style.top = '';
      next.id = 'mp-preview-frame';
      frame.remove();
      frame = next;
    }, { once: true });
    next.srcdoc = html;
    stage.appendChild(next);
  }

  var liveTimer;
  var liveRequest = 0;
  var needsRefresh = false;
  function refreshLive() {
    if (!liveUrl || !form) return;
    needsRefresh = false;
    clearTimeout(liveTimer);
    var data = new FormData(form);
    // Files are uploaded only when saving.
    var fileKeys = [];
    data.forEach(function (value, key) { if (value instanceof File) fileKeys.push(key); });
    fileKeys.forEach(function (key) { data.delete(key); });

    var id = ++liveRequest;
    setStatus('Обновляется…', 'busy');
    fetch(liveUrl, { method: 'POST', body: data, credentials: 'same-origin' })
      .then(function (response) {
        if (id !== liveRequest) return null; // a newer edit is on its way
        if (response.status === 204) {
          loadSavedPage();
          setStatus('Проверьте поля формы: с ошибками предпросмотр не меняется', 'error');
          return null;
        }
        if (!response.ok) throw new Error(response.status);
        return response.text();
      })
      .then(function (html) {
        if (html === null || id !== liveRequest) return;
        showHtml(html);
        setStatus('Не сохранено: так страница будет выглядеть после сохранения', 'dirty');
      })
      .catch(function () {
        if (id !== liveRequest) return;
        loadSavedPage();
        setStatus('Не удалось обновить предпросмотр', 'error');
      });
  }

  if (liveUrl && form && !timeline) {
    var schedule = function (event) {
      if (event.target && event.target.type === 'file') return;
      needsRefresh = true;
      clearTimeout(liveTimer);
      if (!body.classList.contains('mp-preview-hidden')) {
        liveTimer = setTimeout(refreshLive, LIVE_DELAY);
      }
    };
    form.addEventListener('input', schedule);
    form.addEventListener('change', schedule);
    // Rows added or removed in inline blocks.
    document.addEventListener('formset:added', schedule);
    document.addEventListener('formset:removed', schedule);
  }

  // ── "Save and show": Django's "Save and continue editing" ──────────────────
  if (saveButton) {
    var continueButton = form && form.querySelector('input[name="_continue"]');
    if (continueButton) {
      saveButton.addEventListener('click', function () { continueButton.click(); });
    } else {
      saveButton.remove();
    }
  }

  body.classList.add('mp-has-preview');
  function defaultLayout() {
    var preference = load(KEY_OPEN);
    setOpen(!mobile.matches && (preference === '1' || (!listPage && preference === null)));
  }
  mobile.addEventListener('change', defaultLayout);
  defaultLayout();
  new ResizeObserver(fit).observe(stage);
})();
