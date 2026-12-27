/* 能华远供站 · 轻量交互脚本（无外部依赖） */
(function () {
  'use strict';
  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }

  document.addEventListener('DOMContentLoaded', function () {
    var EN = (document.documentElement.lang || '').indexOf('en') === 0;

    /* 移动端导航 */
    var header = $('#siteHeader'), navToggle = $('#navToggle');
    if (header && navToggle) {
      navToggle.addEventListener('click', function () {
        var open = header.classList.toggle('nav-open');
        navToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      });
      document.addEventListener('click', function (e) {
        if (header.classList.contains('nav-open') && !header.contains(e.target)) {
          header.classList.remove('nav-open');
          navToggle.setAttribute('aria-expanded', 'false');
        }
      });
      document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape' && header.classList.contains('nav-open')) {
          header.classList.remove('nav-open');
          navToggle.setAttribute('aria-expanded', 'false');
        }
      });
    }

    /* 悬浮客服 */
    var widget = $('#floatConsult'), tab = $('#floatTab'), closeBtn = $('#floatClose');
    if (widget && tab) {
      var setOpen = function (open) {
        widget.classList.toggle('open', open);
        tab.setAttribute('aria-expanded', open ? 'true' : 'false');
      };
      tab.addEventListener('click', function (e) { e.stopPropagation(); setOpen(!widget.classList.contains('open')); });
      if (closeBtn) closeBtn.addEventListener('click', function () { setOpen(false); });
      document.addEventListener('click', function (e) { if (widget.classList.contains('open') && !widget.contains(e.target)) setOpen(false); });
      document.addEventListener('keydown', function (e) { if (e.key === 'Escape') setOpen(false); });
      if (window.matchMedia && window.matchMedia('(hover:hover) and (min-width: 681px)').matches) {
        widget.addEventListener('mouseenter', function () { setOpen(true); });
        widget.addEventListener('mouseleave', function () { setOpen(false); });
      }
    }
    var topBtn = $('#floatTop');
    if (topBtn) topBtn.addEventListener('click', function () { window.scrollTo({ top: 0, behavior: 'smooth' }); });

    /* 文章分类筛选 */
    var filterBtns = $$('.filter-btn');
    if (filterBtns.length) {
      filterBtns.forEach(function (btn) {
        btn.addEventListener('click', function () {
          var cat = btn.getAttribute('data-filter');
          filterBtns.forEach(function (b) { b.classList.toggle('active', b === btn); });
          var cards = $$('.blog-card[data-cat]'), shown = 0;
          cards.forEach(function (c) {
            var ok = (cat === 'all') || (c.getAttribute('data-cat') === cat);
            c.style.display = ok ? '' : 'none';
            if (ok) shown++;
          });
          var empty = $('#blogEmpty');
          if (empty) empty.style.display = shown ? 'none' : 'block';
        });
      });
    }

    /* 在线询价表单（静态站：调用本地邮件客户端） */
    var form = $('#inquiryForm');
    if (form) {
      form.addEventListener('submit', function (e) {
        e.preventDefault();
        var msg = $('#formMessage');
        var name = (form.elements['name'] || {}).value || '';
        var phone = (form.elements['phone'] || {}).value || '';
        var consent = form.elements['consent'];
        function showMsg(text, type) {
          if (!msg) return;
          msg.textContent = text;
          msg.className = 'form-message show ' + type;
        }
        if (!name.trim() || !phone.trim()) {
          showMsg(EN ? 'Please fill in your name and phone number.' : '请填写您的称呼与联系电话。', 'error'); return;
        }
        if (consent && !consent.checked) {
          showMsg(EN ? 'Please tick the privacy consent first. We use your information only to respond to this inquiry.' : '请先勾选同意隐私政策，我们承诺仅将信息用于本次询价沟通。', 'error');
          return;
        }
        function val(n) { return (form.elements[n] || {}).value || ''; }
        var subject = EN
          ? '[Website Inquiry] ' + (val('product') || 'Remote power system') + ' - ' + name
          : '【官网询价】' + (val('product') || '远距离供电系统') + ' - ' + name;
        var body = (EN ? [
          'Name: ' + name,
          'Company / Organisation: ' + val('company'),
          'Phone / WeChat: ' + phone,
          'Email: ' + val('email'),
          'WeChat / WhatsApp: ' + val('im'),
          'Product / solution: ' + val('product'),
          'Site / application: ' + val('application'),
          'Farthest distance & total load: ' + val('capacity'),
          'Requirements: ' + val('message'),
          '', '(Sent from the website inquiry form)'
        ] : [
          '姓名：' + name,
          '公司/单位：' + val('company'),
          '联系电话：' + phone,
          '邮箱：' + val('email'),
          '微信/WhatsApp：' + val('im'),
          '感兴趣的产品：' + val('product'),
          '应用场景/项目类型：' + val('application'),
          '最远距离与总负载：' + val('capacity'),
          '需求说明：' + val('message'),
          '', '（来自官网在线询价表单）'
        ]).join('\r\n');
        var mailto = 'mailto:18766446695@163.com?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(body);
        showMsg(EN ? 'Opening your email client to send the inquiry… If nothing happens, please call or WhatsApp +86 187 6644 6695.' : '正在打开您的邮件客户端发送询价信息… 若未自动弹出，请直接致电 187 6644 6695 或添加微信。', 'ok');
        setTimeout(function () {
          window.location.href = mailto;
          var thanks = form.getAttribute('data-thanks');
          if (thanks) setTimeout(function () { window.location.href = thanks; }, 1400);
        }, 450);
      });
    }
  });
})();