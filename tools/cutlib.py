import numpy as np
from PIL import Image
from scipy import ndimage as ndi

def load(path): return np.asarray(Image.open(path).convert('RGB')).astype(np.int16)

def bg_mask(rgb, tol_sat=34, margin=26, lum_range=None, dark=None, close=2):
    """棋盤格背景遮罩：由影像邊緣向內 flood fill，只吞「低飽和且亮度落在背景範圍」的像素；
    深色輪廓線（含膨脹）視為屏障，避免 JPEG 缺口讓背景滲進角色內部。"""
    h,w,_=rgb.shape
    lum=(rgb[...,0]*.299+rgb[...,1]*.587+rgb[...,2]*.114)
    sat=rgb.max(axis=2)-rgb.min(axis=2)
    ring=np.zeros((h,w),bool); r=max(6,min(h,w)//60)
    ring[:r,:]=1; ring[-r:,:]=1; ring[:,:r]=1; ring[:,-r:]=1
    bl=lum[ring & (sat<tol_sat)]
    lo,hi=np.percentile(bl,1)-margin, np.percentile(bl,99)+margin
    if lum_range: lo,hi=lum_range
    cand=(sat<tol_sat+8)&(lum>=lo)&(lum<=hi)
    if dark is not None:
        barrier=ndi.binary_dilation(lum<dark,iterations=close)
        cand&=~barrier
    lab,n=ndi.label(cand)
    seeds=np.unique(lab[ring & cand]); seeds=seeds[seeds>0]
    return np.isin(lab,seeds), (lo,hi)

def strip_lines(fg, maxh=26, minw=90):
    lab,n=ndi.label(fg, structure=np.ones((3,3)))
    out=fg.copy()
    for i,sl in enumerate(ndi.find_objects(lab),1):
        h=sl[0].stop-sl[0].start; w=sl[1].stop-sl[1].start
        if h<=maxh and w>=minw and w>=4*h: out[sl][lab[sl]==i]=False
    return out

def fill_small_holes(fg, maxarea=2500):
    holes=ndi.binary_fill_holes(fg)&~fg
    lab,n=ndi.label(holes); out=fg.copy()
    for i,sl in enumerate(ndi.find_objects(lab),1):
        m=lab[sl]==i
        if m.sum()<maxarea: out[sl]|=m
    return out

def cutout(path, **kw):
    rgb=load(path); bg,rng=bg_mask(rgb,**kw)
    fg=~bg
    fg=ndi.binary_opening(fg,iterations=1)
    fg=strip_lines(fg)
    return rgb, fg, rng

def components(fg, gap=10, min_area=1500):
    d=ndi.binary_dilation(fg,iterations=gap)
    lab,n=ndi.label(d)
    out=[]
    for i,sl in enumerate(ndi.find_objects(lab),1):
        m=(lab[sl]==i)&fg[sl]
        a=int(m.sum())
        if a<min_area: continue
        out.append(dict(id=i,box=(sl[1].start,sl[0].start,sl[1].stop,sl[0].stop),area=a))
    out.sort(key=lambda c:(c['box'][1]//200,c['box'][0]))
    return out,lab


def longest_run(row):
    best=cur=0
    for v in row:
        cur=cur+1 if v else 0
        if cur>best: best=cur
    return best

def strip_baseline(m, rgb, rng, frac=.72):
    """移除腳底的地面基準線，以及被基準線和腳圍起來、殘留的棋盤格色塊。
    基準線 = 底部 45% 內「深色連續長度 ≥ 精靈寬度 frac」的細橫帶。"""
    ys,xs=np.where(m)
    if len(ys)==0: return m
    y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1
    w=x1-x0
    lum=(rgb[...,0]*.299+rgb[...,1]*.587+rgb[...,2]*.114)
    dark=(lum<75)&m
    rows=[y for y in range(y0+int((y1-y0)*.55),y1) if longest_run(dark[y,x0:x1])>=frac*w]
    if not rows: return m
    top=min(rows)
    band=np.zeros_like(m); band[top-1:y1+1,:]=True
    out=m&~band
    sat=rgb.max(axis=2)-rgb.min(axis=2)
    lo,hi=rng
    like=(sat<46)&(lum>=lo-6)&(lum<=hi+6)&out
    lab,n=ndi.label(like)
    near=ndi.binary_dilation(band,iterations=4)
    for i in np.unique(lab[near&like]):
        if i>0: out[lab==i]=False
    # 保留最大連通塊
    lab,n=ndi.label(ndi.binary_dilation(out,iterations=3))
    if n>1:
        sizes=ndi.sum(out,lab,range(1,n+1)); out&=(lab==(1+int(np.argmax(sizes))))
    return out
