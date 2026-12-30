// All (lane, parity) variants of each slow glider, with free blinker phases. Args: data_dir part(A|B|C) 0 1 seconds
// Research code, not cleaned up; comments are in German.
// Abkuerzungen in einer Slow Salvo: Zustand i -> (1..2 Gleiter) -> Zustand j>i mit weniger Kosten
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <time.h>
typedef uint64_t u; 
typedef struct{u r[256][4];}B;
static B st[400][2]; static int L[400],Pp[400],mc[400],p2[400],pre[500]; static u hs[400][2]; static int N,x0,y0,D;
static inline void zeile(const B*a,B*b,int y){
  const u*o=a->r[y-1],*m=a->r[y],*q=a->r[y+1];
  for(int w=0;w<4;w++){
    #define LS(v) ((v[w]<<1)|(w?v[w-1]>>63:0))
    #define RS(v) ((v[w]>>1)|(w<3?v[w+1]<<63:0))
    u a1=LS(o),a2=o[w],a3=RS(o),a4=LS(m),a5=RS(m),a6=LS(q),a7=q[w],a8=RS(q);
    u s1=a1^a2^a3,c1=(a1&a2)|(a3&(a1^a2)),s2=a6^a7^a8,c2=(a6&a7)|(a8&(a6^a7)),s3=a4^a5,c3=a4&a5;
    u s=s1^s2^s3,c4=(s1&s2)|(s3&(s1^s2));
    u t=c1^c2^c3^c4; u v4=(c1&c2)|(c3&c4)|((c1^c2)&(c3^c4)); 
    b->r[y][w]=t&~v4&(s|m[w]);
  }}
static B X[2];
// rechnet Zustand s (gerade Zeit, naechste Generation sn) + Gleiter; 1 = ruhig, Ergebnis in X[0]
static const int g0[4][5][2]={{{0,-1},{-1,0},{1,1},{0,1},{-1,1}}};
static int form[2][5][2];
static int lauf(const B*s,const B*sn,int l,int p,int max){
  X[0]=*s;X[1]=*sn; int gy=(l-D)-y0,gx=D-x0; int lo=999,hi=-1;
  for(int k=0;k<5;k++){int x=gx+form[p][k][0],y=gy+form[p][k][1]; if(y<4||y>251||x<4||x>251)return 0; X[0].r[y][x>>6]|=1ull<<(x&63); if(y<lo)lo=y; if(y>hi)hi=y;}
  for(int t=0;t<max;t++){
    const B*a=&X[t&1];B*b=&X[(t+1)&1]; int nl=999,nh=-1; int A=lo-1,E=hi+1; if(A<2||E>253)return 0;
    for(int y=A;y<=E;y++){u v[4];memcpy(v,b->r[y],32);zeile(a,b,y); if(memcmp(v,b->r[y],32)){if(y<nl)nl=y;nh=y; if(((v[0]^b->r[y][0])&7)||((v[3]^b->r[y][3])>>61))return 0;}}
    if(nh<0)return 1; lo=nl;hi=nh;}
  return 0;}
static u hash(const B*b){u h=1469598103934665603ull;for(int y=0;y<256;y++)for(int w=0;w<4;w++){h^=b->r[y][w]+0x9e3779b97f4a7c15ull*(y*4+w+1);h*=0xff51afd7ed558ccdull;h^=h>>32;}return h;}
static int kost(int l,int p){return (l&1)?3:(p?4:2);}
static void folge(const B*a,B*b){memset(b,0,sizeof*b);for(int y=1;y<255;y++)zeile(a,b,y);}

static void zeiten(const B*z,int l,int p,const B*ende,int*k,int*r){
  static B q[2],g[2],ru[2]; ru[0]=*z;folge(&ru[0],&ru[1]); memset(&g[0],0,sizeof(B)); int gy=(l-D)-y0,gx=D-x0;
  for(int i=0;i<5;i++){int x=gx+form[p][i][0],y=gy+form[p][i][1];g[0].r[y][x>>6]|=1ull<<(x&63);}
  q[0]=ru[0];for(int y=0;y<256;y++)for(int w=0;w<4;w++)q[0].r[y][w]|=g[0].r[y][w]; *k=-1;*r=-1;
  for(int t=1;t<=4096;t++){B*n=&q[t&1];folge(&q[(t+1)&1],n);
    if(*k<0){folge(&g[(t+1)&1],&g[t&1]); if(t%4==0){for(int y=0;y<256&&*k<0;y++)for(int w=0;w<4;w++)if(n->r[y][w]!=(ru[t&1].r[y][w]|g[t&1].r[y][w])){*k=t;break;}}}
    else if(t%2==0&&!memcmp(n,ende,sizeof(B))){*r=t;return;}}}
