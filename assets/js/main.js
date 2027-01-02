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

    /* 在线询价表单：配置了 Web3Forms Access Key 时，提交后直接 POST 发送到公司邮箱；
       未配置时回退为本地邮件客户端（mailto）。 */
    var form = $('#inquiryForm');
    if (form) {
      var sending = false;
      form.addEventListener('submit', function (e) {
        e.preventDefault();
        if (sending) return;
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
        var keyEl = form.elements['access_key'];
        var key = keyEl ? String(keyEl.value || '').trim() : '';
        var endpoint = form.getAttribute('data-endpoint') || 'https://api.web3forms.com/submit';

        if (!key) {
          /* 未配置直发服务：回退为打开本地邮件客户端 */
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
          return;
        }

        /* 直发模式：POST 到 Web3Forms，询盘内容直接投递到 18766446695@163.com */
        var payload = {};
        Array.prototype.forEach.call(form.elements, function (el) {
          if (!el.name || el.disabled) return;
          if (el.type === 'checkbox') {
            if (el.name === 'consent') payload.consent = el.checked ? 'yes' : 'no';
            else if (el.checked) payload[el.name] = el.value || 'on';
            return;
          }
          if (el.type === 'submit' || el.type === 'button') return;
          payload[el.name] = (el.value || '').trim();
        });
        payload.access_key = key;
        payload.subject = subject;
        payload.from_name = payload.from_name || (EN ? 'NH POWER Website Inquiry' : '能华官网站内询盘');
        payload.page_url = window.location.href;
        var btn = form.querySelector('button[type="submit"]');
        var btnText = btn ? btn.textContent : '';
        sending = true;
        if (btn) { btn.disabled = true; btn.textContent = EN ? 'Sending…' : '正在发送…'; }
        showMsg(EN ? 'Sending your inquiry…' : '正在发送询价信息…', 'ok');
        function done(ok, info) {
          sending = false;
          if (btn) { btn.disabled = false; btn.textContent = btnText; }
          if (ok) {
            showMsg(EN
              ? 'Thank you! Your inquiry has been sent to our engineer. We will reply within one business day. For anything urgent call 0531-68684888.'
              : '提交成功！您的询价已直接发送到我们的邮箱，工程师将在 1 个工作日内联系您；加急请致电 0531-68684888。', 'ok');
            form.reset();
            var thanks = form.getAttribute('data-thanks');
            if (thanks) setTimeout(function () { window.location.href = thanks; }, 2500);
          } else {
            showMsg((EN ? 'Sending failed' : '发送失败') + (info ? ' (' + info + ')' : '') + (EN
              ? '. Please call 0531-68684888, WhatsApp +86 187 6644 6695, or email 18766446695@163.com.'
              : '，请直接致电 0531-68684888、添加微信 187 6644 6695，或发邮件至 18766446695@163.com。'), 'error');
          }
        }
        fetch(endpoint, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
          body: JSON.stringify(payload)
        }).then(function (res) {
          return res.json().catch(function () { return {}; }).then(function (data) {
            done(!!(data && data.success), (data && data.message) || '');
          });
        }).catch(function () {
          done(false, EN ? 'network error' : '网络异常');
        });
      });
    }
  });
})();
