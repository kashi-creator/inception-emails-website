(function () {
  var d = document, root = d.documentElement, still = matchMedia('(prefers-reduced-motion: reduce)');
  // menu
  var menu = d.querySelector('dialog.menu'), opens = d.querySelectorAll('[data-menu]');
  opens.forEach(function (b) { b.addEventListener('click', function () { menu.showModal(); root.style.overflow = 'hidden'; }); });
  menu.addEventListener('close', function () { root.style.overflow = ''; });
  menu.addEventListener('click', function (e) { if (e.target.closest('a,[data-close]')) menu.close(); });
  // opening film: phone or desktop cut, with a real pause button
  var film = d.querySelector('video.film'), btn = d.querySelector('[data-pause]');
  function label() { var off = film.paused; btn.classList.toggle('off', off); btn.lastElementChild.textContent = off ? 'Play motion' : 'Pause motion'; }
  var portrait = matchMedia('(max-aspect-ratio: 4/5)').matches;
  film.poster = portrait ? film.dataset.posterTall : film.dataset.posterWide;
  var held = still.matches;
  function load() { if (!film.src) film.src = portrait ? film.dataset.tall : film.dataset.wide; }
  if (!held) { load(); film.play().catch(function () {}); }
  btn.addEventListener('click', function () { if (film.paused) { held = false; load(); film.play().catch(function () {}); } else { held = true; film.pause(); } });
  film.addEventListener('play', label); film.addEventListener('pause', label); label();
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (e) { if (held) return; if (e[0].isIntersecting) film.play().catch(function () {}); else film.pause(); }).observe(film);
    var io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }); }, { rootMargin: '0px 0px -8% 0px' });
    d.querySelectorAll('.rise').forEach(function (x) { io.observe(x); });
  } else d.querySelectorAll('.rise').forEach(function (x) { x.classList.add('in'); });
  // header and proof
  var top = d.querySelector('.top'), proof = d.querySelector('.proof'), stats = d.querySelectorAll('.stat'), due = false;
  function frame() {
    due = false; top.classList.toggle('on', scrollY > 60);
    if (!proof || still.matches) return;
    var r = proof.getBoundingClientRect(), p = Math.min(1, Math.max(0, -r.top / (r.height - innerHeight)));
    proof.style.setProperty('--p', Math.min(1, p / .38).toFixed(4));
    var last = stats.length - 1, at = last < 2 ? (p < .56 ? 0 : 1) : Math.min(last, Math.floor(p * (last + 1)));
    stats.forEach(function (s, i) { s.classList.toggle('now', i === at); });
  }
  addEventListener('scroll', function () { if (!due) { due = true; requestAnimationFrame(frame); } }, { passive: true });
  addEventListener('resize', frame); frame();
  // copy email
  d.querySelectorAll('[data-copy]').forEach(function (b) {
    b.addEventListener('click', function () { navigator.clipboard.writeText(b.dataset.copy).then(function () { b.textContent = 'Copied'; setTimeout(function () { b.textContent = 'Copy email'; }, 1800); }, function () { b.textContent = b.dataset.copy; }); });
  });
  // old bookmarks to the MSP questions
  if (location.pathname === '/' && location.hash === '#faq') location.replace('/msp#faq');
})();
