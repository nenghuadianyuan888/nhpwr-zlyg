# -*- coding: utf-8 -*-
"""HTTPS 证书巡检：检查线上 443 证书剩余有效期 + http→https 301 跳转是否正常。

HTTPS 续期由平台自动完成，本脚本只做监测：
  - Cloudflare 边缘证书（Universal SSL）：自动签发、到期前自动续期；
  - GitHub Pages 源站证书（Let's Encrypt）：GitHub 自动续期。
剩余有效期 < 20 天、握手失败或 http 未跳转 https 时退出码 1，GitHub Actions 会邮件通知仓库所有者。
"""
import datetime
import os
import socket
import ssl
import sys
import urllib.error
import urllib.request

DOMAIN = os.environ.get("DOMAIN", "").strip()
MIN_DAYS = int(os.environ.get("MIN_DAYS", "20"))


def main():
    if not DOMAIN:
        print("DOMAIN env is required")
        return 2
    ok = True

    # 1) TLS 证书有效期
    ctx = ssl.create_default_context()
    try:
        with socket.create_connection((DOMAIN, 443), timeout=25) as sock:
            with ctx.wrap_socket(sock, server_hostname=DOMAIN) as ss:
                cert = ss.getpeercert()
        issuer = dict(x[0] for x in cert.get("issuer", []))
        issuer_name = issuer.get("organizationName") or issuer.get("commonName") or "unknown"
        expires = datetime.datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=datetime.timezone.utc)
        days = (expires - datetime.datetime.now(datetime.timezone.utc)).days
        print("tls: domain=%s issuer=%s not_after=%s days_left=%d" % (DOMAIN, issuer_name, expires.isoformat(), days))
        if days < MIN_DAYS:
            print("FAIL: certificate expires in %d days (< %d)" % (days, MIN_DAYS))
            ok = False
    except Exception as e:
        print("FAIL: TLS handshake error:", e)
        ok = False

    # 2) http -> https 跳转
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None

    opener = urllib.request.build_opener(NoRedirect)
    # Cloudflare 会拦截默认的 Python-urllib User-Agent（返回 403），这里使用普通浏览器 UA
    req = urllib.request.Request("http://" + DOMAIN + "/", method="GET", headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    })
    try:
        resp = opener.open(req, timeout=25)
        print("http: status=%d (no redirect)" % resp.status)
        ok = False
    except urllib.error.HTTPError as e:
        loc = e.headers.get("Location", "")
        print("http: status=%d location=%s" % (e.code, loc))
        if not (e.code in (301, 302, 307, 308) and loc.startswith("https://")):
            print("FAIL: http is not redirecting to https")
            ok = False
    except Exception as e:
        print("FAIL: http check error:", e)
        ok = False

    print("RESULT:", "OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
