// Simple interactions: mobile nav, active link, year, reveal-on-scroll.
var revealObserver = new IntersectionObserver(function (entries) {
  entries.forEach(function (entry) {
    if (entry.isIntersecting) {
      entry.target.classList.add('in');
      revealObserver.unobserve(entry.target);
    }
  });
}, { threshold: 0.12 });

document.addEventListener('DOMContentLoaded', function () {
  // Mobile navigation toggle.
  var toggle = document.querySelector('.nav-toggle');
  var nav = document.getElementById('site-nav');
  if (toggle && nav) {
    toggle.addEventListener('click', function () {
      nav.classList.toggle('open');
    });
  }

  // Current year in footer.
  var year = document.getElementById('year');
  if (year) year.textContent = new Date().getFullYear();

  // Mark the active nav link based on the current page filename.
  var file = (location.pathname.split('/').pop() || 'index.html').toLowerCase();
  document.querySelectorAll('.nav a').forEach(function (a) {
    var href = (a.getAttribute('href') || '').toLowerCase();
    if (href === file || (file === '' && href === 'index.html')) {
      a.classList.add('active');
    }
  });

  // Reveal-on-scroll, applied automatically to common content blocks.
  document.querySelectorAll(
    '.card, .news-card, .g-item, .check-list li, .stats > div, .split > *, .tag, .lead, .form-card, .donate-box, .page-banner h1, .page-banner p'
  ).forEach(function (el) {
    el.classList.add('reveal');
    revealObserver.observe(el);
  });
});
