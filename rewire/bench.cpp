// Full core. The host may select the program at a single I/O read after the checkpoint.
#include "Vsystem.h"
#include "verilated_save.h"
#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <stdexcept>
using U=uint32_t;
static void check(bool ok,const char *why){if(!ok)throw std::runtime_error(why);}
int main(int argc,char**argv){
    check(argc==5,"image checkpoint orderSeed budget");
    Vsystem s;
    s.clk=0;s.resetn=0;s.load=1;s.mode=0;
    auto tick=[&](){s.eval();s.clk=1;s.eval();s.clk=0;s.eval();};
    FILE *f=fopen(argv[1],"rb");check(f,"RAM");
    for(U i=0;i<8192;i++){
        U w;check(fread(&w,4,1,f)==1,"short image");
        s.data=w;s.index=i;tick();
    }
    check(fgetc(f)==EOF,"long image");fclose(f);
    s.load=0;tick();s.resetn=1;
    U prefix=0,limit=atoi(argv[4]);
    auto run=[&](bool boot){
        U cycles=0,requests=0,retired=0,custom=0,loads=0,stores=0,fetch=0,waits=0;
        U last=0,a=0,b=0,z=0,op=0,issue=0,stalled=0;
        bool waiting=false;
        for(;;){
            U t=prefix+cycles;
            check(!s.trap && t==s.cycles && t+8193<limit,"trap, counter or timeout");
            if(s.bus){
                U addr=s.observed;
                if(s.fetch){check(addr<0x6800,"code address");fetch++;}
                else if(s.store)stores++;else loads++;
                check(addr<0x8000 || (addr>=0x10000 && addr<=0x1001c),"alias");
                if(addr>=0x6800 && addr<0x6800+340*4){
                    check(!s.store,"modified job");
                    if(boot)check(addr<0x6800+289*4 || addr>=0x6800+337*4,"early task access");
                    else check(addr<0x6800+33*4 || addr>=0x6800+289*4,"early work reused");
                }
                if(addr>=0x10000 && !s.store) check(!boot && addr==0x10000,"bad I/O");
            }
            if(waiting)check(s.accepted && s.pa==a && s.pb==b && s.pi==op,"held operand");
            if(s.pending || s.accepted){
                check(requests==custom,"double issue");
                if(!waiting){a=s.pa;b=s.pb;op=s.pi;issue=t;}
                if(s.pending){waits++;waiting=true;stalled=1;}
                if(s.accepted){requests++;waiting=false;z=s.pz;}
            }
            if(s.rv){
                retired++;
                if((s.insn&127)==43){
                    custom++;
                    check(requests==custom && s.insn==op && s.a==a && s.b==b && s.dest &&
                          s.dest==((op>>7)&31) && s.rd==z && issue<t,"retirement");
                    printf("R %u %u %u %u %u %u %u %u\n",issue,t,s.pc,op,a,b,z,stalled);
                    stalled=0;
                }
            }
            U tag=s.event_id,v=s.payload;
            if(tag)printf("E %u %u %u %u %u\n",tag,v,t,retired,custom);
            tick();cycles++;
            if(tag==1 || tag==7){
                check(!waiting && custom==requests && (boot?(tag==1 && v==1):(tag==7 && v==0)),"outcome");
                printf("Z %u %u %u %u %u %u %u\n",cycles,retired,custom,loads,stores,fetch,waits);
                return cycles;
            }
        }
    };
    printf("M 3\n");
    prefix=run(true);
    {VerilatedSave v;v.open(argv[2]);v<<s;v.close();}
    std::array<U,3> order{0,1,2};
    std::mt19937 rng(strtoul(argv[3],nullptr,10));
    std::shuffle(order.begin(),order.end(),rng);
    for(U m:order){
        VerilatedRestore v;v.open(argv[2]);v>>s;v.close();
        s.mode=m;s.eval();printf("M %u\n",m);run(false);
    }
}
