#!/usr/bin/env python3
"""
LifeOS Timemaster V0 — 本地部署服务器
======================================
用法：
  python server.py              # 仅 HTTP（开发用，localhost 下 SW 可用）
  python server.py --https      # 启用 HTTPS（手机访问时需要）
  python server.py --port 8443  # 指定端口（默认 HTTP=8080, HTTPS=8443）

部署方案（任选其一）：
  方案 A（最简单）: python server.py
    → 电脑访问 http://localhost:8080/lifeos-timemaster.html
    → 手机通过 chrome://inspect 的端口转发连接

  方案 B（手机直接访问）: python server.py --https
    → 生成自签名证书（首次运行）
    → 手机通过电脑 IP 访问，需在手机浏览器中信任证书

  方案 C（推荐手机测试）: 使用 ngrok
    → 先运行 python server.py（HTTP 模式）
    → 再开一个终端: ngrok http 8080
    → ngrok 会给出一个 https://xxx.ngrok-free.app 地址
    → 手机直接访问该地址，自动获取 HTTPS，SW 正常工作
"""

import http.server
import os
import sys
import ssl
import socketserver

# 修复 Windows GBK 终端 emoji 编码问题
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

HOST = "0.0.0.0"
HTTP_PORT = 8080
HTTPS_PORT = 8443
DIR = os.path.dirname(os.path.abspath(__file__))


