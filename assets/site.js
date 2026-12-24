(function () {
  var d = document, $ = function (s) { return d.querySelector(s); };
  d.documentElement.classList.add('js');

  var btn = $('.menu'), nav = $('#nav');
  btn.hidden = false;
  btn.addEventListener('click', function () {
    btn.setAttribute('aria-expanded', nav.classList.toggle('open'));
  });

  // Bull's-eye map: name the segment under the pointer or keyboard focus
  var out = $('.readout');
  if (out) {
    var rest = out.textContent;
    d.querySelectorAll('.polar a').forEach(function (a) {
      var show = function () { out.textContent = a.dataset.label; };
      var hide = function () { out.textContent = rest; };
      a.addEventListener('mouseenter', show); a.addEventListener('focus', show);
      a.addEventListener('mouseleave', hide); a.addEventListener('blur', hide);
    });
  }

  // Fine line under the header once the page moves
  var top = d.querySelector('.top'), mark = function () { top.classList.toggle('stuck', scrollY > 8); };
  addEventListener('scroll', mark, { passive: true }); mark();

  // Photographs open full size
  var dl = d.createElement('dialog');
  if (dl.showModal) {
    dl.innerHTML = '<img alt=""><p></p><button type="button">Close</button>'; d.body.appendChild(dl);
    d.querySelectorAll('.zoom').forEach(function (a) {
      a.addEventListener('click', function (ev) {
        if (ev.metaKey || ev.ctrlKey || ev.shiftKey) return;
        ev.preventDefault(); var im = dl.querySelector('img'); im.src = a.href; im.alt = a.querySelector('img').alt; dl.querySelector('p').textContent = a.parentNode.querySelector('figcaption').textContent.replace(/([a-z])(ACC|Ascension|American)/, '$1. $2'); dl.showModal();
      });
    });
    dl.addEventListener('click', function () { dl.close(); });
  }

  // Open a test description when a link points at it
  function reveal() {
    var t = location.hash && d.getElementById(location.hash.slice(1));
    if (t && t.tagName === 'DETAILS') { t.open = true; t.scrollIntoView(); }
  }
  addEventListener('hashchange', reveal); reveal();

  d.querySelectorAll('.print').forEach(function (b) { b.hidden = false; b.addEventListener('click', function () { print(); }); });

  d.querySelectorAll('[data-copy]').forEach(function (b) {
    if (!navigator.clipboard) return;
    b.hidden = false;
    b.addEventListener('click', function () {
      navigator.clipboard.writeText(b.dataset.copy).then(function () {
        b.textContent = 'Copied';
        setTimeout(function () { b.textContent = 'Copy'; }, 2000);
      });
    });
  });

  var form = $('.filters');
  if (!form) return;
  form.hidden = false;
  var q = $('#q'), topic = $('#topic'), year = $('#year'), lead = $('#lead');
  var pubs = Array.from(d.querySelectorAll('.pub')), yrs = Array.from(d.querySelectorAll('.yr'));
  var url = new URLSearchParams(location.search);
  q.value = url.get('q') || ''; topic.value = url.get('topic') || ''; year.value = url.get('year') || '';
  lead.checked = url.get('lead') === '1';
  if (topic.selectedIndex < 0) topic.value = '';
  if (year.selectedIndex < 0) year.value = '';

  function apply() {
    var words = q.value.toLowerCase().split(/\s+/).filter(Boolean), n = 0;
    pubs.forEach(function (p) {
      var y = +p.dataset.year;
      var ok = (!topic.value || p.dataset.topic === topic.value) &&
        (!year.value || (year.value === 'early' ? y <= 2021 : y === +year.value)) &&
        (!lead.checked || p.dataset.lead === '1') &&
        words.every(function (w) { return p.dataset.search.indexOf(w) > -1; });
      p.hidden = !ok;
      if (ok) n++;
    });
    yrs.forEach(function (s) { s.hidden = !s.querySelector('.pub:not([hidden])'); });
    $('#count').textContent = n === pubs.length ? n + ' papers' : n + ' of ' + pubs.length + ' papers';
    $('#none').hidden = n > 0;
    var u = new URLSearchParams();
    if (q.value) u.set('q', q.value);
    if (topic.value) u.set('topic', topic.value);
    if (year.value) u.set('year', year.value);
    if (lead.checked) u.set('lead', '1');
    history.replaceState(null, '', location.pathname + (u.toString() ? '?' + u : '') + location.hash);
  }
  form.addEventListener('input', apply);
  form.addEventListener('submit', function (ev) { ev.preventDefault(); });
  form.addEventListener('reset', function () { setTimeout(apply); });
  apply();
})();
