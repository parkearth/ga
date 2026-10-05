import sys, json; sys.path.insert(0,'/home/claude/atlas')
from cutlib import *
from PIL import Image
OUT='/home/claude/v7/assets/'
man=json.load(open(OUT+'manifest.json'))
def rgbA(path): return np.asarray(Image.open(path).convert('RGB'))
def save(key,im,extra=None):
    im.save(OUT+key+'.png',optimize=True); man[key]={'w':im.width,'h':im.height}; 
    if extra: man[key].update(extra)
    print(key,im.width,'x',im.height)

# ---- 平台：3-slice（左蓋 / 可平鋪中段 / 右蓋），96x32 → 16 | 64 | 16 ----
src=Image.open('/home/claude/atlas/背景中井跟跳板.jpeg').convert('RGB')
for k,box in (('platW',(81,187,1127,493)),('platC',(93,645,1115,962)),('platG',(129,1125,1127,1384))):
    im=src.crop(box).resize((96,32),Image.LANCZOS)
    save(k+'_l',im.crop((0,0,16,32))); save(k+'_m',im.crop((16,0,80,32))); save(k+'_r',im.crop((80,0,96,32)))

# ---- 遠景天際線：去掉天空棋盤格，切成剛好一個循環週期（2065px）縮成 512x256 ----
g=Image.open('/home/claude/atlas/背景遠景.jpeg').convert('RGB'); a=np.asarray(g).astype(np.int16)
lum=a[...,0]*.299+a[...,1]*.587+a[...,2]*.114; sat=a.max(2)-a.min(2)
cand=(sat<24)&(lum>178)
lab,n=ndi.label(cand); seeds=np.unique(lab[:30][cand[:30]]); seeds=seeds[seeds>0]
sky=np.isin(lab,seeds); sky=ndi.binary_dilation(sky,iterations=1)
al=(~sky).astype(np.uint8)*255
rgba=np.dstack([a.astype(np.uint8),al])
P=2065; X0=900
tile=rgba[:,X0:X0+P]
im=Image.fromarray(tile,'RGBA')
f=np.asarray(im).astype(np.float32); aa=f[...,3:4]/255
pm=np.concatenate([f[...,:3]*aa,f[...,3:4]],axis=2)
ch=[Image.fromarray(pm[...,i]).resize((512,256),Image.LANCZOS) for i in range(4)]
o=np.stack([np.asarray(c) for c in ch],axis=2).astype(np.float32); al2=o[...,3:4]
rgb=np.where(al2>0,o[...,:3]/np.maximum(al2/255,1e-3),0)
out=np.concatenate([np.clip(rgb,0,255),np.where(al2<30,0,np.minimum(255,al2*1.1))],axis=2).astype(np.uint8)
save('farCity',Image.fromarray(out,'RGBA'))

# ---- 藍紫城市剪影（512x128 簡化遠景）：以區域生長去掉漸層天空 ----
c=src.crop((1431+16,187+16,2746-16,517-16)); ca=np.asarray(c).astype(np.int16)
H,Wd,_=ca.shape; sky=np.zeros((H,Wd),bool); 
from collections import deque
q=deque((x,0) for x in range(Wd)); seen=np.zeros((H,Wd),bool)
for x in range(Wd): seen[0,x]=True
while q:
    x,y=q.popleft(); sky[y,x]=True
    for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
        nx,ny=x+dx,y+dy
        if 0<=nx<Wd and 0<=ny<H and not seen[ny,nx]:
            if np.abs(ca[ny,nx]-ca[y,x]).sum()<34: seen[ny,nx]=True; q.append((nx,ny))
alpha=(~sky).astype(np.uint8)*255
alpha=ndi.binary_opening(alpha>0,iterations=1)*255
city=Image.fromarray(np.dstack([ca.astype(np.uint8),alpha.astype(np.uint8)]),'RGBA').resize((1024,256),Image.LANCZOS)
save('midCity',city)

# ---- 黃昏天空 640x360 ----
sk=src.crop((1431+14,702+14,2746-14,1466-14)).resize((640,360),Image.LANCZOS); save('skyDusk',sk)

# ---- glow：亮度轉透明度，保留像素抖色（dither）質感，輸出 54x54 ----
d=Image.open('/home/claude/atlas/背景道具.jpeg').convert('RGB').crop((78,816,720,1458))
n=27; sm=d.resize((n,n),Image.BOX); g=np.asarray(sm.convert('L')).astype(np.float32)
alpha=np.clip((g-70)/(255-70),0,1)**0.9
rgb=np.dstack([np.full((n,n),255),np.full((n,n),246),np.full((n,n),228)])
gl=Image.fromarray(np.dstack([rgb,alpha*255]).astype(np.uint8),'RGBA').resize((54,54),Image.NEAREST)
save('glow',gl)
json.dump(man,open(OUT+'manifest.json','w'),indent=0)
