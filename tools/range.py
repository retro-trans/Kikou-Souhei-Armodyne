"""range.py START END [...]: print a slice of work/source/elf.asm by address."""
import sys
sys.stdout.reconfigure(encoding='utf-8')
import os
L=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','work','source','elf.asm'),encoding='utf-8').read().split('\n')
a=sys.argv[1:]
for s,e in zip(a[::2],a[1::2]):
    print('\n'.join(L[(int(s,16)-0x100000)//4:(int(e,16)-0x100000)//4+1])); print('--')
