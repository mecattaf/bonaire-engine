"""Independent numpy Q4_K/Q6_K decode for NP64 GEMV fixtures."""
import numpy as np


def decode(raw,codec):
    size={'Q4_K':144,'Q6_K':210}[codec]
    a=np.frombuffer(raw,dtype=np.uint8)
    if len(a)%size:raise ValueError('truncated K-quant block')
    a=a.reshape(-1,size)
    out=np.empty((len(a),256),dtype=np.float32)
    if codec=='Q4_K':
        d=a[:,:2].copy().view('<f2').astype(np.float32).reshape(-1)
        dm=a[:,2:4].copy().view('<f2').astype(np.float32).reshape(-1)
        scales=a[:,4:16]
        for group in range(8):
            if group<4:sc=scales[:,group]&63;mn=scales[:,group+4]&63
            else:
                sc=(scales[:,group+4]&15)|((scales[:,group-4]>>6)<<4)
                mn=(scales[:,group+4]>>4)|((scales[:,group]>>6)<<4)
            q=a[:,16+(group//2)*32:16+(group//2+1)*32]
            q=q&15 if group%2==0 else q>>4
            out[:,group*32:(group+1)*32]=(d*sc)[:,None]*q-(dm*mn)[:,None]
    else:
        d=a[:,208:210].copy().view('<f2').astype(np.float32).reshape(-1)
        scales=a[:,192:208].copy().view(np.int8)
        for at in range(256):
            half=at//128;quarter=(at%128)//32;lane=at%32
            ql=a[:,half*64+lane+(32 if quarter%2 else 0)]
            low=ql&15 if quarter<2 else ql>>4
            high=(a[:,128+half*32+lane]>>(2*quarter))&3
            q=(low|(high<<4)).astype(np.int16)-32
            out[:,at]=d*scales[:,at//16]*q
    return out
