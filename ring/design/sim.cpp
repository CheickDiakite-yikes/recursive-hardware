// Non-timed host monitor. Timings come from the core and an independent edge count.
#include "Vsystem.h"
#include "verilated_save.h"
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <stdexcept>
static void need(bool ok, const char *msg) { if(!ok) throw std::runtime_error(msg); }
static uint32_t reference(unsigned id, uint32_t x, uint32_t y) {
    for(unsigned j=0;j<32;j++){
        unsigned lo=j&~7u;
        unsigned l=lo+((j+7)&7),r=lo+((j+1)&7);
        unsigned index=4*((x>>l)&1)+2*((x>>j)&1)+((x>>r)&1);
        y^=((id>>index)&1u)<<j;
    }
    return y;
}
int main(int argc,char **argv){
    // checkpoint, mode (-1 for save), deadline, RAM image or transaction log
    need(argc==5,"usage");
    Vsystem s;
    auto tick=[&](){s.eval();s.clk=1;s.eval();s.clk=0;s.eval();};
    int mode=atoi(argv[2]);unsigned B=strtoul(argv[3],nullptr,10);
    if(mode==-1){
        FILE* f=fopen(argv[4],"rb");need(f,"no image");
        s.clk=0;s.resetn=0;s.mode=0;s.load=1;
        for(unsigned i=0;i<8192;i++){
            uint32_t w;need(fread(&w,4,1,f)==1,"image too short");
            s.index=i;s.data=w;tick();
        }
        need(fgetc(f)==EOF,"image too long");
        fclose(f);s.load=0;tick();s.resetn=1;
        for(int i=0;i<20000;i++){
            need(!s.trap,"boot trap");
            bool marker=s.event_id==1;tick();
            if(marker){
                VerilatedSave out;out.open(argv[1]);out<<s;out.close();
                printf("S %u\n",s.cycles);return 0;
            }
        }
        return 2;
    }
    need(mode>=0 && mode<=3 && B>0 && B<200000000,"invalid settings");
    FILE *ops=fopen(argv[4],"wb");need(ops,"transaction file");
    VerilatedRestore in;in.open(argv[1]);in>>s;in.close();
    s.mode=mode;s.eval();
    unsigned ret=0,acc=0,custom=0,reads=0,writes=0,fetch=0,waits=0,start=0,edge=0,n=0;
    bool timed=false;
    uint32_t a=0,b=0,z=0,op=0,issue=0;
    for(unsigned t=0;t<B+20000;t++){
        need(!s.trap,"CPU trap");
        unsigned e=s.event_id,v=s.payload;
        if(e==2){need(!timed,"repeated start");timed=true;start=s.cycles;edge=t;}
        if(timed){
            unsigned c=t-edge;
            need(s.cycles==start+c,"bad clock");
            if(s.bus){if(s.fetch)fetch++;else if(s.store)writes++;else reads++;}
            if(s.pending)waits++;
            if(s.accepted){
                need(mode && acc==custom,"dead mode or repeated write");
                acc++;a=s.pa;b=s.pb;z=s.pz;op=s.pi;issue=c;
                need((op&0x607f)==0x2b,"bad decode");
            }
            if(s.rv){
                ret++;
                if((s.insn&127)==0x2b){
                    custom++;
                    unsigned id=(op>>25)|((op>>5)&128);
                    need(custom==acc && s.insn==op && s.a==a && s.b==b &&
                         s.dest==((op>>7)&31) && s.dest && s.rd==z && issue<c,"bad retirement");
                    need(reference(id,a,b)==z,"wrong update");
                    uint32_t row[]={issue,c,s.pc,op,a,b,z};
                    need(fwrite(row,4,7,ops)==7,"log failure");
                }
            }
            if(e){
                need(e==2||e==3||e==7,"unknown event");
                if(e==3)n++;
                printf("E %u %u %u %u %u\n",e,v,c,ret,custom);
            }
            if(e==7||c==B){
                if(e==7)need(n==256 && acc==custom,"incomplete");
                need(!waits,"unhandled stall");
                need(!fclose(ops),"log write");
                printf("M %u %u %u %u %u %u %u %u %u %u\n",c,start,s.cycles,ret,acc,custom,reads,writes,fetch,waits);
                return 0;
            }
        }
        tick();
    }
    return 3;
}
