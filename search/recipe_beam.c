// Beam search for single-channel recipes. Args: seed beam depth max_gap noise [first gaps ...]; output: kind offset push gliders | gaps
// Research code, not cleaned up; comments are in German.
// Einkanal-Rezepte: Strahlsuche ueber Gleiterabstaende; Ziele: Blockschub (d,d) und Verdoppler
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef uint64_t u; enum{H=160};
typedef struct{u r[H][3];}B;            // 192 x 160
static const int BX=70,BY=70; static u zk[H][3];
static inline int schritt(const B*a,B*b,int*lo,int*hi){int A=*lo-1,E=*hi+1;if(A<2||E>H-3)return 0;int nl=999,nh=-1;
  for(int y=A;y<=E;y++){const u*o=a->r[y-1],*m=a->r[y],*q=a->r[y+1];
   for(int w=0;w<3;w++){
    #define LS(v) ((v[w]<<1)|(w?v[w-1]>>63:0))
    #define RS(v) ((v[w]>>1)|(w<2?v[w+1]<<63:0))
    u a1=LS(o),a2=o[w],a3=RS(o),a4=LS(m),a5=RS(m),a6=LS(q),a7=q[w],a8=RS(q);
    u s1=a1^a2^a3,c1=(a1&a2)|(a3&(a1^a2)),s2=a6^a7^a8,c2=(a6&a7)|(a8&(a6^a7)),s3=a4^a5,c3=a4&a5;
    u s=s1^s2^s3,c4=(s1&s2)|(s3&(s1^s2)),t=c1^c2^c3^c4,v4=(c1&c2)|(c3&c4)|((c1^c2)&(c3^c4));
    b->r[y][w]=t&~v4&(s|m[w]);}
   if(b->r[y][0]|b->r[y][1]|b->r[y][2]){if(y<nl)nl=y;nh=y;if((b->r[y][0]&7)|(b->r[y][2]>>61))return 0;}}
  for(int y=A;y<nl&&y<=E;y++)memset(b->r[y],0,24); 
  if(nh<0)return 0; for(int y=0;y<2;y++){ if(A-1-y>=0)memset(b->r[A-1-y],0,24); if(E+1+y<H)memset(b->r[E+1+y],0,24);}
  *lo=nl;*hi=nh;return 1;}
static void gl(B*b,int*lo,int*hi){int g[5][2]={{0,0},{1,0},{2,0},{2,-1},{1,-2}};for(int k=0;k<5;k++){int x=BX-40+2+g[k][0],y=BY-40+g[k][1];b->r[y][x>>6]|=1ull<<(x&63);if(y<*lo)*lo=y;if(y>*hi)*hi=y;}}
static u hsh(const B*b,int lo,int hi){u h=lo;for(int y=lo;y<=hi;y++)for(int w=0;w<3;w++){h^=b->r[y][w]+zk[y][w];h*=0xff51afd7ed558ccdull;h^=h>>32;}return h;}
static int pop(const B*b,int lo,int hi){int n=0;for(int y=lo;y<=hi;y++)for(int w=0;w<3;w++)n+=__builtin_popcountll(b->r[y][w]);return n;}
typedef struct{int pa,g;u h;float s;}K; typedef struct{int pa,g;}W;
static int vgl(const void*a,const void*b){float x=((K*)a)->s,y=((K*)b)->s;return x<y?-1:x>y;}
static int ziel(B*z,int lo,int hi,int*art,int*d,int*e){ // nach dem letzten Gleiter ausschwingen
  B x[3];memset(x,0,sizeof x);x[0]=*z;int c=0;
  for(int t=1;t<900;t++){int n=t%3,v=(t+2)%3;memset(&x[n],0,sizeof(B));if(!schritt(&x[v],&x[n],&lo,&hi))return 0;
    if(t>150&&t%8==0){int p=pop(&x[n],lo,hi); if(p>200)return 0; if((p==4||p==8)&&!memcmp(&x[n],&x[v],sizeof(B))){c=p;memcpy(z,&x[n],sizeof(B));break;} }}
  if(!c)return 0; int nb=0,px[2],py[2];
  for(int y=lo;y<=hi;y++)for(int w=0;w<3;w++){u m=z->r[y][w];while(m){int b=__builtin_ctzll(m);int xx=w*64+b;m&=m-1;
     #define AN(X,Y) (z->r[Y][(X)>>6]>>((X)&63)&1)
     if(!AN(xx-1,y)&&!AN(xx,y-1)&&AN(xx+1,y)&&AN(xx,y+1)&&AN(xx+1,y+1)){if(nb<2){px[nb]=xx-BX;py[nb]=y-BY;}nb++;}}}
  if(nb*4!=c||nb>2)return 0; *art=nb;
  if(nb==1){*d=px[0]-py[0];*e=px[0]+py[0];return *d==0||*d==7;}
  int o0=px[0]-py[0],o1=px[1]-py[1]; if(!((o0==0||o0==7)&&(o1==0||o1==7)))return 0; *d=o0*100+o1;*e=(px[0]+py[0])*1000+(px[1]+py[1]);return 1;}
