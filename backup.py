import http.server, tarfile, os, socket, sys
PASTAS = ['DCIM', 'Pictures', 'Download', 'Documents', 'Movies', 'Music', 'Recordings', 'Android/media/com.whatsapp']
BASE = os.environ.get('BASE', os.path.expanduser('~/storage/shared'))
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            pag = '<meta charset="utf-8"><h1>Backup do celular</h1><p><a href="/backup-celular.tar" style="font-size:24px">Baixar o backup</a></p>'.encode()
            self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.end_headers(); self.wfile.write(pag); return
        if self.path != '/backup-celular.tar':
            self.send_response(404); self.end_headers(); return
        self.send_response(200)
        self.send_header('Content-Type', 'application/x-tar')
        self.send_header('Content-Disposition', 'attachment; filename="backup-celular.tar"')
        self.end_headers()
        n = 0
        with tarfile.open(fileobj=self.wfile, mode='w|') as t:
            for p in PASTAS:
                raiz = os.path.join(BASE, p)
                for pasta, _, arqs in os.walk(raiz):
                    for a in arqs:
                        c = os.path.join(pasta, a)
                        try:
                            with open(c, 'rb') as f:
                                info = t.gettarinfo(c, arcname=os.path.relpath(c, BASE))
                                t.addfile(info, f)
                            n += 1
                            if n % 200 == 0: print(n, 'arquivos enviados...')
                        except Exception as e:
                            print('pulei:', c)
        print('PRONTO!', n, 'arquivos. Pode fechar (Ctrl+C).')
    def log_message(self, *a): pass
try:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(('10.255.255.255', 1)); ip = s.getsockname()[0]
except Exception:
    ip = 'IP-DO-CELULAR'
print('No computador (mesmo Wi-Fi), abra no navegador:  http://' + ip + ':8080')
http.server.HTTPServer(('0.0.0.0', 8080), H).serve_forever()
