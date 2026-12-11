/* 共用左側選單：讀取 nav-data.js（由 tools/build_site.py 自動產生）的 window.EDU_PAGES */
(function () {
  var pages = window.EDU_PAGES || [];
  var CSS = [
    '.edu-nav{position:fixed;top:0;left:0;bottom:0;width:232px;background:#0f172a;color:#cbd5e1;overflow-y:auto;z-index:50;font-family:"Noto Sans TC",system-ui,sans-serif;transition:transform .2s ease;padding-bottom:24px}',
    'body.edu-has-nav{padding-left:232px}',
    '.edu-nav .edu-brand{display:block;padding:18px 16px;font-size:16px;font-weight:700;color:#fff;text-decoration:none;border-bottom:1px solid #1e293b}',
    '.edu-nav .edu-cat{padding:16px 16px 6px;font-size:12px;color:#64748b;font-weight:700}',
    '.edu-nav a.edu-link{display:block;padding:8px 16px 8px 13px;font-size:14px;line-height:1.4;color:#cbd5e1;text-decoration:none;border-left:3px solid transparent}',
    '.edu-nav a.edu-link:hover{background:#1e293b;color:#fff}',
    '.edu-nav a.edu-link.active{background:#1e293b;color:#fff;font-weight:700;border-left-color:#38bdf8}',
    '.edu-nav a:focus-visible,.edu-nav-toggle:focus-visible{outline:2px solid #38bdf8;outline-offset:-2px}',
    '.edu-nav-toggle{display:none;position:fixed;left:14px;bottom:14px;z-index:60;padding:10px 16px;border:0;border-radius:999px;background:#0f172a;color:#fff;font-size:14px;font-weight:700;box-shadow:0 4px 14px rgba(0,0,0,.25);cursor:pointer;font-family:inherit}',
    '.edu-nav-backdrop{display:none;position:fixed;inset:0;background:rgba(15,23,42,.45);z-index:45}',
    '@media (max-width:1024px){body.edu-has-nav{padding-left:0}.edu-nav{transform:translateX(-100%)}body.edu-nav-open .edu-nav{transform:none}.edu-nav-toggle{display:block}body.edu-nav-open .edu-nav-backdrop{display:block}}',
    '@media (prefers-reduced-motion:reduce){.edu-nav{transition:none}}',
    '@media print{.edu-nav,.edu-nav-toggle,.edu-nav-backdrop{display:none!important}body.edu-has-nav{padding-left:0!important}}'
  ].join('\n');

  function norm(p) {
    p = decodeURIComponent(p || '/').replace(/index\.html$/, '').replace(/\.html$/, '').replace(/\/+$/, '');
    return p || '/';
  }
  function link(href, text, cls) {
    var a = document.createElement('a');
    a.href = href; a.textContent = text; a.className = cls;
    return a;
  }

  function build() {
    var here = norm(location.pathname);
    var style = document.createElement('style');
    style.textContent = CSS;
    document.head.appendChild(style);

    var nav = document.createElement('nav');
    nav.className = 'edu-nav';
    nav.id = 'edu-nav';
    nav.setAttribute('aria-label', '網站選單');
    nav.appendChild(link('/', 'Hawkvents 教育資源', 'edu-brand'));

    var groups = {}, order = [];
    pages.forEach(function (p) {
      if (p.path === '/') return;
      if (!groups[p.category]) { groups[p.category] = []; order.push(p.category); }
      groups[p.category].push(p);
    });
    order.forEach(function (cat) {
      var h = document.createElement('div');
      h.className = 'edu-cat';
      h.textContent = cat;
      nav.appendChild(h);
      groups[cat].forEach(function (p) {
        var a = link(p.path, p.title, 'edu-link');
        if (norm(p.path) === here) { a.classList.add('active'); a.setAttribute('aria-current', 'page'); }
        nav.appendChild(a);
      });
    });

    var toggle = document.createElement('button');
    toggle.type = 'button';
    toggle.className = 'edu-nav-toggle';
    toggle.textContent = '☰ 選單';
    toggle.setAttribute('aria-controls', 'edu-nav');
    toggle.setAttribute('aria-expanded', 'false');

    var backdrop = document.createElement('div');
    backdrop.className = 'edu-nav-backdrop';

    function setOpen(open) {
      document.body.classList.toggle('edu-nav-open', open);
      toggle.setAttribute('aria-expanded', String(open));
    }
    toggle.addEventListener('click', function () { setOpen(!document.body.classList.contains('edu-nav-open')); });
    backdrop.addEventListener('click', function () { setOpen(false); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') setOpen(false); });

    document.body.prepend(backdrop);
    document.body.prepend(toggle);
    document.body.prepend(nav);
    document.body.classList.add('edu-has-nav');
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', build);
  else build();
})();
