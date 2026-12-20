#include "Vprobe.h"
#include <vector>
#include <string>
#include <iostream>
#include <sstream>
#include <cstdint>
using namespace std;
int main(int argc,char**argv){
 if(argc!=2) return 2;
 string arch=argv[1]; bool br=arch=="BRV", cv=arch=="CP"||arch=="PX";
 Vprobe d;
 cout<<"arch,layout,aligned,count,grant_period,ok,observed_pcs\n";
 for(int n=3;n<=8;n++)for(int mask=0;mask<(1<<n);mask++){
  string layout; vector<unsigned> body;
  unsigned size=0;
  for(int i=0;i<n;i++){bool w=mask&(1<<i);layout+=w?'W':'C';body.push_back(8+size);size+=w?4:2;}
  if((cv && size%4)||(br && layout.back()=='C')) continue;
  for(unsigned count: {1u,2u,3u})for(int period=1;period<=(br?1:2);period++){
   vector<uint32_t> mem(64,0x13);
   mem[0]=(count<<20)|0x93; // addi x1,zero,count
   if(cv)mem[1]=(((4+size)/4)<<20)|(1<<15)|(4<<12)|(14<<7)|0x2b;
   else if(br)mem[1]=(1<<15)|(6<<12)|0x2b;
   else mem[1]=(((body.back()-4)/2)<<20)|(1<<15)|(4<<12)|0x7b;
   auto put=[&](unsigned a,uint32_t v){int k=(a%4)*8;mem[a/4]=(mem[a/4]&~(0xffffu<<k))|((v&65535u)<<k);};
   for(int i=0;i<n;i++){
    bool w=layout[i]=='W';
    unsigned v=w?0x00130313:0x0305; // addi x6,x6,1 or c.addi x6,1
    if(br && i==n-1)v=0x702b; // explicit lp.end
    put(body[i],v);if(w)put(body[i]+2,v>>16);
   }
   put(8+size,0x006f);put(10+size,0); // jal x0,0 at exit
   vector<unsigned> expected{0,4},seen;
   for(unsigned k=0;k<count;k++)expected.insert(expected.end(),body.begin(),body.end());
   expected.push_back(8+size);
   d.rdata=mem[0];d.valid=0;d.gnt=0;
   for(int t=-6;t<250;t++){
    d.rst_n=t>=0;d.clk=0;d.gnt=0;d.eval();
    d.gnt=d.req && (t>=0 && t%period==0);d.eval();
    if(t>=0 && d.issue){seen.push_back(d.pc);if(d.pc==8+size||seen.size()>expected.size())break;}
    bool grant=d.gnt && d.req;
    unsigned word=(d.addr>>2)&63;
    d.clk=1;d.eval();d.valid=grant;d.rdata=(br||grant)?mem[word]:0;
   }
   cout<<arch<<","<<layout<<","<<(size%4==0)<<","<<count<<","<<period<<","<<(seen==expected)<<",";
   for(unsigned v:seen)cout<<v<<" ";
   cout<<"\n";
  }
 }
 d.final();
}
