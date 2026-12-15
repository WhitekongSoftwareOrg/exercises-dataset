from pathlib import Path
import base64,json
dist=Path(__file__).resolve().parents[1]/'dist'
main=(dist/'index.html').read_text()
main=main.replace('<link rel="stylesheet" href="style.css">','<style>'+(dist/'style.css').read_text()+'</style>')
main=main.replace('<head>','<head><!-- '+(dist/'three-license.txt').read_text()+' -->')
files={}
for f in [*dist.glob('*.gz'),dist/'audio.mp3']:
 mime='audio/mpeg' if f.suffix=='.mp3' else 'application/octet-stream'
 files[f.name]='data:'+mime+';base64,'+base64.b64encode(f.read_bytes()).decode()
script=(dist/'app.js').read_text().replace('</script','<\\/script')
main=main.replace('<script src="app.js"></script>','<script>window.files='+json.dumps(files)+'</script><script>'+script+'</script>')
out=dist.parent/'Jalón al pecho 3D.html'
out.write_text(main)
print(out,out.stat().st_size)
