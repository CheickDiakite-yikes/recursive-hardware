// One timed run with optional real checkpoint interventions. All sampling
// and logging happens outside the guest. Inputs are protected by phase.
#include "Vsystem.h"
#include "verilated_save.h"
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <stdexcept>
#include <string>
#include <vector>
#include <random>
using U=uint32_t;
static void need(bool ok,const char* why){if(!ok)throw std::runtime_error(why);}

int main(int argc,char**argv){
    need(argc==7,"usage: image output-directory variant cycles seed interventions");
    Vsystem s;
    auto tick=[&](){s.eval();s.clk=1;s.eval();s.clk=0;s.eval();};
    std::string root=std::string(argv[2])+"/";
    U variant=atoi(argv[3]),limit=atoi(argv[4]);
    std::mt19937 rng(strtoul(argv[5],nullptr,10));
    bool forks=atoi(argv[6]);
    need(variant<12&&limit>0&&limit<200000000,"invalid params");
    FILE* in=fopen(argv[1],"rb");need(in,"missing image");
    s.clk=0;s.resetn=0;s.load=1;s.mode=0;
    for(U i=0;i<8192;i++){
        U w;need(fread(&w,4,1,in)==1,"short input");
        if(i==0x67fc/4)w=variant;
        s.index=i;s.data=w;tick();
    }
    need(fgetc(in)==EOF,"long input");fclose(in);
    s.load=0;tick();s.resetn=1;
    U ticks=0;
    while(s.event_id!=1){
        need(++ticks<10000&&!s.trap,"boot");
        need(!s.bus||s.addr_trace<0x6800||s.addr_trace>=0x7800,"early input read");
        tick();
    }
    tick();
    printf("B %u %u %u\n",variant,ticks+1,s.cycles);
    U used=8193+ticks+1;
    for(U g=0;g<4;g++){
        auto store=[&](const std::string &name){
            VerilatedSave v;v.open(name);v<<s;v.close();
        };
        auto restore=[&](const std::string &name){
            VerilatedRestore v;v.open(name);v>>s;v.close();s.eval();
        };
        std::string pre=root+"pre"+std::to_string(g),next=root+"next"+std::to_string(g);
        U all=(1u<<g)-1,charge=0,status=99;
        std::vector<U> modes={all};
        if(forks){
            store(pre);
            for(U m=0;m<all;m++)modes.push_back(m);
            std::shuffle(modes.begin(),modes.end(),rng);
        }
        for(U m:modes){
            if(forks)restore(pre);
            s.mode=m;s.eval();
            std::string log=root+"g"+std::to_string(g)+"m"+std::to_string(m)+".bin";
            FILE *f=fopen(log.c_str(),"wb");need(f,"open trace");
            U start=s.cycles,count=0,custom=0,accepted=0,retired=0,loads=0,stores=0,fetches=0;
            U a=0,b=0,z=0,issue=0,op=0,phase=0,verdict=99;
            printf("G %u %u %u\n",g,m,start);
            while(used+count<limit){
                need(!s.trap&&s.cycles==start+count&&!s.pending,"trap/counter/PCPI stall");
                if(s.bus){
                    U addr=s.addr_trace;
                    if(s.fetch){need(addr<0x67fc,"fetch out of code");fetches++;}
                    else if(s.store)stores++;
                    else loads++;
                    if(addr>=0x6800&&addr<0x7800){
                        need(!s.store&&((addr-0x6800)>>10)==g,"hidden job access");
                        U off=(addr-0x6800)&1023;
                        need(phase>0,"before search");
                        if(off>=384&&off<400)need(phase==2,"protected test");
                        if(off>=400)need(phase==4,"service leak");
                    }
                    if(!s.fetch&&!s.store&&addr>=0x10000)need(addr==0x10000&&phase==0,"mode read");
                    need(addr<=0x1001c&&!(addr>=0x8000&&addr<0x10000),"RAM alias");
                }
                if(s.accepted){
                    need(accepted==custom,"double accept");
                    a=s.pa;b=s.pb;z=s.pz;op=s.pi;issue=count;accepted++;
                    need((op&0x707f)==43&&(op>>25)<6,"decode");
                }
                if(s.rv){
                    need(s.pc<0x67fc&&!(s.pc&3),"pc");retired++;
                    if((s.insn&127)==43){
                        custom++;
                        need(custom==accepted&&s.insn==op&&s.a==a&&s.b==b&&s.dest&&
                             s.dest==((op>>7)&31)&&s.rd==z&&issue<count,"retirement");
                        U row[]={issue,count,s.pc,op,a,b,z};
                        need(fwrite(row,4,7,f)==7,"transaction");
                    }
                }
                U e=s.event_id,v=s.payload;
                if(e){
                    need(e==3||e==4||e==1||e==7,"marker");
                    if(e==3){
                        if(phase==0)need(v==0xa0+g,"open");
                        if(phase==1)need(v>>28==11,"emit");
                        if(phase==2)need(v==0xc0+g,"accepted");
                        if(phase==3)need(v==0xd0+g,"installed");
                        if(phase==4)need(v==0xe0+g,"served");
                        phase++;
                    }
                    printf("E %u %u %u %u %u\n",e,v,count,retired,custom);
                }
                tick();count++;
                if(e==1||e==7){
                    need(custom==accepted,"incomplete");
                    if(e==1)need(phase==5&&v==g+1,"early continuation");
                    if(e==7&&!v)need(g==3&&phase==5,"early finish");
                    verdict=e==7?v:0;
                    break;
                }
            }
            need(!fclose(f),"log close");
            printf("M %u %u %u %u %u %u %u %u\n",count,s.cycles,retired,custom,loads,stores,fetches,verdict);
            if(m==all){
                charge=count;status=verdict;
                if(forks&&g<3&&!status)store(next);
            }
        }
        used+=charge;
        if(status){printf("Z %u %u\n",status,used);return 0;}
        if(forks&&g<3)restore(next);
    }
    printf("Z 0 %u\n",used);
}
