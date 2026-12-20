#include <time.h>
int main(int argc,char **argv){
 if(argc!=13) return 2;
 tasks[0]=12;
 for(int i=1;i<=12;i++)tasks[i]=strtoul(argv[i],0,16);
 mode=0; inherited=0;
 for(int rep=0;rep<7;rep++){
   for(int i=0;i<100;i++)run();
   struct timespec a,b;
   clock_gettime(CLOCK_MONOTONIC,&a);
   for(int i=0;i<10000;i++)run();
   clock_gettime(CLOCK_MONOTONIC,&b);
   printf("%lld %u\n",1000000000LL*(b.tv_sec-a.tv_sec)+b.tv_nsec-a.tv_nsec,sink);
 }
 return 0;
}
