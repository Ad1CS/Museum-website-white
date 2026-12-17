// Homepage carousel. Menu highlighting is handled by Django.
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
