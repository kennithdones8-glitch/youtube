"""Cartoon kitten: follow the real call's pitch and loudness harmonic by harmonic, sing it back higher, rounder, smoother."""
import numpy as np, soundfile as sf
S='data/meow/'  # needs cat/meow_1.flac and cat/meow_2.flac (the cleaned recordings) and an empty look/ folder
sm=lambda v,n:np.convolve(np.pad(v,(n//2,n-1-n//2),'edge'),np.hanning(n+2)[1:-1]/np.hanning(n+2).sum(),'valid')
def track(x,sr,lo=600,hi=1500):
    H,W=240,2048;p=np.pad(x,W//2);t=[];
    for i in range(0,len(x),H):
        w=p[i:i+W]*np.hanning(W);a=np.fft.irfft(np.abs(np.fft.rfft(w,2*W))**2)
        a0,b0=int(sr/hi),int(sr/lo);k=a0+a[a0:b0].argmax();t.append((sr/k,a[k]/(a[0]+1e-9)))
    t=np.array(t);good=t[:,1]>.5;idx=np.arange(len(t));f=np.interp(idx,idx[good],t[good,0])
    f=np.array([np.median(f[max(0,i-4):i+5]) for i in idx])
    return np.interp(np.arange(len(x)),idx*H,sm(f,15))
def cute(x,sr,up,length,soft,real,lilt):
    f=track(x,sr);ph=np.cumsum(f)/sr*2*np.pi;n=len(x);m=int(length*sr);pos=np.linspace(0,n-1,m)
    u=np.linspace(0,1,m);g=np.interp(pos,np.arange(n),f)
    mid=np.exp(np.log(g).mean());g=mid*(g/mid)**1.25*up*(1+lilt*np.sin(np.pi*np.minimum(1,u*2.2))**2)*(1+.010*np.sin(2*np.pi*7*u*length)*u)
    P=np.cumsum(g)/sr*2*np.pi;o=np.zeros(m)
    for h in range(1,9):
        a=sm(np.abs(sm((x*np.exp(-1j*h*ph)).real,961)+1j*sm((x*np.exp(-1j*h*ph)).imag,961)),1201)
        o+=np.interp(pos,np.arange(n),a)*np.exp(-soft*(h-1))*(g*h<11000)*np.sin(h*P+h*.7)
    o/=np.abs(o).max()
    src=np.interp(np.arange(0,n-1,up),np.arange(n),x);src=np.interp(np.linspace(0,len(src)-1,m),np.arange(len(src)),src);src/=np.abs(src).max()
    o=(1-real)*o+real*src
    e=np.minimum(1,u*length/.035)**1.0*np.cos(np.pi/2*np.clip((u-.68)/.32,0,1))**1.5
    o=o*e;o/=np.abs(o).max();return o.astype('float32'),(g.min(),g.max())
if __name__=='__main__':
    V={'A':(1.15,.42,.35,.25,.05),'B':(1.35,.38,.60,.10,.10),'C':(1.60,.32,.95,0,.18)}
    for k,(up,ln,so,re,li) in V.items():
        out=[]
        for i,d in ((1,0),(2,-.03)):
            x,sr=sf.read(S+f'cat/meow_{i}.flac');y,r=cute(x,sr,up,ln+d,so,re,li);sf.write(S+f'cat/cute_{k}{i}.wav',y,sr);print(k,i,round(len(y)/sr,2),'pitch %d-%d'%r);out+=[np.zeros(int(.35*sr)),y*.7]
        sf.write(S+f'look/meow_{k}.wav',np.concatenate(out+[np.zeros(int(.4*sr))]),sr)