class LifeOSHandler(http.server.SimpleHTTPRequestHandler):
    """自定义请求处理器"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIR, **kwargs)

    def do_GET(self):
        # 根路径重定向到主应用
        if self.path == "/":
            self.send_response(302)
            self.send_header("Location", "/index.html")
            self.end_headers()
            return

        # 确保 SW 有正确的 MIME 类型
        if self.path == "/sw.js":
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Service-Worker-Allowed", "/")
            self.end_headers()
            sw_path = os.path.join(DIR, "sw.js")
            with open(sw_path, "rb") as f:
                self.wfile.write(f.read())
            return

        # 提供 PWA manifest（从 HTML 中提取的静态内容）
        if self.path == "/manifest.json":
            self.send_response(200)
            self.send_header("Content-Type", "application/manifest+json")
            self.send_header("Cache-Control", "public, max-age=86400")
            self.end_headers()
            import json
            manifest = json.dumps({
                "name": "LifeOS Timemaster",
                "short_name": "Timemaster",
                "description": "离线时间记录与复盘工具",
                "start_url": "./",
                "display": "standalone",
                "orientation": "portrait",
                "background_color": "#0f0f23",
                "theme_color": "#0f0f23",
                "icons": [{
                    "src": (
                        "data:image/svg+xml,"
                        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 512 512'>"
                        "<rect width='512' height='512' rx='100' fill='%230f0f23'/>"
                        "<text x='256' y='290' text-anchor='middle' font-size='280'>🧭</text>"
                        "</svg>"
                    ),
                    "sizes": "512x512",
                    "type": "image/svg+xml",
                    "purpose": "any maskable"
                }]
            }, ensure_ascii=False)
            self.wfile.write(manifest.encode('utf-8'))
            return

        return super().do_GET()

    def end_headers(self):
        # 添加 CORS 和安全头
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def log_message(self, fmt, *args):
        # 美化日志输出
        client = self.client_address[0]
        method = self.command
        path = args[0] if args else self.path
        print(f"  [{method}] {path}  ← {client}")


def generate_self_signed_cert(cert_path, key_path):
    """使用 cryptography 库生成自签名证书（如果可用）"""
    # 优先尝试 cryptography（跨平台）
    try:
        from cryptography import x509
        from cryptography.x509.oid import NameOID
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        import datetime

        print("  使用 cryptography 库生成自签名证书…")
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        subject = issuer = x509.Name([
            x509.NameAttribute(NameOID.COUNTRY_NAME, "CN"),
            x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "Local"),
            x509.NameAttribute(NameOID.LOCALITY_NAME, "Dev"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "LifeOS"),
            x509.NameAttribute(NameOID.COMMON_NAME, "localhost"),
        ])
        cert = (
            x509.CertificateBuilder()
            .subject_name(subject)
            .issuer_name(issuer)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(datetime.datetime.utcnow())
            .not_valid_after(datetime.datetime.utcnow() + datetime.timedelta(days=3650))
            .add_extension(
                x509.SubjectAlternativeName([
                    x509.DNSName("localhost"),
                    x509.DNSName("127.0.0.1"),
                ]),
                critical=False,
            )
            .sign(key, hashes.SHA256())
        )
        with open(key_path, "wb") as f:
            f.write(key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.TraditionalOpenSSL,
                encryption_algorithm=serialization.NoEncryption(),
            ))
        with open(cert_path, "wb") as f:
            f.write(cert.public_bytes(serialization.Encoding.PEM))
        return True
    except ImportError:
        pass

    # 回退到 openssl 命令行
    import subprocess
    try:
        print("  使用 openssl 生成自签名证书…")
        subprocess.run([
            "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
            "-keyout", key_path, "-out", cert_path,
            "-days", "3650",
            "-subj", "/CN=localhost",
            "-addext", "subjectAltName=DNS:localhost,DNS:127.0.0.1"
        ], check=True, capture_output=True)
        return True
    except (FileNotFoundError, subprocess.CalledProcessError):
        pass

    return False


def start_http_server():
    """启动 HTTP 服务器（localhost 下 SW 可直接工作）"""
    with socketserver.TCPServer((HOST, HTTP_PORT), LifeOSHandler) as httpd:
        print(f"  HTTP 服务器已启动: http://localhost:{HTTP_PORT}")
        print(f"  主页: http://localhost:{HTTP_PORT}/lifeos-timemaster.html")
        print(f"  （Chrome 允许 localhost 下的 Service Worker）")
        print(f"  按 Ctrl+C 停止")
        print()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n  服务器已停止")


def start_https_server():
    """启动 HTTPS 服务器（手机远程访问需要）"""
    cert_path = os.path.join(DIR, "server.crt")
    key_path = os.path.join(DIR, "server.key")

    if not (os.path.exists(cert_path) and os.path.exists(key_path)):
        print("  首次运行，正在生成自签名 SSL 证书…")
        if not generate_self_signed_cert(cert_path, key_path):
            print("  ✗ 无法生成自签名证书")
            print("    请安装 cryptography: pip install cryptography")
            print("    或安装 openssl 并将其添加到 PATH")
            sys.exit(1)
        print(f"  证书已生成: {cert_path}")
        print()

    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(cert_path, key_path)

    with socketserver.TCPServer((HOST, HTTPS_PORT), LifeOSHandler) as httpd:
        httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
        print(f"  HTTPS 服务器已启动: https://localhost:{HTTPS_PORT}")
        print(f"  主页: https://localhost:{HTTPS_PORT}/lifeos-timemaster.html")
        print()
        print(f"  ┌─────────────────────────────────────────────┐")
        print(f"  │  手机访问方式：                              │")
        print(f"  │  1. 查看电脑 IP: ipconfig (Windows)          │")
        print(f"  │  2. 手机访问: https://<电脑IP>:{HTTPS_PORT}  │")
        print(f"  │     /lifeos-timemaster.html                  │")
        print(f"  │  3. 首次访问需信任自签名证书                 │")
        print(f"  │                                             │")
        print(f"  │  推荐方案: ngrok（自动 HTTPS）               │")
        print(f"  │  先启动 HTTP: python server.py               │")
        print(f"  │  再开终端:   ngrok http {HTTP_PORT}          │")
        print(f"  │  手机访问 ngrok 提供的 HTTPS 地址即可        │")
        print(f"  └─────────────────────────────────────────────┘")
        print()
        print(f"  按 Ctrl+C 停止")
        print()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n  服务器已停止")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="LifeOS Timemaster 本地服务器")
    parser.add_argument("--https", action="store_true", help="启用 HTTPS（手机访问需要）")
    parser.add_argument("--port", type=int, help=f"指定端口（默认 HTTP={HTTP_PORT}, HTTPS={HTTPS_PORT}）")
    args = parser.parse_args()

    if args.port:
        if args.https:
            HTTPS_PORT = args.port
        else:
            HTTP_PORT = args.port

    print()
    print("  🧭 LifeOS Timemaster V0 — 本地服务器")
    print(f"  📂 目录: {DIR}")
    print()

    if args.https:
        start_https_server()
    else:
        start_http_server()
