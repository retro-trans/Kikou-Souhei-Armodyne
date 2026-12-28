/* -lh5-/-lh7- style encoder producing streams for the game's decoder (methods 8 and 12).
   pack(src,n,dst,cap,method) -> bytes written (header included) or -1 */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32;
#define API __declspec(dllexport)
typedef struct{u16 c,p;}Tok;
static __thread u8*O,*OE; static __thread u32 acc; static __thread int nb;
static void put(int n,u32 v){ while(n--){ acc=acc<<1|(v>>n&1); if(++nb==8){ if(O<OE)*O=acc; O++; nb=0; acc=0; } } }
static void lens(const u32*f,int n,int max,u8*len){ /* package by heap-free O(n^2)-ish Huffman, then limit */
  static __thread int par[1100]; static __thread u32 w[1100]; static __thread u8 done[1100];
  u32 g[600]; memcpy(g,f,n*4);
  for(;;){ int m=0; int id[600]; memset(len,0,n); for(int i=0;i<n;i++) if(g[i]) id[m++]=i;
    if(m<2) return; 
    for(int i=0;i<m;i++){w[i]=g[id[i]];done[i]=0;par[i]=-1;} int t=m;
    for(int k=0;k<m-1;k++){ int a=-1,b=-1; for(int i=0;i<t;i++) if(!done[i]){ if(a<0||w[i]<w[a]){b=a;a=i;} else if(b<0||w[i]<w[b]) b=i; }
      done[a]=done[b]=1; par[a]=par[b]=t; w[t]=w[a]+w[b]; done[t]=0; par[t]=-1; t++; }
    int mx=0; for(int i=0;i<m;i++){ int l=0,x=i; while(par[x]>=0){x=par[x];l++;} len[id[i]]=l; if(l>mx)mx=l; }
    if(mx<=max) return; for(int i=0;i<n;i++) if(g[i]) g[i]=(g[i]>>1)|1; } }
static void codes(const u8*len,int n,u16*code){ u32 c=0; for(int l=1;l<=16;l++){ for(int i=0;i<n;i++) if(len[i]==l) code[i]=c++; c<<=1; } }
static int nz(const u32*f,int n,int*last){ int k=0; for(int i=0;i<n;i++) if(f[i]){k++;*last=i;} return k; }
static void put_pt(const u8*L,int n,int nbit,int sp){ while(n>0&&!L[n-1])n--; put(nbit,n); int i=0; while(i<n){ int k=L[i++]; if(k<=6) put(3,k); else { put(3,7); for(int j=7;j<k;j++)put(1,1); put(1,0);} 
    if(i==sp){ int z=0; while(z<3&&i+z<6&&!L[i+z])z++; put(2,z); i+=z; } } }
static int slot(int d){ int s=0; while(d){s++;d>>=1;} return s; }
static void block(Tok*T,int n,int np){ u32 cf[510]={0},pf[17]={0},tf[19]={0}; int last=0,pb=(np-10)&5; if(!n)return;
  for(int i=0;i<n;i++){ cf[T[i].c]++; if(T[i].c>255) pf[slot(T[i].p)]++; }
  put(16,n&0xffff);
  u8 CL[510]={0},PL[17]={0},TL[19]={0}; u16 CC[510]={0},PC[17]={0},TC[19]={0};
  int kc=nz(cf,510,&last);
  if(kc==1){ put(5,0);put(5,0); put(9,0); put(9,last); }
  else { lens(cf,510,16,CL); codes(CL,510,CC); int m=510; while(m>0&&!CL[m-1])m--; if(m>509) m=509;
    for(int pass=0;pass<2;pass++){ 
      if(pass){ int l2=0; int k=nz(tf,19,&l2); if(k==1){ put(5,0);put(5,l2);} else { lens(tf,19,16,TL); codes(TL,19,TC); put_pt(TL,19,5,3);} put(9,m); if(k==1) memset(TL,0,19); }
      int i=0; while(i<m){ int k=CL[i]; if(k){ if(pass) put(TL[k+2],TC[k+2]); else tf[k+2]++; i++; continue; }
        int z=0; while(i+z<m&&!CL[i+z])z++; i+=z;
        while(z){ if(z<3){ if(pass) put(TL[0],TC[0]); else tf[0]++; z--; }
          else if(z<=18){ if(pass){put(TL[1],TC[1]);put(4,z-3);} else tf[1]++; z=0; }
          else if(z==19){ if(pass) put(TL[0],TC[0]); else tf[0]++; z--; }
          else { int q=z>531?531:z; if(pass){put(TL[2],TC[2]);put(9,q-20);} else tf[2]++; z-=q; } } } } }
  int kp=nz(pf,17,&last); if(kp==0){put(pb,0);put(pb,0);} else if(kp==1){put(pb,0);put(pb,last);} else { lens(pf,np,16,PL); codes(PL,np,PC); put_pt(PL,np,pb,-1); }
  for(int i=0;i<n;i++){ put(CL[T[i].c],CC[T[i].c]); if(T[i].c>255){ int s=slot(T[i].p); put(PL[s],PC[s]); if(s>1) put(s-1,T[i].p&((1<<(s-1))-1)); } } }
API int pack(const u8*s,int n,u8*d,int cap,int method){
  int np=method==12?17:14, win=method==12?65535:8191; if(cap<16||(method!=8&&method!=12)) return -1; OE=d+cap; O=d; *O++=method;
  if(n<0x8000){*O++=n>>8;*O++=n;} else if(n<0x400000){*O++=0x80|(n>>8&0x7f);*O++=n;*O++=n>>15;} else {*O++=0x80|(n>>8&0x7f);*O++=n;*O++=0x80|(n>>15&0x7f);*O++=n>>22;}
  int*head=malloc(65536*4),*prev=malloc(n*4+4); memset(head,255,65536*4); Tok*T=malloc(sizeof(Tok)*32768); int nt=0; nb=0;acc=0;
  int pl=0,pd=0; 
  #define H(i) ((s[i]*0x9E5F^s[i+1]*0x1F3D^s[i+2]*0x3B9)&0xffff)
  int i=0; 
  while(i<n){ int bl=0,bd=0; if(i+3<=n){ int mx=n-i>255?255:n-i; int h=head[H(i)],ch=400; while(h>=0&&i-h<=win&&ch--){ if(s[h+bl]==s[i+bl]){ int l=0; while(l<mx&&s[h+l]==s[i+l])l++; if(l>bl){bl=l;bd=i-h;if(l==mx)break;} } h=prev[h]; } }
    #define INS(k) if((k)+3<=n){int q=H(k);prev[k]=head[q];head[q]=k;}
    if(pl>=3&&pl>=bl){ T[nt].c=pl-3+256;T[nt++].p=pd-1; for(int k=i;k<i-1+pl;k++){INS(k)} i+=pl-1; pl=0; }
    else { if(pl){ T[nt].c=s[i-1];T[nt++].p=0; } INS(i) if(bl>=3){pl=bl;pd=bd;} else { pl=0; T[nt].c=s[i];T[nt++].p=0; } i++; }
    if(nt>=16000&&!pl){ block(T,nt,np); nt=0; } 
    if(nt>=32760) return -1; }
  if(pl){ if(pl>=3){ T[nt].c=s[i-1];T[nt++].p=0; } }
  block(T,nt,np); if(nb) put(8-nb,0); int r=O-d; if(r&1){ if(O<OE)*O=0; O++; r++; } free(head);free(prev);free(T); return O>OE?-1:r; }
