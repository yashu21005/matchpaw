"""Inline engine.js and model.json into one shareable HTML file."""
h=open('app/index.html').read();e=open('app/engine.js').read();m=open('app/model.json').read()
a='<script src="engine.js"></script>';b="fetch('model.json').then(r=>r.json())"
assert h.count(a)==1 and h.count(b)==1
open('matchpaw-demo.html','w').write(h.replace(a,'<script>'+e+'</script>').replace(b,'Promise.resolve('+m+')'))
