"""Generate a self-contained HTML viewer without executing a local web server."""
import base64
import json
import mimetypes
import os
import re
import sys
import tempfile
from pathlib import Path

dist = Path(__file__).resolve().parents[1] / 'dist'
target = Path(sys.argv[1]).resolve()

def data_uri(file):
    mime = mimetypes.guess_type(file.name)[0] or 'application/octet-stream'
    return 'data:' + mime + ';base64,' + base64.b64encode(file.read_bytes()).decode('ascii')

html = (dist / 'index.html').read_text()
html = re.sub(r'"assets/([^"]+)"', lambda m: '"' + data_uri(dist / 'assets' / m[1]) + '"', html)
html = html.replace('<link rel="stylesheet" href="style.css">', '<style>' + (dist / 'style.css').read_text() + '</style>')
html = html.replace('<a href="three-license.txt" target="_blank">Three.js</a>', 'Three.js</p><details><summary>Licencia de Three.js</summary><pre style="white-space:pre-wrap">' + (dist / 'three-license.txt').read_text() + '</pre></details><p>')
before, after = re.split(r'<script src="app\.js(?:\?v=\d+)?" defer></script>', html)
script = (dist / 'app.js').read_text().replace('</script', r'<\/script')
with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=target.parent, delete=False) as out:
    try:
        out.write(before + '<script>window.inlineAssets={')
        for index, file in enumerate(sorted((dist / 'assets').iterdir())):
            if index:
                out.write(',')
            out.write(json.dumps(file.name) + ':' + json.dumps(data_uri(file)))
        out.write('}</script><script>' + script + '</script>' + after)
        out.flush()
        os.fchmod(out.fileno(), 0o644)
        os.replace(out.name, target)
    except BaseException:
        Path(out.name).unlink(missing_ok=True)
        raise
