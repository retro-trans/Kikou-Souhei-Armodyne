/* Armodyne decompressors, ported from SCPS_151.14 (dispatcher 0x185a80, table 0x1d9e70).
   Header: method byte, then size: 15 bits BE, +7 bits (<<15) and +8 bits (<<22) when the top bits are set.
   unpack(src,srclen,dst,cap,&used) -> output size, or -1 on malformed input. */
#include <stdint.h>
#include <string.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32;
#define API __declspec(dllexport)
static const u8 *S,*E; static int bad;
static inline int gb(void){ if(S>=E){bad=1;return 0;} return *S++; }

API int header(const u8*s,int n,int*size){
  if(n<3) return -1; int p=1; u32 v=s[1]<<8|s[2]; p=3;
  u32 r=v&0x7fff;
  if(v&0x8000){ if(n<4) return -1; r|=(s[3]&0x7f)<<15; p=4; if(s[3]&0x80){ if(n<5) return -1; r|=(u32)s[4]<<22; p=5; } }
  *size=r; return p;
}
static int lzss(u8*d,int n){ int o=0;
  while(!bad){ int f=gb(); for(int b=0;b<8;b++){ 
    if(f>>b&1) d[o++]=gb();
    else { int a=gb(),c=gb(),l=(c&15)+3,k=(c>>4)<<8|a; if(!k||k>o||o+l>n+32) return -1; while(l--){d[o]=d[o-k];o++;} }
    if(o>=n) return n; if(bad) return -1; } }
  return -1; }
static int bitsv; static inline int bit4(void){ if(bitsv==1) bitsv=gb()|0x100; int b=bitsv&1; bitsv>>=1; return b; }
static int lz4v(u8*d,int n){ int o=0; bitsv=1;
  while(!bad){ if(bit4()) d[o++]=gb();
    else { int l,k; if(bit4()){ int a=gb(),c=gb(); l=(c&7)+1; if(l==1) l=gb(); k=((c<<5)&0xff00)|a; l+=1; }
           else { l=bit4()<<1; l|=bit4(); l+=3; k=gb(); }
           if(!k||k>o||o+l>n+300) return -1; while(l--){d[o]=d[o-k];o++;} }
    if(o>=n) return n; }
  return -1; }
static int bpe(u8*d,int n){ int o=0; u8 L[256],R[256],st[512];
  while(!bad){ for(int i=0;i<256;i++)L[i]=i; int t=0;
    while(t<256){ int c=(int8_t)gb(); if(bad) return -1; if(c<0){ t-=c; if(t==256)break; c=0; }
      do{ if(t>255) return -1; L[t]=gb(); if(L[t]!=t) R[t]=gb(); t++; }while(--c>=0); }
    int c=gb()<<8; c|=gb(); int sp=0; 
    for(;;){ int x; if(sp) x=st[--sp]; else { if(!c) break; c--; x=gb(); if(bad) return -1; }
      if(L[x]==x){ d[o++]=x; if(o>=n) return n; } else { if(sp>500) return -1; st[sp++]=R[x]; st[sp++]=L[x]; } } }
  return -1; }
/* LHA static Huffman (-lh5- / -lh7-); bits are MSB first */
static u32 bb; static int bn;
static int gbits(int n){ int r=0; while(n--){ if(!bn){ if(S<E) bb=*S++; else { bb=0; if(++bad>64) return 0; } bn=8; } bn--; r=r<<1|(bb>>bn&1);} return r; }
typedef struct{ int cnt[17]; u16 sym[600]; int single; } Huf;
static int build(Huf*h,const u8*len,int n){ memset(h->cnt,0,sizeof h->cnt); for(int i=0;i<n;i++){ if(len[i]>16) return -1; h->cnt[len[i]]++; }
  h->cnt[0]=0; int off[18]; off[1]=0; u32 k=0; for(int i=1;i<=16;i++){ off[i+1]=off[i]+h->cnt[i]; k+=(u32)h->cnt[i]<<(16-i);} if(k!=65536) return -1;
  for(int i=0;i<n;i++) if(len[i]) h->sym[off[len[i]]++]=i; h->single=-1; return 0; }
static int dec(Huf*h){ if(h->single>=0) return h->single; int c=0,f=0,ix=0; for(int l=1;l<=16;l++){ c|=gbits(1); int n=h->cnt[l]; if(c-n<f) return h->sym[ix+c-f]; ix+=n; f=(f+n)<<1; c<<=1; } bad=99; return 0; }
static int pt(Huf*h,int nn,int nb,int sp){ u8 L[32]={0}; int n=gbits(nb); if(!n){ h->single=gbits(nb); return 0; } if(n>nn) return -1;
  int i=0; while(i<n){ int c=gbits(3); if(c==7) while(gbits(1)){ if(++c>16) return -1; } L[i++]=c; if(i==sp){ int z=gbits(2); while(z--&&i<32) L[i++]=0; } }
  return build(h,L,nn); }
static int lh(u8*d,int n,int np){ int pb=((np-10)&5); static Huf T,C,P; int o=0; bn=0;
  while(o<n){ int blk=gbits(16); if(!blk) blk=65536; if(pt(&T,19,5,3)) return -1;
    int cn=gbits(9); if(!cn) C.single=gbits(9); else { if(cn>509) return -1; u8 L[520]={0}; int i=0; while(i<cn){ int c=dec(&T); if(bad>64) return -1;
        if(c<=2){ int z= c==0?1: c==1?gbits(4)+3: gbits(9)+20; while(z--){ if(i>=509) return -1; L[i++]=0; } } else L[i++]=c-2; } if(build(&C,L,509)) return -1; }
    if(pt(&P,np,pb,-1)) return -1;
    while(blk-- && o<n){ int c=dec(&C); if(bad>64) return -1; if(c<256) d[o++]=c; else { int l=c-253,p=dec(&P); if(p>1) p=(1<<(p-1))+gbits(p-1); p++; if(p>o||o+l>n+600) return -1; while(l--){d[o]=d[o-p];o++;} } } }
  return n; }
API int unpack(const u8*s,int n,u8*d,int cap,int*used){ int sz,h=header(s,n,&sz); if(h<0||sz+1024>cap) return -1; S=s+h;E=s+n;bad=0; int r=-1;
  switch(s[0]){ case 0: if(h+sz>n) return -1; memcpy(d,S,sz); S+=sz; r=sz; break;
    case 3:r=lzss(d,sz);break; case 4:r=lz4v(d,sz);break; case 7:r=bpe(d,sz);break;
    case 8:r=lh(d,sz,14);break; case 12:r=lh(d,sz,17);break;
    case 9:r=lh(d,sz,14); if(r>=0) for(int i=2;i+1<sz;i+=2){ u16 a=d[i]|d[i+1]<<8,b=d[i-2]|d[i-1]<<8; a+=b; d[i]=a; d[i+1]=a>>8; } break; }
  *used=S-s; return r; }
