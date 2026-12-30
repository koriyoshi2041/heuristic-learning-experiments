"""Minimal offline deployment. The receiver sees just two yes/no answers, one per stroke."""
from bisect import bisect_right
from pathlib import Path
import argparse, json, math, struct
BASE=Path(__file__).resolve().parent

def instrument(action, distance_m):
    """Run next to the instrument. Only the result travels to the receiver."""
    if action not in ('S','T') or not math.isfinite(distance_m) or distance_m<0:
        raise ValueError('Use S or T and a finite nonnegative distance in metres')
    return int(distance_m < (.10 if action=='S' else .085))

def pack_book(path):
    b=json.loads((BASE/'reference/main_book.json').read_text())
    routes=b['channels']['pair']
    assert [r['message'] for r in routes]==list(range(4))
    assert all(len(r['route'])==80 for r in routes)
    raw=struct.pack('<16d',*(b['A']+b['L']))
    for r in routes:
        code=sum((letter=='T')<<i for i,letter in enumerate(r['route']))
        raw+=code.to_bytes(10,'little')
    assert len(raw)==168
    path.write_bytes(raw)

def receiver(single_bit,tap_bit,path=BASE/'routing.bin'):
    if any(type(v) not in (int,bool) or v not in (0,1) for v in (single_bit,tap_bit)):
        raise ValueError('Expect two binary integers in S,T order')
    buf=path.read_bytes()
    if len(buf)!=168:raise ValueError('Bad routing file')
    cuts=struct.unpack('<16d',buf[:128])
    off=128+10*(single_bit*2+tap_bit)
    code=int.from_bytes(buf[off:off+10],'little')
    def policy(a,L):
        if not (0<=a<.448 and .665<L and math.isfinite(L)):
            raise ValueError('Outside the specified long-shot region')
        i=bisect_right(cuts[:9],a)*8+bisect_right(cuts[9:],L)
        return 'T' if (code>>i)&1 else 'S'
    return policy

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('bits',choices=['00','01','10','11'])
    p.add_argument('a',type=float,help='absolute lateral component after steering correction')
    p.add_argument('L',type=float,help='initial distance in metres')
    r=p.parse_args()
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        route = Path(tmp) / 'routing.bin'
        pack_book(route)
        print(receiver(*map(int,r.bits),path=route)(r.a,r.L))
