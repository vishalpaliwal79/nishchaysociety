// ── Reveal-on-scroll (smooth, no glitch) ────────────────────────────────────
// Only animate elements BELOW the initial viewport. Elements already visible
// on load get .no-anim so they never flicker or cause layout jumps.
var revealObserver = new IntersectionObserver(function (entries) {
  entries.forEach(function (entry) {
    if (entry.isIntersecting) {
      entry.target.classList.add('in');
      revealObserver.unobserve(entry.target);
    }
  });
}, {
  threshold: 0.08,
  rootMargin: '0px 0px -40px 0px'   // trigger slightly before element hits edge
});

function setupReveal() {
  var vp = window.innerHeight;
  document.querySelectorAll(
    '.card, .news-card, .g-item, .check-list li, ' +
    '.stats > div, .split > *, .tag, .lead, ' +
    '.form-card, .donate-box'
  ).forEach(function (el) {
    var rect = el.getBoundingClientRect();
    if (rect.top < vp - 20) {
      // Already visible — skip animation entirely
      el.classList.add('no-anim');
    } else {
      el.classList.add('reveal');
      revealObserver.observe(el);
    }
  });
}

// ── DOMContentLoaded ─────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', function () {

  // Mobile navigation toggle
  var toggle = document.querySelector('.nav-toggle');
  var nav = document.getElementById('site-nav');
  if (toggle && nav) {
    toggle.addEventListener('click', function () {
      nav.classList.toggle('open');
      toggle.setAttribute('aria-expanded', nav.classList.contains('open'));
    });
    // Close nav when a link inside is clicked (mobile UX)
    nav.querySelectorAll('a').forEach(function (a) {
      a.addEventListener('click', function () { nav.classList.remove('open'); });
    });
  }

  // Current year in footer
  var year = document.getElementById('year');
  if (year) year.textContent = new Date().getFullYear();

  // Mark active nav link by page filename
  var file = (location.pathname.split('/').pop() || 'index.html').toLowerCase();
  document.querySelectorAll('.nav a').forEach(function (a) {
    var href = (a.getAttribute('href') || '').toLowerCase();
    if (href === file || (file === '' && href === 'index.html')) {
      a.classList.add('active');
    }
  });

  // Setup reveal after a minimal delay so layout is stable
  setTimeout(setupReveal, 60);
});
