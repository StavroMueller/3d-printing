import os
import sys, numpy as np, trimesh, manifold3d as m3
from manifold3d import Manifold, CrossSection
from matplotlib.path import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D=-14.23
def load(p):
    m=trimesh.load(p,process=True); return Manifold(m3.Mesh(np.asarray(m.vertices,np.float32),np.asarray(m.faces,np.uint32)))
rest=load(ROOT+'/variants/palm/trifoglio-palm-rest-right-hand-tpu.stl')
B=ROOT+'/variants/concepts4/trifoglio/'
body=(load(B+'trifoglio-bottom.stl')+load(B+'trifoglio-top.stl')).translate([0,0,0.5])
key=load(B+'trifoglio-key-only.stl').translate([0,0,0.5])
S=0.4
xs=np.arange(-50,95,S); ys=np.arange(-160,50,S); X,Y=np.meshgrid(xs,ys); P=np.c_[X.ravel(),Y.ravel()]
def hmap(m,top):
    H=np.full(X.shape,np.nan)
    for z in np.arange(D+0.2,D+top,0.4):
        cs=m.slice(float(z)); v=[];c=[]
        for poly in cs.to_polygons():
            r=np.vstack([poly,poly[:1]]); v+=list(r); c+=[Path.MOVETO]+[Path.LINETO]*(len(r)-2)+[Path.CLOSEPOLY]
        if v:
            ins=Path(v,c).contains_points(P).reshape(X.shape); H[ins]=z-D
    return H
Hr=hmap(rest,32); Hb=hmap(body,34); Hk=hmap(key,34)
ball=19.28-D+np.sqrt(np.clip(19.05**2-X**2-Y**2,0,None)); ballmask=(X**2+Y**2<19.05**2)
H=np.where(np.isnan(Hr),0,Hr); Hb0=np.where(np.isnan(Hb),0,Hb)
H=np.maximum(H,Hb0); H=np.where(ballmask,np.maximum(H,ball),H)
ls=LightSource(azdeg=315,altdeg=45)
shade=ls.hillshade(H,vert_exag=1.5,dx=S,dy=S)
rgb=np.ones(X.shape+(3,))*0.93
isrest=(~np.isnan(Hr))&(np.where(np.isnan(Hr),0,Hr)>=Hb0)&~ballmask
isbody=(Hb0>np.where(np.isnan(Hr),0,Hr))&~ballmask
rgb[isrest]=[0.25,0.25,0.28]; rgb[isbody]=[0.82,0.82,0.80]; rgb[(~np.isnan(Hk))&isbody]=[0.95,0.75,0.35]; rgb[ballmask]=[0.75,0.1,0.1]
img=rgb*(0.45+0.6*shade[:,:,None]); img=np.clip(img,0,1); img[H==0]=0.96
fig=plt.figure(figsize=(20,11))
a=fig.add_axes([0.03,0.05,0.42,0.9]); a.imshow(img,extent=[xs[0],xs[-1],ys[0],ys[-1]],origin='lower'); a.set_title('From above (you sit at the bottom). Dark = TPU palm rest, orange = key',fontsize=13)
cs=a.contour(X,Y,np.where(isrest,Hr,np.nan),levels=[5,10,15,20,25],colors='w',linewidths=0.6); a.clabel(cs,fmt='%d mm',fontsize=8)
hand=np.load(ROOT+'/variants/palm/hand.npy'); w=hand[:2]; ax_=hand[2:4]; rt=np.array([ax_[1],-ax_[0]])
def oh(u,v): return w+u*ax_+v*rt
palm=np.array([oh(0,-36),oh(0,36),oh(100,41),oh(100,-41),oh(0,-36)]); a.plot(palm[:,0],palm[:,1],'c--',lw=1.5); a.text(*oh(-8,-30),'palm outline (your measurements)',color='c',fontsize=10)
a.plot(*oh(28,0),'c+',ms=14)
# side elevations
def sil(m,axis,ax,color,label,lw=2):
    pts=[]
    out=m.to_mesh(); V=np.asarray(out.vert_properties[:,:3])
    u=V[:,axis]; z=V[:,2]-D
    bins=np.arange(u.min(),u.max()+0.8,0.8); idx=np.digitize(u,bins)
    top=[z[idx==i].max() if (idx==i).any() else np.nan for i in range(1,len(bins)+1)]
    ax.plot(bins,top,color=color,lw=lw,label=label)
for k,(axis,title,xl) in enumerate(((1,'Side view from the right: profile heights above desk','mm, you sit on the left'),(0,'View from your seat: profile heights above desk','mm, key on the left'))):
    b=fig.add_axes([0.52,0.56-0.5*k,0.45,0.36])
    sil(rest,axis,b,'k','palm rest'); sil(body,axis,b,'gray','trackball body')
    t=np.linspace(0,2*np.pi,200); b.plot(19.05*np.cos(t),19.28-D+19.05*np.sin(t),'r',label='ball')
    b.axhline(0,color='k',lw=0.5); b.set_aspect('equal'); b.set_title(title); b.set_xlabel(xl); b.legend(fontsize=8); b.grid(alpha=.3)
fig.savefig(ROOT+'/variants/palm/palm-rest-views.png',dpi=60)
