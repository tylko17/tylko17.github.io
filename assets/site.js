// Shared behaviour for the project pages: theme switch, charts, video, sticky bar, keyboard paging.
(function () {
  var root = document.documentElement;

  // Theme switch. Same storage key as the home page, so the choice carries across.
  var sw = document.getElementById('theme-switch');
  function apply(name, save) {
    root.setAttribute('data-theme', name);
    if (sw) sw.setAttribute('aria-checked', String(name === 'dark'));
    if (save) { try { localStorage.setItem('theme', name); } catch (e) {} }
  }
  apply(root.getAttribute('data-theme') === 'dark' ? 'dark' : 'light', false);
  if (sw) sw.addEventListener('click', function () { apply(root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark', true); });
  try {
    matchMedia('(prefers-color-scheme: dark)').addEventListener('change', function (e) {
      var saved = null;
      try { saved = localStorage.getItem('theme'); } catch (err) {}
      if (saved !== 'light' && saved !== 'dark') apply(e.matches ? 'dark' : 'light', false);
    });
  } catch (e) {}

  // Charts: <div data-fig="name"> gets the SVG from assets/figures.js.
  var figs = window.FIGS || {};
  document.querySelectorAll('[data-fig]').forEach(function (el) { if (figs[el.dataset.fig]) el.innerHTML = figs[el.dataset.fig]; });

  // Videos play muted on a loop while on screen. With reduced motion they wait for the play button.
  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  document.querySelectorAll('video[data-loop]').forEach(function (v) {
    var btn = v.parentNode.querySelector('.play');
    function label() { if (btn) btn.textContent = v.paused ? 'Play' : 'Pause'; }
    v.muted = true; v.loop = true; v.playsInline = true;
    if (btn) btn.addEventListener('click', function () { v.paused ? v.play() : v.pause(); });
    v.addEventListener('play', label); v.addEventListener('pause', label);
    if (!reduce && 'IntersectionObserver' in window) {
      new IntersectionObserver(function (es) {
        es.forEach(function (e) { if (e.isIntersecting) { var p = v.play(); if (p && p.catch) p.catch(function () {}); } else v.pause(); });
      }, { threshold: 0.25 }).observe(v);
    }
    label();
  });

  // Hairline under the bar once the page has scrolled.
  var bar = document.querySelector('.bar');
  if (bar) {
    var onScroll = function () { bar.classList.toggle('is-stuck', window.scrollY > 8); };
    addEventListener('scroll', onScroll, { passive: true }); onScroll();
  }

  // Left and right arrows page between projects.
  document.addEventListener('keydown', function (e) {
    if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
    var t = e.target;
    if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT|VIDEO)$/.test(t.tagName))) return;
    var a = document.querySelector(e.key === 'ArrowLeft' ? 'a[rel="prev"]' : e.key === 'ArrowRight' ? 'a[rel="next"]' : null);
    if (a) location.href = a.href;
  });
})();
