import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, map_coordinates
W,H=1290,2796
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'output','')
os.makedirs(OUT,exist_ok=True)
YY,XX=np.mgrid[0:H,0:W].astype(np.float32)
def C(h): return np.array([int(h[i:i+2],16) for i in (0,2,4)],np.float32)/255
def sm(a,b,x):
    t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
_R=np.random.RandomState(7).rand(512,512).astype(np.float32)
def vnoise(x,y):
    return map_coordinates(_R,[y,x],order=1,mode='grid-wrap',prefilter=False)
def fbm(x,y,oct=5,g=0.52):
    s=0;a=1;t=0
    for i in range(oct):
        s=s+a*vnoise(x*2**i+i*37.3,y*2**i+i*91.7); t+=a; a*=g
    return s/t
def ridged(x,y,oct=6):
    s=0;a=1;t=0;w=1
    for i in range(oct):
        n=1-np.abs(2*vnoise(x*2.03**i+i*17.1,y*2.03**i+i*53.9)-1)
        n=n*n*w; s=s+a*n; t+=a; a*=0.5; w=np.clip(n*1.6,0,1)
    return s/t
def grad(stops):
    ys=[s[0]*H for s in stops]; cols=np.array([C(s[1]) for s in stops])
    c=np.stack([np.interp(np.arange(H),ys,cols[:,i]) for i in range(3)],-1)
    return np.repeat(c[:,None,:],W,1).astype(np.float32)
def over(img,col,a):
    a=a[...,None]; return img*(1-a)+col*a
def glow(img,cx,cy,rx,ry,col,k):
    g=np.exp(-(((XX-cx)/rx)**2+((YY-cy)/ry)**2))*k
    return 1-(1-img)*(1-g[...,None]*C(col))
def blur(a,s):
    if s<=0: return a
    if a.ndim==3: return np.stack([gaussian_filter(a[...,i],s) for i in range(a.shape[2])],-1)
    return gaussian_filter(a,s)
def save(img,name,grain=0.020,seed=1):
    r=np.random.RandomState(seed)
    n=gaussian_filter(r.randn(H,W).astype(np.float32),0.6)*1.6
    lum=img.mean(-1)
    img=img+(n*grain*(0.5+0.8*(1-lum)))[...,None]
    d=np.hypot((XX-W/2)/W,(YY-H/2)/H)
    img=img*(1-0.28*sm(0.35,0.75,d))[...,None]
    img=np.clip(img+r.rand(H,W,1)/255,0,1)
    Image.fromarray((img*255).astype(np.uint8)).save(OUT+name,quality=92,subsampling=0)

# --- terrain: voxel-space ridged mountains, one range per call
def mountain(peaks,base,seed,rough,ss=1.0):
    """peaks: [(x,height_px,halfwidth_px)], base: screen y of foot. returns alpha, normalised shade, rel height"""
    NZ=420; x=np.arange(W,dtype=np.float32)
    zs=np.linspace(0,1,NZ,dtype=np.float32)
    X,Z=np.meshgrid(x,zs)
    wx=X+(fbm(X/140+seed,Z*5,4)-.5)*150
    env=np.zeros_like(X)
    for px,ph,pw in peaks:
        t=np.clip(1-np.abs(wx-px-(Z-.5)*(60 if px<W/2 else -60))/pw,0,1)
        env=np.maximum(env,ph*t**1.35)
    cross=1-((Z-.55)/.55)**2
    cross=np.clip(cross,0,1)
    r=ridged(wx/230+seed*3,Z*3.4+seed,7)
    hmap=env*cross*(1-rough+rough*1.9*r)+(fbm(wx/37,Z*22+seed,4)-.5)*18*cross
    sy=base-hmap-(Z*40)
    # normals
    dx=np.gradient(gaussian_filter(hmap,(0.6,1.2)),axis=1)
    dz=np.gradient(gaussian_filter(hmap,(0.8,0.8)),axis=0)/ (700/NZ)
    nl=np.sqrt(dx*dx+dz*dz+1)
    nx,ny,nz=-dx/nl,1/nl,-dz/nl
    alpha=np.zeros((H,W),np.float32); sh=np.zeros((H,W,3),np.float32)
    ymin=np.full(W,H,dtype=np.float32)
    yy=YY[:,0][:,None]
    lo=max(0,int(sy.min())-2); hi=min(H,int(base)+60)
    yb=yy[lo:hi]
    for i in range(NZ):
        top=sy[i]
        a0=max(lo,int(top.min())-2); b0=min(hi,int(np.ceil(ymin.max()))+1)
        if b0>a0:
            yv=yy[a0:b0]
            cc=np.nonzero((yv>=top[None,:]-1)&(yv<ymin[None,:]))
            if len(cc[0]):
                ry,rx=cc[0]+a0,cc[1]
                w=np.minimum(np.clip(ry-top[rx]+1,0,1),1-alpha[ry,rx])
                sh[ry,rx]+=np.stack([nx[i][rx],ny[i][rx],nz[i][rx]],-1)*w[:,None]
                alpha[ry,rx]+=w
        ymin=np.minimum(ymin,top)
    sub=sh[lo:hi]
    bot=(YY<base+2)&(YY>ymin[None,:])
    fill=bot&(alpha<1)
    sh[fill]+=np.array([0,1,0],np.float32)*(1-alpha[fill])[:,None]; alpha[fill]=1
    n=sh/np.maximum(alpha,1e-4)[...,None]
    alpha*=sm(base+3,base-3,YY)
    return alpha,n

