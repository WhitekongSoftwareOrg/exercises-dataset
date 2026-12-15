"""Empaqueta el visor y sus recursos en un único documento HTML."""
import base64, json, mimetypes, re, sys
from pathlib import Path
dist=Path(__file__).resolve().parents[1]/'dist'
def uri(f):
    mime=mimetypes.guess_type(f.name)[0] or 'application/octet-stream'
    return 'data:'+mime+';base64,'+base64.b64encode(f.read_bytes()).decode()
assets={p.name:uri(p) for p in (dist/'assets').iterdir() if p.is_file()}
html=(dist/'index.html').read_text()
html=re.sub(r'"assets/([^"]+)"',lambda m:'"'+assets[m[1]]+'"',html)
html=html.replace('<link rel="stylesheet" href="style.css">','<style>'+(dist/'style.css').read_text()+'</style>')
html=html.replace('<a href="three-license.txt" target="_blank">Three.js</a>','Three.js</p><details><summary>Licencia de Three.js</summary><pre style="white-space:pre-wrap">'+(dist/'three-license.txt').read_text()+'</pre></details><p>')
js=(dist/'app.js').read_text().replace('</script',r'<\/script')
html=html.replace('<script src="app.js" defer></script>','<script>window.inlineAssets='+json.dumps(assets)+'</script><script>'+js+'</script>')
Path(sys.argv[1]).write_text(html)
