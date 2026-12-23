"""Make edited copies of real pet photos for tests/photo_eval.js.
Data: Oxford-IIIT Pet images (Parkhi et al. 2012), not included here. Needs numpy and Pillow.
Usage: python tests/photo_export.py IMAGE_DIR train|test GALLERY NEGATIVES SEED OUT.bin
The check was tuned on 20 breeds ("train") and scored once on the other 17 ("test", 250 250 77)."""
import glob, io, os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance
def load(p):
    im=Image.open(p).convert('RGB'); im.thumbnail((500,500)); return im
def jpeg(im,q):
    b=io.BytesIO(); im.save(b,'JPEG',quality=int(q)); b.seek(0); return Image.open(b).convert('RGB')
def crop(im,area,r):
    w,h=im.size; a=np.sqrt(area); ar=np.exp(r.uniform(-.15,.15))
    cw,ch=min(1,a*ar),min(1,a/ar); cw,ch=int(w*cw),int(h*ch)
    x,y=r.integers(0,w-cw+1),r.integers(0,h-ch+1); return im.crop((x,y,x+cw,y+ch))
def edit(im,level,r,flip=None):
    lo,hi={'mild':(.85,1),'medium':(.6,.85),'hard':(.35,.6)}[level]
    im=crop(im,r.uniform(lo,hi),r)
    if (r.random()<.5) if flip is None else flip: im=im.transpose(Image.FLIP_LEFT_RIGHT)
    s=r.uniform(*{'mild':(300,500),'medium':(220,400),'hard':(160,300)}[level])/max(im.size)
    im=im.resize((max(8,int(im.width*s)),max(8,int(im.height*s))),Image.BILINEAR)
    j={'mild':.1,'medium':.2,'hard':.35}[level]
    im=ImageEnhance.Brightness(im).enhance(r.uniform(1-j,1+j)); im=ImageEnhance.Color(im).enhance(r.uniform(1-j,1+j)); im=ImageEnhance.Contrast(im).enhance(r.uniform(1-j,1+j))
    return jpeg(im,r.uniform(*{'mild':(70,90),'medium':(45,75),'hard':(25,50)}[level]))
def unseen(im,r):  # edit types never used in training: rotation, caption bar + sticker, on top of medium
    im=edit(im,'medium',r); im=im.rotate(r.uniform(4,12)*r.choice([-1,1]),Image.BILINEAR,fillcolor=(0,0,0))
    d=ImageDraw.Draw(im); w,h=im.size; d.rectangle((0,int(h*.86),w,h),fill=(255,255,255)); d.text((8,int(h*.88)),'HELP! urgent surgery - donate now',fill=(200,0,0))
    x,y=r.integers(0,int(w*.7)),r.integers(0,int(h*.6)); d.ellipse((x,y,x+w*.25,y+w*.25),fill=tuple(int(v) for v in r.integers(0,255,3)))
    return jpeg(im,60)

folder, split, ng, nn, seed, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
fs = np.array(sorted(glob.glob(folder + "/*.jpg"))); br = np.array([os.path.basename(x).rsplit("_", 1)[0] for x in fs])
tb = set(np.random.default_rng(0).permutation(np.unique(br))[:20]); tr = np.array([b in tb for b in br])
r = np.random.default_rng(seed); sel = r.permutation(fs[tr if split == "train" else ~tr])[:ng + nn]
with open(out, "wb") as f:
    def put(im):
        g = np.asarray(im.convert("L")); f.write(struct.pack("<II", g.shape[1], g.shape[0])); f.write(g.tobytes())
    f.write(struct.pack("<II", ng, nn))
    for p in sel:
        im = load(p); put(im)
        for v in [edit(im, l, r) for l in ("mild", "medium", "hard")] + [unseen(im, r)]: put(v)
