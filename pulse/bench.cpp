// Full core. The host may select the program at a single I/O read after the checkpoint.
#include "Vsystem.h"
#include "verilated_save.h"
#include <algorithm>
#include <vector>
#include <string>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <stdexcept>
using U=uint32_t;
static void check(bool ok,const char *why){if(!ok)throw std::runtime_error(why);}
int main(int argc,char**argv){
    check(argc==7,"image checkpoint orderSeed budget dataEnd arms");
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
    U prefix=0,limit=atoi(argv[4]),end=atoi(argv[5]);
    check(end>0x4800 && end<=0x7800,"stack reserve");
    auto run=[&](bool boot){
        U cycles=0,requests=0,retired=0,custom=0,loads=0,stores=0,fetch=0,waits=0;
        U last=0,a=0,b=0,z=0,op=0,issue=0,stalled=0;
        bool waiting=false;
        for(;;){
            U t=prefix+cycles;
            check(!s.trap && t==s.cycles && t+8193<limit,"trap, counter or timeout");
            if(s.bus){
                U addr=s.observed;
                if(s.fetch){check(addr<0x4800,"code address");fetch++;}
                else if(s.store)stores++;else loads++;
                check(addr<0x8000 || (addr>=0x10000 && addr<=0x10024),"alias");
                if(!s.fetch && addr<0x8000){
                    if(s.store)check(addr>=0x7800,"outside stack");
                    else check(addr<end || addr>=0x7800,"uninitialized region");
                    if(boot)check(addr<0x4800 || addr>=0x7800,"pre-fork data access");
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
    printf("M 7\n");
    prefix=run(true);
    {VerilatedSave v;v.open(argv[2]);v<<s;v.close();}
    std::vector<U> order;
    for(char c:std::string(argv[6])){
        check(c>='0' && c<='5',"arm");order.push_back(c-'0');
    }
    std::mt19937 rng(strtoul(argv[3],nullptr,10));
    std::shuffle(order.begin(),order.end(),rng);
    for(U m:order){
        VerilatedRestore v;v.open(argv[2]);v>>s;v.close();
        s.mode=m==4 ? 1:m;s.eval();printf("M %u\n",m);run(false);
    }
}
