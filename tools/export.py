import sys, json; sys.path.insert(0,'/home/claude/atlas')
from cutlib import *
from PIL import Image, ImageDraw
CUT='/home/claude/atlas/cut/'; OUT='/home/claude/v7/assets/'
S=2   # 超取樣倍率：貼圖為邏輯尺寸的 2 倍，遊戲內以 LINEAR 過濾縮回
man={}

def load_cut(n):
    im=np.asarray(Image.open(CUT+n+'.png').convert('RGBA')).copy()
    a=im[...,3]>0
    a=ndi.binary_erosion(a,iterations=2)         # 吃掉 JPEG 去背留下的 1~2px 淺色邊
    im[...,3]=a*255
    ys,xs=np.where(a); return im[ys.min():ys.max()+1, xs.min():xs.max()+1]

def premul_resize(arr, size):
    f=arr.astype(np.float32); a=f[...,3:4]/255
    pm=np.concatenate([f[...,:3]*a, f[...,3:4]],axis=2)
    ch=[Image.fromarray(pm[...,i]).resize(size,Image.LANCZOS) for i in range(4)]
    o=np.stack([np.asarray(c) for c in ch],axis=2).astype(np.float32)
    al=np.clip(o[...,3:4],0,255); rgb=np.where(al>0,o[...,:3]/np.maximum(al/255,1e-3),0)
    out=np.concatenate([np.clip(rgb,0,255),al],axis=2)
    out[...,3]=np.where(out[...,3]<40,0,np.minimum(255,out[...,3]*1.15))   # 讓半透明邊緣更乾淨
    return Image.fromarray(out.astype(np.uint8),'RGBA')

def pad_pair(a,b,align='bottom'):
    H=max(a.shape[0],b.shape[0]); Wd=max(a.shape[1],b.shape[1]); out=[]
    for x in (a,b):
        c=np.zeros((H,Wd,4),np.uint8); y0=H-x.shape[0]; x0=(Wd-x.shape[1])//2
        c[y0:y0+x.shape[0],x0:x0+x.shape[1]]=x; out.append(c)
    return out

def emit(key, arr, scale):
    """scale = 邏輯 px / 原圖 px；輸出 = 邏輯尺寸 * S"""
    w=max(2,round(arr.shape[1]*scale*S)); h=max(2,round(arr.shape[0]*scale*S))
    im=premul_resize(arr,(w,h)); im.save(OUT+key+'.png',optimize=True)
    man[key]={'w':w,'h':h,'fit':round(1/S*(arr.shape[0]*scale*S)/h,5)}
    print(key,w,'x',h)

def glasses(arr, lens, bridge, th=13):
    """幫普通熊補上眼鏡：深藍鏡框 + 淺藍半透明鏡片（座標為切圖座標）"""
    im=Image.fromarray(arr,'RGBA'); ov=Image.new('RGBA',im.size,(0,0,0,0)); d=ImageDraw.Draw(ov)
    for (x0,y0,x1,y1) in lens:
        d.rectangle([x0,y0,x1,y1],fill=(190,228,244,110))
        d.rectangle([x0,y0,x1,y0+th],fill=(26,32,56,255)); d.rectangle([x0,y1-th,x1,y1],fill=(26,32,56,255))
        d.rectangle([x0,y0,x0+th,y1],fill=(26,32,56,255)); d.rectangle([x1-th,y0,x1,y1],fill=(26,32,56,255))
        for cx,cy in ((x0,y0),(x1-th,y0),(x0,y1-th),(x1-th,y1-th)): d.rectangle([cx,cy,cx+th,cy+th],fill=(0,0,0,0)) if False else None
        d.rectangle([x0+th,y0+th,x0+th+th,y0+th+th],fill=(255,255,255,170))      # 鏡片反光
    bx0,by0,bx1,by1=bridge; d.rectangle([bx0,by0,bx1,by1],fill=(26,32,56,255))
    # 鏡腳
    d.rectangle([lens[0][0]-th,lens[0][1]+th,lens[0][0],lens[0][1]+2*th],fill=(26,32,56,255))
    d.rectangle([lens[1][2],lens[1][1]+th,lens[1][2]+th,lens[1][1]+2*th],fill=(26,32,56,255))
    # 只畫在角色上（alpha>0 的像素）
    base=Image.fromarray(arr,'RGBA'); mask=base.split()[3]
    comp=Image.alpha_composite(base,ov); comp.putalpha(mask)
    return np.asarray(comp)

# ---------------- 角色 ----------------
L=lambda n:load_cut(n)
a,b=pad_pair(L('p_a'),L('p_b'));        s=43/a.shape[0]; emit('p',a,s); emit('p2',b,s)
bA,bB=L('bear_a'),L('bear_b')
# 眼鏡座標（切圖座標，經 erode 後的裁切需重新對位 → 以裁切前的 cut 檔量測，再扣除裁切偏移）
def offs(n):
    im=np.asarray(Image.open(CUT+n+'.png').convert('RGBA')); a=ndi.binary_erosion(im[...,3]>0,iterations=2); ys,xs=np.where(a); return xs.min(),ys.min()
oa=offs('bear_a'); ob=offs('bear_b')
def sh(l,o): return [(x-o[0],y-o[1],x2-o[0],y2-o[1]) for (x,y,x2,y2) in l]
la=sh([(328,253,408,313),(452,253,532,313)],oa); ba=(408-oa[0],268-oa[1],452-oa[0],281-oa[1])
lb=sh([(288,253,368,313),(402,253,482,313)],ob); bb=(368-ob[0],268-ob[1],402-ob[0],281-ob[1])
bA=glasses(bA,la,ba); bB=glasses(bB,lb,bb)
a,b=pad_pair(bA,bB); s=33/a.shape[0]; emit('bear',a,s); emit('bear2',b,s)
refs=bA.shape[0]
sv=33/refs*1.08          # 變色熊與普通熊同一比例（略放大，補償兩張圖原始比例差）
for k in ('bearP','bearM','bearE','bearG'):
    x=L(k); emit(k,x,sv)
    # 第二格：整體上移 1 邏輯像素的「彈跳」幀，讓行走時有律動
    y=np.zeros_like(x); sh_px=max(2,int(round(1.2/sv))); y[:-sh_px]=x[sh_px:]; emit(k+'2',y,sv)
a,b=pad_pair(L('bird_a'),L('bird_b'));  s=29/b.shape[0]*0.98; emit('bird',a,s); emit('bird2',b,s)
for k,dh in (('bearK',33),('teaK',33),('birdK',33),('taxiK',31)):
    a,b=pad_pair(L(k+'_a'),L(k+'_b')); s=dh/a.shape[0]; emit(k,a,s); emit(k+'2',b,s)
a,b=pad_pair(L('boss_a'),L('boss_b'));  s=57/a.shape[0]; emit('boss',a,s); emit('boss2',b,s)
# ---------------- 武器 / 道具 ----------------
for k,dw in (('w1',26),('w2',33),('w3',40),('w4',31),('w5',40)):
    x=L(k); emit(k,x,dw/x.shape[1])
for k,dh in (('coin',17),('star',25),('shroom',25),('qb',29),('qu',29)):
    x=L(k); emit(k,x,dh/x.shape[0])
json.dump(man,open(OUT+'manifest.json','w'),indent=0)
