// Keep the public timeline inside the preview. Only the selected block changes,
// so typing and dragging never reload the page or lose the current viewport.
window.initHistoryEditor = function (stage, frame) {
  'use strict';
  const get = id => document.getElementById(id);
  const editor = get('ht-editor');
  const scroll = get('ht-scroll');
  const canvas = get('ht-canvas');
  const box = get('ht-box');
  const map = get('ht-map');
  const view = get('ht-view');
  const zoom = get('ht-zoom');
  const place = get('ht-place');
  const undo = get('ht-undo');
  const status = get('mp-live-status');
  const form = get('id_text').form;
  const field = name => form.elements.namedItem(name);
  const mobileText = get('ht-mobile-text');
  const number = name => Number(field(name).value);
  const clamp = (n, max) => Math.max(0, Math.min(n, max));
  const positions = ['left_percent', 'top_percent', 'width_percent'];
  const moves = [];
  let block, layer, drag;
  let width = 1440;
  let scale = 1;
  let placing = false;

  function coords() {
    return positions.map(name => Number(field(name).value) || 0);
  }

  function instructions() {
    status.textContent = placing
      ? 'Нажмите на нужное место на ленте. Esc отменяет выбор.'
      : (field('published').checked ? '' : 'Скрыто от посетителей. ') +
        'Перетащите текст за рамку. Потяните за правый край, чтобы изменить ширину.';
  }

  function setPlacing(enabled) {
    placing = enabled;
    place.setAttribute('aria-pressed', String(enabled));
    place.textContent = enabled ? 'Отмена' : 'Поставить текст';
    canvas.classList.toggle('placing', enabled);
    instructions();
  }

  function updateMap() {
    const w = scroll.scrollWidth;
    const h = scroll.scrollHeight;
    if (!w || !h) return;
    view.style.left = 100 * scroll.scrollLeft / w + '%';
    view.style.top = 100 * scroll.scrollTop / h + '%';
    view.style.width = 100 * scroll.clientWidth / w + '%';
    view.style.height = 100 * scroll.clientHeight / h + '%';
    map.setAttribute('aria-valuenow', Math.round(100 * scroll.scrollTop / Math.max(1, h - scroll.clientHeight)));
  }

  function outline() {
    if (!block || !scroll.clientWidth) return;
    const rect = block.getBoundingClientRect();
    const page = layer.getBoundingClientRect();
    box.style.left = (rect.left - page.left) * scale + 'px';
    box.style.top = (rect.top - page.top) * scale + 'px';
    box.style.width = rect.width * scale + 'px';
    box.style.height = Math.max(5, rect.height * scale) + 'px';
    get('ht-marker').style.top = clamp(100 * (rect.top - page.top) / page.height, 99.5) + '%';
    updateMap();
  }

  function find() {
    if (!block || !scroll.clientWidth) return;
    scroll.scrollLeft = canvas.offsetLeft - scroll.offsetLeft + box.offsetLeft + (box.offsetWidth - scroll.clientWidth) / 2;
    scroll.scrollTop = box.offsetTop - Math.max(10, (scroll.clientHeight - box.offsetHeight) / 2);
    updateMap();
  }

  function render() {
    if (!block) return;
    const [x, y, w] = coords();
    const s = block.style;
    s.left = x + '%';
    s.top = y + '%';
    s.width = Math.max(1, w) + '%';
    s.fontFamily = field('font_family').value;
    s.setProperty('--history-font-size', number('font_size_px') || 32);
    s.fontWeight = field('font_weight').value;
    s.fontStyle = field('font_style').value;
    s.textAlign = field('text_align').value;
    s.color = field('color').value;
    s.lineHeight = number('line_height') || 1.1;
    s.setProperty('--history-spacing', number('letter_spacing_px') || 0);
    s.textTransform = field('uppercase').checked ? 'uppercase' : 'none';
    s.textShadow = field('text_shadow').checked ? '0 2px 10px rgba(0,0,0,.45)' : 'none';
    block.textContent = field('text').value || 'Новый текст';
    outline();
  }

  function fit(nextWidth = width) {
    const changed = nextWidth !== width;
    width = nextWidth;
    if (!layer || !scroll.clientWidth) return;
    const center = (scroll.scrollTop + scroll.clientHeight / 2) / Math.max(1, canvas.clientHeight);
    frame.style.width = width + 'px';
    const height = layer.getBoundingClientRect().height;
    frame.style.height = Math.ceil(height) + 'px';
    scale = Math.min(1, scroll.clientWidth / width) * Number(zoom.value);
    frame.style.transform = 'scale(' + scale + ')';
    canvas.style.width = width * scale + 'px';
    canvas.style.height = height * scale + 'px';
    outline();
    if (changed) find();
    else scroll.scrollTop = center * canvas.clientHeight - scroll.clientHeight / 2;
    updateMap();
  }

  function attach() {
    const doc = frame.contentDocument;
    layer = doc.querySelector('.history-text-layer');
    if (!layer) return;
    const background = doc.querySelector('.history-page-bg');
    map.style.backgroundImage = background.dataset.overview
      ? 'url("' + background.dataset.overview + '")'
      : frame.contentWindow.getComputedStyle(background).backgroundImage;
    block = Array.from(layer.children).find(el => el.dataset.blockId === editor.dataset.block);
    // New and unpublished blocks exist only in this editor's browser.
    if (!block) {
      block = doc.createElement('div');
      block.className = 'history-text-block';
      layer.appendChild(block);
    }
    block.style.zIndex = 1;
    box.hidden = false;
    render();
    fit();
    find();
    instructions();
    doc.fonts.ready.then(outline);
  }

  function remember() {
    moves.push(positions.map(name => field(name).value));
    if (moves.length > 50) moves.shift();
    undo.disabled = false;
  }

  function write(index, value) {
    field(positions[index]).value = String(Math.round(value * 10000) / 10000);
  }

  function move(x, y) {
    write(0, clamp(x, 100 - coords()[2]));
    write(1, clamp(y, 100 - 100 * box.offsetHeight / canvas.clientHeight));
    render();
  }

  function point(event) {
    const rect = canvas.getBoundingClientRect();
    return [100 * (event.clientX - rect.left) / rect.width, 100 * (event.clientY - rect.top) / rect.height];
  }

  box.addEventListener('pointerdown', event => {
    if (event.button !== 0 || placing) return;
    event.preventDefault();
    box.focus({preventScroll: true});
    box.setPointerCapture(event.pointerId);
    drag = {start: point(event), origin: coords(), resize: event.target === get('ht-resize'), moved: false};
  });
  box.addEventListener('pointermove', event => {
    if (!drag || !box.hasPointerCapture(event.pointerId)) return;
    if (!drag.moved) remember();
    drag.moved = true;
    const [x, y, w] = drag.origin;
    const [px, py] = point(event);
    if (drag.resize) {
      write(2, Math.max(1, clamp(w + px - drag.start[0], 100 - x)));
      render();
    } else {
      move(x + px - drag.start[0], y + py - drag.start[1]);
    }
  });
  box.addEventListener('lostpointercapture', () => { drag = null; });
  box.addEventListener('keydown', event => {
    if (!['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(event.key)) return;
    event.preventDefault();
    if (!event.repeat) remember();
    const [x, y] = coords();
    const step = event.shiftKey ? 10 : 1;
    const dx = Number(event.key === 'ArrowRight') - Number(event.key === 'ArrowLeft');
    const dy = Number(event.key === 'ArrowDown') - Number(event.key === 'ArrowUp');
    move(x + dx * step * 100 / width, y + dy * step * 100 / layer.clientHeight);
  });
  canvas.addEventListener('click', event => {
    if (!placing || !block) return;
    remember();
    const [x, y] = point(event);
    move(x - coords()[2] / 2, y - 50 * box.offsetHeight / canvas.clientHeight);
    setPlacing(false);
    box.focus({preventScroll: true});
  });
  place.addEventListener('click', () => setPlacing(!placing));
  document.addEventListener('keydown', event => {
    if (placing && event.key === 'Escape') {
      event.stopImmediatePropagation();
      setPlacing(false);
    }
  }, true);
  undo.addEventListener('click', () => {
    moves.pop().forEach((value, i) => { field(positions[i]).value = value; });
    undo.disabled = !moves.length;
    setPlacing(false);
    render();
    find();
  });
  get('ht-find').addEventListener('click', () => { setPlacing(false); find(); });
  zoom.addEventListener('change', () => { fit(); find(); });
  function jump(event) {
    const rect = map.getBoundingClientRect();
    scroll.scrollTop = (event.clientY - rect.top) / rect.height * scroll.scrollHeight - scroll.clientHeight / 2;
    scroll.scrollLeft = (event.clientX - rect.left) / rect.width * scroll.scrollWidth - scroll.clientWidth / 2;
  }
  map.addEventListener('pointerdown', event => { map.setPointerCapture(event.pointerId); jump(event); });
  map.addEventListener('pointermove', event => { if (map.hasPointerCapture(event.pointerId)) jump(event); });
  map.addEventListener('keydown', event => {
    const targets = {Home: 0, End: scroll.scrollHeight, ArrowUp: scroll.scrollTop - scroll.clientHeight / 2,
      ArrowDown: scroll.scrollTop + scroll.clientHeight / 2};
    if (Object.hasOwn(targets, event.key)) {
      event.preventDefault();
      scroll.scrollTop = targets[event.key];
    }
  });
  scroll.addEventListener('scroll', updateMap, {passive: true});
  function sync(event) {
    if (event.target === field('text')) mobileText.value = event.target.value;
    if (!block || !event.target.name) return;
    render();
    instructions();
    const rect = box.getBoundingClientRect();
    const bounds = scroll.getBoundingClientRect();
    if (rect.top >= bounds.bottom || rect.bottom <= bounds.top || rect.left >= bounds.right || rect.right <= bounds.left) find();
  }
  form.addEventListener('input', sync);
  form.addEventListener('change', sync);
  // The phone preview covers the form. Edit the same text without closing it.
  mobileText.value = field('text').value;
  mobileText.addEventListener('input', () => {
    field('text').value = mobileText.value;
    field('text').dispatchEvent(new Event('input', {bubbles: true}));
  });
  // The phone keyboard can shrink the visual viewport without resizing the page.
  const narrow = window.matchMedia('(max-width: 1100px)');
  const viewport = window.visualViewport;
  function sizePanel() {
    const phone = narrow.matches;
    const available = viewport ? viewport.height : innerHeight;
    stage.classList.toggle('ht-compact', phone && available < 505);
    stage.style.top = phone && viewport ? viewport.offsetTop + 10 + 'px' : '';
    stage.style.height = phone ? Math.max(0, available - 20) + 'px'
      : Math.max(340, innerHeight - Math.max(12, stage.getBoundingClientRect().top) - 14) + 'px';
  }
  window.addEventListener('scroll', sizePanel, {passive: true});
  window.addEventListener('resize', sizePanel);
  if (viewport) {
    viewport.addEventListener('scroll', sizePanel);
    viewport.addEventListener('resize', sizePanel);
  }
  const locate = document.createElement('button');
  locate.type = 'button';
  locate.className = 'mp-btn';
  locate.textContent = 'Показать текст на ленте';
  field('left_percent').closest('fieldset').querySelector('.description').append(' ', locate);
  locate.addEventListener('click', () => {
    get('mp-preview-show').click();
    sizePanel();
    find();
  });
  get('mp-preview-show').addEventListener('click', () => requestAnimationFrame(() => {
    sizePanel();
    find();
  }));
  requestAnimationFrame(sizePanel);
  new ResizeObserver(() => {
    fit();
    if (document.activeElement === mobileText) find();
  }).observe(scroll);
  return {attach, fit};
};
