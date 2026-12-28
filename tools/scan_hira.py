"""List extracted files holding real sentences (5+ hiragana in one run), with counts."""
import glob,re,os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from multiprocessing import Pool
import armo
R=re.compile(rb'(?:\x82[\x9f-\xf1]){5,}|(?:\x83[\x40-\x7e\x80-\x96]|\x81\x5b){6,}')
def one(p):
    d=open(p,'rb').read(); m=[x.group() for x in R.finditer(d) if len(set(x.group()[1::2]))>4]
    return os.path.basename(p),len(m),(m[0][:24].decode('cp932','replace') if m else '')
if __name__=='__main__':
    ps=glob.glob(armo.SRC+'/bank/*.bin')+glob.glob(armo.SRC+'/pack0/*.bin')
    with Pool(8) as P:
        for f,n,e in sorted(P.map(one,ps,64)):
            if n: print(f,n,e)