int main(int c,char**v){
  char fn[300];sprintf(fn,"%s/states_%s.txt",v[1],v[2]);FILE*f=fopen(fn,"r");int W=atoi(v[3]),NW=atoi(v[4]);double tb=atof(v[5]);
  fscanf(f,"%d %d %d %d",&N,&x0,&y0,&D);
  for(int i=0;i<N;i++){int n;fscanf(f,"%d %d %d %d %d",&L[i],&Pp[i],&mc[i],&p2[i],&n);while(n--){int x,y;fscanf(f,"%d %d",&x,&y);st[i][0].r[y][x>>6]|=1ull<<(x&63);} folge(&st[i][0],&st[i][1]);hs[i][0]=hash(&st[i][0]);hs[i][1]=hash(&st[i][1]);pre[i+1]=pre[i]+mc[i];}
  // Gleiterformen: Phase 0 (gespiegelt), Phase 3 fuer ungerade
  int b0[5][2]={{0,-1},{-1,0},{1,1},{0,1},{-1,1}}; memcpy(form[0],b0,sizeof b0);
  {B a,b;memset(&a,0,sizeof a);for(int k=0;k<5;k++)a.r[100+b0[k][1]][1]|=1ull<<(30+b0[k][0]);for(int t=0;t<3;t++){folge(&a,&b);a=b;}int k=0;for(int y=0;y<256;y++)for(int x=64;x<128;x++)if(a.r[y][1]>>(x-64)&1){form[1][k][0]=x-94;form[1][k][1]=y-100;k++;}}
  // Selbsttest: alle Originalschritte
  int bad=0;for(int i=0;i+1<N;i++){if(!lauf(&st[i][0],&st[i][1],L[i],Pp[i],3000)||hash(&X[0])!=hs[i+1][0])bad++;}
  fprintf(stderr,"%s Selbsttest: %d von %d Schritten falsch\n",v[2],bad,N-1); if(W<0)return 0;
  
  // Schichten: Zustaende mit frei gemischten Oszillatorphasen
  typedef struct{B b;u h;int k;int von,l,p;}Z; int MZ=4096; Z*A=malloc(sizeof(Z)*MZ),*C=malloc(sizeof(Z)*MZ); int nA=1,nC;
  A[0].b=st[0][0];A[0].h=hs[0][0];A[0].k=0; int ganz=0; long sims=0; clock_t t0=clock();
  if(p2[0]){A[1].b=st[0][1];A[1].h=hs[0][1];A[1].k=0;nA=2;}
  for(int i=0;i+1<N;i++){ B u1=st[i+1][0];for(int y=0;y<256;y++)for(int w=0;w<4;w++)u1.r[y][w]|=st[i+1][1].r[y][w]; u ziel=hash(&u1); nC=0;
    for(int a=0;a<nA;a++){B an;folge(&A[a].b,&an);
      for(int l=L[i]-14;l<=L[i]+14;l++)for(int p=0;p<2;p++){sims++;if(!lauf(&A[a].b,&an,l,p,3000))continue; B e=X[0],f;folge(&e,&f);u h=hash(&e);
        for(int y=0;y<256;y++)for(int w=0;w<4;w++)f.r[y][w]|=e.r[y][w]; if(hash(&f)!=ziel)continue;
        int k=A[a].k+kost(l,p); printf("%s %d %d %d %d %d ",v[2],i,a,l,p,kost(l,p)); int q;for(q=0;q<nC;q++)if(C[q].h==h)break; int kk,rr;zeiten(&A[a].b,l,p,&e,&kk,&rr);printf("%d %d %d %d %d\n",q,kk,rr,A[a].h==hs[i][0]?0:A[a].h==hs[i][1]?1:-1,h==hs[i+1][0]?0:h==hs[i+1][1]?1:-1);
        if(q<nC){if(k<C[q].k)C[q].k=k;}else if(nC<MZ){C[nC].b=e;C[nC].h=h;C[nC++].k=k;}}}
    if(!nC){fprintf(stderr,"%s Bruch bei %d (%d Zust.)\n",v[2],i,nA); // Originalschritt erzwingen
      int m=1e9;for(int a=0;a<nA;a++)if(A[a].k<m)m=A[a].k; C[0].b=st[i+1][0];C[0].h=hs[i+1][0];C[0].k=m+mc[i];nC=1;printf("%s %d -1 %d %d %d 0\n",v[2],i,L[i],Pp[i],mc[i]);}
    Z*t=A;A=C;C=t;nA=nC;if(nA>ganz)ganz=nA;}
  int m=1e9;for(int a=0;a<nA;a++)if(A[a].k<m)m=A[a].k; fprintf(stderr,"%s Summe %d, max Zustaende %d, sims %ld, %.0f s\n",v[2],m,ganz,sims,(double)(clock()-t0)/CLOCKS_PER_SEC);return 0;}
