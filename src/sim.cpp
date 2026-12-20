#include "Vsystem.h"
#include "verilated_save.h"
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <stdexcept>
static void need(bool ok,const char *msg){ if(!ok) throw std::runtime_error(msg); }
int main(int argc,char **argv){
 // snapshot file, mode (-1 to save checkpoint), cycle deadline, [image]
 need(argc==4||argc==5,"usage");
 Vsystem s;
 auto tick=[&](){s.eval();s.clk=1;s.eval();s.clk=0;s.eval();};
 int mode=atoi(argv[2]); unsigned deadline=strtoul(argv[3],0,10);
 if(mode<0){
   need(argc==5,"image"); FILE* f=fopen(argv[4],"rb");need(f,"file");
   s.clk=0;s.resetn=0;s.mode=0;s.load=1;
   for(int i=0;i<8192;i++){
     uint32_t w;
     need(fread(&w,4,1,f)==1,"short");s.data=w;s.index=i;tick();
   }
   fclose(f);s.load=0;tick();s.resetn=1;
   for(int i=0;i<50000;i++){
     if(s.trap || (s.rv && getenv("DEBUG"))) fprintf(stderr,"t=%d pc=%x insn=%x rd=%x\n",i,s.pc,s.insn,s.rd); need(!s.trap,"boot trap");
     bool checkpoint=s.event_id==1;tick();
     if(checkpoint){
       VerilatedSave out;out.open(argv[1]);out<<s;out.close();
       printf("1 0 %u\n",s.cycles);return 0;
     }
   }
   return 2;
 }
 VerilatedRestore in;in.open(argv[1]);in>>s;in.close();
 s.mode=mode;s.eval();
 unsigned c=0,ret=0,acc=0,custom=0,reads=0,writes=0,fetch=0,waits=0,start=0;
 bool timed=false;unsigned op=0,a=0,b=0,z=0,when=0;
 for(unsigned t=0;t<deadline+20000;t++){
   need(!s.trap,"trap");unsigned id=s.event_id, val=s.payload;
   if(id==2){need(!timed,"restart"); timed=true; start=s.cycles;}
   if(timed){
     c=s.cycles-start;
     if(s.bus){ if(s.fetch)fetch++; else if(s.store)writes++;else reads++; }
     if(s.pending)waits++;
     if(s.accepted){
       need(acc==custom,"duplicate");acc++;
       op=s.pi;a=s.pa;b=s.pb;z=s.pz;when=c;
     }
     if(s.rv){
       ret++;
       if((s.insn&127)==0x2b){
         custom++;
         need(acc==custom && s.insn==op && s.a==a && s.b==b &&
              s.dest==((op>>7)&31) && s.dest && s.rd==z,"writeback");
         unsigned f=(op>>12)&7;
         need((mode&f)&& (f==1||f==2||f==4),"disabled opcode");
         need(z==__builtin_popcount(f==1?a:f==2?a^b:a&b),"operand result");
         printf("X %u %u %u %u %u %u %u %u\n",when,c,s.pc,f,a,b,z,s.dest);
       }
     }
     if(id)printf("E %u %u %u\n",id,val,c);
     if(id==7 || c==deadline){
       if(id==7)need(acc==custom,"missing retire");
       printf("M %u %u %u %u %u %u %u %u %u %u\n",c,start,s.cycles,ret,acc,custom,reads,writes,fetch,waits);
       return 0;
     }
   }
   auto before=s.cycles;tick();need(s.cycles==before+1,"cycle drift");
 }
 return 3;
}