def paint_range(img,peaks,base,seed,light,rock_s,rock_l,snow_s,snow_l,snowline,haze,hazec,rough=.45):
    a,n=mountain(peaks,base,seed,rough)
    L=np.array(light,np.float32); L/=np.linalg.norm(L)
    lam=(n@L)
    lit=sm(-0.05,0.75,lam)
    hmax=max(p[1] for p in peaks)
    rel=(base-YY)/hmax
    tex=fbm(XX/23+seed,YY/31,5)
    streak=fbm(XX/26+seed+n[...,0]*3+(fbm(XX/60,YY/60,4)-.5)*5,YY/55+(fbm(XX/50+3,YY/50,4)-.5)*3,5)
    rock=rock_s+(rock_l-rock_s)*(lit*0.8)[...,None]
    rock=rock*(0.82+0.36*tex)[...,None]
    snow=snow_s+(snow_l-snow_s)*lit[...,None]
    sn=sm(snowline-.08,snowline+.12,rel+(tex-.5)*.45+(streak-.5)*.7+(n[...,1]-.6)*.5)
    col=over(rock,snow,sn*0.95)
    mist=sm(0.55,0.02,rel+(fbm(XX/260+seed,YY/90,5)-.5)*.5)
    col=over(col,hazec,np.clip(haze+(1-haze)*mist*0.85,0,1))
    return over(img,col,a)

# --- pines
def pine(d,x,y,h,rng,s=2):
    x*=s;y*=s;h*=s
    w=h*rng.uniform(.17,.25)
    d.line([(x,y),(x,y-h*.97)],fill=255,width=max(1,int(h*.022)))
    n=int(18+h/s/14)
    for i in range(n):
        t=i/n
        yy=y-h*(0.08+0.9*t)
        wl=w*(1-t)**0.85+h*.006
        for side in (-1,1):
            L=wl*rng.uniform(.7,1.15)
            tip=(x+side*L,yy+L*rng.uniform(.25,.5))
            th=h*0.9/n
            pts=[(x,yy-th),(x+side*L*.45,yy-th*.1+L*.05)]
            pts+=[tip]
            for k in (0.72,0.52,0.3):
                pts+=[(x+side*L*k,yy+L*.3*k+th*rng.uniform(.9,1.9)),(x+side*L*(k-.1),yy+L*.3*(k-.1)+th*.5)]
            pts+=[(x,yy+th)]
            d.polygon(pts,fill=255)
def pines_mask(trees,seed):
    rng=np.random.RandomState(seed)
    m=Image.new('L',(W*2,H*2),0); d=ImageDraw.Draw(m)
    for x,y,h in trees: pine(d,x,y,h,rng)
    return np.asarray(m.resize((W,H),Image.LANCZOS),np.float32)/255

def shore(img,ybase,amp,col,pts_x,heights,hs,seed,hazec=None,haze=0,step=11):
    """wooded bank: land profile plus pines"""
    rng=np.random.RandomState(seed)
    x=np.arange(W)
    top=ybase-np.interp(x,pts_x,heights)-(fbm(x/90.+seed,x*0+.5,5)-.5)*amp
    land=sm(-1.5,1.5,YY-top[None,:])*sm(ybase+2,ybase-2,YY)
    trees=[]
    for tx in np.arange(-20,W+20,step):
        tx=tx+rng.uniform(-6,6); i=int(np.clip(tx,0,W-1))
        hh=np.interp(tx,pts_x,heights)
        if hh<4: continue
        for r in range(3):
            f=rng.rand()**1.6
            yy=min(top[i]+(ybase-top[i])*f*0.9+6,ybase)
            ht=np.interp(tx,pts_x,hs)*rng.uniform(.45,1.2)
            trees.append((tx+rng.uniform(-8,8),yy,ht))
    a=np.maximum(land,pines_mask(trees,seed)*sm(ybase+2,ybase-2,YY))
    c=np.array(col,np.float32)*(0.8+0.4*fbm(XX/9,YY/16,4))[...,None]
    if hazec is not None:
        c=over(c,hazec,np.clip(haze+0.5*sm(ybase-90,ybase,YY),0,.9))
    return over(img,c,a)

def lake(img,wl,tint,deep,seed,sheen,ripple=1.0):
    d=np.maximum(YY-wl,0)
    n1=fbm(XX/120+seed,(d**0.72)/3.2,4)-.5
    n2=fbm(XX/38+seed+9,(d**0.8)/2.2,3)-.5
    amp=(3+d*0.09)*ripple
    sx=XX+n2*amp*0.9
    sy=wl-d*0.98+n1*amp*1.3+n2*amp*0.7
    sy=np.clip(sy,0,wl-1)
    ref=np.stack([map_coordinates(img[...,i],[sy,sx],order=1,mode='reflect') for i in range(3)],-1)
    # vertical smear
    from scipy.ndimage import uniform_filter1d
    ref=uniform_filter1d(ref,17,axis=0)
    t=sm(0,H-wl,d)
    col=ref*C(tint)*(1-0.15*t)[...,None]
    col=over(col,C(deep),sm(60,(H-wl)*0.8,d)*0.88)
    # glints: thin horizontal streaks
    g=fbm(XX/46+seed*2,(d**0.7)/0.9,3)
    g=sm(.62,.80,g)*sm(4,50,d)*sm((H-wl)*.75,60,d)
    col=col+g[...,None]*C(sheen)*(0.10+0.5*np.clip(ref.mean(-1)-.2,0,1))[...,None]
    dk=sm(.60,.30,fbm(XX/90+seed,(d**0.7)/1.6,3))*sm(10,80,d)
    col=col*(1-0.22*dk)[...,None]
    m=sm(-1,1.5,YY-wl)
    return over(img,col,m)
