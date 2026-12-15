# Extract ACEDUMP1 card dumps from an e-Reader+ 128KB save backup.
import sys, os, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ecard import from_reduced
def extract(sav, outdir):
    d=open(sav,"rb").read()
    os.makedirs(outdir, exist_ok=True)
    found=[]
    for s in range(len(d)//0x1000):
        sec=d[s*0x1000:(s+1)*0x1000]
        if sec[:8]!=b"ACEDUMP1": continue
        seq=struct.unpack_from("<I",sec,8)[0]; ln=struct.unpack_from("<I",sec,0x10)[0]
        red=sec[0x20:0x20+ln]
        open(os.path.join(outdir,"dump%02d_reduced.raw"%seq),"wb").write(red)
        open(os.path.join(outdir,"dump%02d.bin"%seq),"wb").write(from_reduced(red))
        found.append((seq,s,red[:12].hex(' ')))
    return found
if __name__=="__main__":
    for f in extract(sys.argv[1], sys.argv[2]): print("dump #%d (sector %02x) reduced header %s"%f)