int main(int c,char**v){int seed=atoi(v[1]),BR=atoi(v[2]),TM=atoi(v[3]),GM=atoi(v[4]);float rausch=atof(v[5]);srand48(seed);
  for(int y=0;y<H;y++)for(int w=0;w<3;w++)zk[y][w]=((u)(y*3+w+1))*0x9e3779b97f4a7c15ull;
  if(c>6&&v[6][0]=='e'){B b;memset(&b,0,sizeof b);b.r[70][1]|=3ull<<6;b.r[71][1]|=3ull<<6;int lo=70,hi=71,r[]={109,91,94,91,91,92,90,119,90,0};B x;
    for(int i=0;i<10;i++){gl(&b,&lo,&hi);for(int t=0;t<r[i];t++){memset(&x,0,sizeof x);if(!schritt(&b,&x,&lo,&hi)){puts("raus");return 1;}b=x;}}
    int a,d,e;printf("Eichung push8: %d",ziel(&b,lo,hi,&a,&d,&e));printf(" art %d offset %d schub %d\n",a,d,e);return 0;}
  B*S=malloc(sizeof(B)*BR),*N=malloc(sizeof(B)*BR);W*we[40];long mk=(long)BR*(GM-89);K*k=malloc(sizeof(K)*mk);
  long HM=1;while(HM<mk*2)HM*=2;u*hs=calloc(HM,8);int nS=1;memset(S,0,sizeof(B));S[0].r[70][1]|=3ull<<6;S[0].r[71][1]|=3ull<<6;
  if(c>6){int lo=70,hi=71;for(int q=6;q<c;q++){gl(&S[0],&lo,&hi);for(int t=0;t<atoi(v[q]);t++){B x;memset(&x,0,sizeof x);if(!schritt(&S[0],&x,&lo,&hi))return 0;S[0]=x;}}}
  we[0]=malloc(sizeof(W));we[0][0]=(W){-1,0};
  for(int d=1;d<=TM;d++){long nk=0;
    for(int i=0;i<nS;i++){B a=S[i],b;int lo=0,hi=H-1;while(!(a.r[lo][0]|a.r[lo][1]|a.r[lo][2]))lo++;while(!(a.r[hi][0]|a.r[hi][1]|a.r[hi][2]))hi--;
      gl(&a,&lo,&hi);B z=a;int l2=lo,h2=hi,art,o,e;
      if(ziel(&z,l2,h2,&art,&o,&e)&&!(art==1&&e==0&&o==0)){printf("%d %d %d %d |",art,o,e,d);int p=i,rr[40],q=0;for(int D=d-1;D>0;D--){rr[q++]=we[D][p].g;p=we[D][p].pa;}while(q)printf(" %d",rr[--q]);puts("");}
      int ok=1;for(int t=1;t<=GM&&ok;t++){memset(&b,0,sizeof b);ok=schritt(&a,&b,&lo,&hi);a=b;if(ok&&t>=90){u h=hsh(&a,lo,hi);long sl=h&(HM-1);while(hs[sl]&&hs[sl]!=h)sl=(sl+1)&(HM-1);if(hs[sl])continue;hs[sl]=h;
          k[nk++]=(K){i,t,h,(float)(pop(&a,lo,hi)+rausch*drand48()*(1+0.0))};}}}
    fflush(stdout);
    if(nk>BR){qsort(k,nk,sizeof(K),vgl);} int nN=nk<BR?nk:BR; we[d]=malloc(sizeof(W)*nN);
    for(int j=0;j<nN;j++)we[d][j]=(W){k[j].pa,k[j].g};
    for(int j=0;j<nN;j++){B a=S[k[j].pa],b;int lo=0,hi=H-1;while(!(a.r[lo][0]|a.r[lo][1]|a.r[lo][2]))lo++;while(!(a.r[hi][0]|a.r[hi][1]|a.r[hi][2]))hi--;gl(&a,&lo,&hi);for(int t=0;t<k[j].g;t++){memset(&b,0,sizeof b);schritt(&a,&b,&lo,&hi);a=b;}N[j]=a;}
    B*t=S;S=N;N=t;nS=nN;memset(hs,0,HM*8);fprintf(stderr,"Tiefe %d: %ld Kinder, %d behalten, Punkte %.0f..%.0f\n",d,nk,nN,nk?k[0].s:0,nk?k[nN-1].s:0);}
}
