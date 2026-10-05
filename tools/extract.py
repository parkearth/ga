import sys; sys.path.insert(0,'/home/claude/atlas')
from cutlib import *
import os, json
from PIL import Image
OUT='/home/claude/atlas/cut'
cache={}
def cut(name, **kw):
    kw=dict(kw); kw.setdefault('dark',50)
    key=(name,tuple(sorted(kw.items())))
    if key not in cache: cache[key]=cutout('/home/claude/atlas/'+name,**kw)
    return cache[key]

def strip_lines(fg, maxh=26, minw=90):
    """移除棋盤格上畫的「地面基準線」：又薄又寬的連通塊"""
    lab,n=ndi.label(fg, structure=np.ones((3,3)))
    out=fg.copy()
    for i,sl in enumerate(ndi.find_objects(lab),1):
        h=sl[0].stop-sl[0].start; w=sl[1].stop-sl[1].start
        if h<=maxh and w>=minw and w>=4*h: out[sl][lab[sl]==i]=False
    return out

def grab(name, win, gap=14, lines=True, bgkw=None, key=None, min_area=3000, baseline=True):
    rgb,fg,rng=cut(name, **(bgkw or {}))
    x0,y0,x1,y1=win
    m=np.zeros_like(fg); m[y0:y1,x0:x1]=fg[y0:y1,x0:x1]
    if baseline: m=strip_baseline(m,rgb,rng)
    m=fill_small_holes(m)
    d=ndi.binary_dilation(m,iterations=gap)
    lab,n=ndi.label(d)
    best=None
    for i,sl in enumerate(ndi.find_objects(lab),1):
        a=int(((lab[sl]==i)&m[sl]).sum())
        if a>=min_area and (best is None or a>best[0]): best=(a,i,sl)
    assert best, ('no component',name,win)
    a,i,sl=best
    keep=(lab==i)&m
    ys,xs=np.where(keep); bx0,bx1,by0,by1=xs.min(),xs.max()+1,ys.min(),ys.max()+1
    rgba=np.zeros((by1-by0,bx1-bx0,4),np.uint8)
    sub=keep[by0:by1,bx0:bx1]
    rgba[...,:3]=np.clip(rgb[by0:by1,bx0:bx1],0,255)
    rgba[...,3]=sub*255
    return rgba, (bx0,by0,bx1,by1)

SPR={}
def add(key, name, win, **kw):
    r,box=grab(name,win,**kw); SPR[key]=r
    Image.fromarray(r).save(f'{OUT}/{key}.png'); print(key, r.shape[1],'x',r.shape[0], box)

add('p_a','主角.jpeg',(380,140,1060,1460),baseline=False)
add('p_b','主角.jpeg',(1690,140,2430,1460),baseline=False)
add('teaK_a','四關的小王.jpeg',(150,90,640,700))
add('teaK_b','四關的小王.jpeg',(780,90,1240,700))
add('bearK_a','四關的小王.jpeg',(1440,60,2060,700))
add('bearK_b','四關的小王.jpeg',(2120,60,2720,700))
add('birdK_a','四關的小王.jpeg',(60,880,680,1470))
add('birdK_b','四關的小王.jpeg',(690,880,1290,1470))
add('taxiK_a','四關的小王.jpeg',(1420,1020,2090,1470))
add('taxiK_b','四關的小王.jpeg',(2110,1000,2790,1470))
bk=dict(bgkw=dict(margin=40))
add('boss_a','最終BOSS.jpeg',(40,40,1000,2230),bgkw=dict(lum_range=(196,256),tol_sat=30),gap=20,min_area=20000,baseline=False)
add('boss_b','最終BOSS.jpeg',(1000,40,1900,2230),bgkw=dict(lum_range=(196,256),tol_sat=30),gap=20,min_area=20000,baseline=False)
add('bear_a','正常熊(缺了眼鏡要補).jpeg',(150,520,880,1500))
add('bear_b','正常熊(缺了眼鏡要補).jpeg',(1160,520,1860,1500))
add('bearP','變色熊.jpeg',(150,60,1020,930))
add('bearM','變色熊.jpeg',(1150,60,1900,890))
add('bearE','變色熊.jpeg',(100,1060,990,1880))
add('bearG','變色熊.jpeg',(1150,1040,1900,1880))
add('bird_a','青鳥.jpeg',(150,480,1000,1300))
add('bird_b','青鳥.jpeg',(1200,600,2060,1300))
for k,win in dict(w1=(1150,70,1548,280),w2=(1150,352,1640,610),w3=(1100,670,1700,880),w4=(1150,945,1700,1160),w5=(1100,1208,1720,1480)).items():
    add(k,'武器.jpeg',win,gap=8,min_area=2000,baseline=False,bgkw=dict(dark=34,close=3))
for k,win in dict(coin=(60,140,500,560),star=(630,140,1060,560),qb=(1190,140,1620,560),qu=(1750,140,2190,560),shroom=(2310,140,2740,570)).items():
    add(k,'背景道具.jpeg',win,gap=30,min_area=8000,baseline=False)
