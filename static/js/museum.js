/* museum.js — Ленинградский мясокомбинат им. С.М. Кирова */

// ============================================================
// MOBILE DRAWER
// ============================================================
function toggleDrawer() {
  const drawer = document.getElementById('mobile-drawer');
  const hamburger = document.getElementById('hamburger');
  if (!drawer) return;
  const isOpen = drawer.classList.contains('open');
  drawer.classList.toggle('open', !isOpen);
  hamburger.classList.toggle('open', !isOpen);
  hamburger.setAttribute('aria-expanded', String(!isOpen));
  document.body.style.overflow = isOpen ? '' : 'hidden';
}

function closeDrawer(e) {
  if (e.target === document.getElementById('mobile-drawer')) {
    closeDrawerDirect();
  }
}

function closeDrawerDirect() {
  const drawer = document.getElementById('mobile-drawer');
  const hamburger = document.getElementById('hamburger');
  if (!drawer) return;
  drawer.classList.remove('open');
  hamburger.classList.remove('open');
  hamburger.setAttribute('aria-expanded', 'false');
  document.body.style.overflow = '';
}

// Close drawer on Escape
document.addEventListener('keydown', function (e) {
  if (e.key === 'Escape') {
    closeDrawerDirect();
  }
});

// ============================================================
// ACTIVE NAV HIGHLIGHT
// Ensures correct item is highlighted based on current path
// ============================================================
document.addEventListener('DOMContentLoaded', function () {
  // baseURI equals the page address, except in the admin's live preview (set by <base>).
  const path = new URL(document.baseURI).pathname;
  document.querySelectorAll('.site-nav a, .mobile-nav-links a, .bottom-nav-btn').forEach(function (link) {
    const href = link.getAttribute('href');
    if (href && (href === '/' ? path === '/' : path.startsWith(href))) {
      link.classList.add('active');
    }
  });
});

// ============================================================
// CAROUSEL
// ============================================================
const recentRow = document.getElementById('recent-carousel');
if (recentRow) {
  const wrap = recentRow.parentElement;
  const next = wrap.querySelector('.recent-arrow');
  // Fit whole cards between the left edge and the arrow, including on phones.
  function fitCards() {
    const target = parseFloat(getComputedStyle(recentRow).getPropertyValue('--card-width'));
    next.hidden = recentRow.children.length <= Math.round(wrap.clientWidth / target);
    const count = Math.max(1, Math.round(recentRow.clientWidth / target));
    recentRow.style.setProperty('--card-basis', (100 / count) + '%');
  }
  new ResizeObserver(fitCards).observe(wrap);
  matchMedia('(max-height: 520px)').addEventListener('change', fitCards);
  next.addEventListener('click', () => {
    const end = recentRow.scrollWidth - recentRow.clientWidth;
    recentRow.scrollTo({
      left: recentRow.scrollLeft >= end - 1 ? 0 : recentRow.scrollLeft + recentRow.clientWidth,
      behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth',
    });
  });
}

// ============================================================
// SMOOTH SCROLL for anchor links
// ============================================================
document.querySelectorAll('a[href^="#"]').forEach(function (a) {
  a.addEventListener('click', function (e) {
    const target = document.querySelector(this.getAttribute('href'));
    if (target) {
      e.preventDefault();
      target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  });
});
