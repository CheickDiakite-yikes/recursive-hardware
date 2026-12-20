#include <time.h>
int main(void){
  if(fread((void*)task,4,12,stdin)!=12||task[0]<1||task[0]>16)return 3;
  mode=0;
  for(int rep=0;rep<9;rep++){
    for(int i=0;i<50;i++)run();
    struct timespec a,b;
    clock_gettime(CLOCK_MONOTONIC,&a);
    for(int i=0;i<1000;i++)run();
    clock_gettime(CLOCK_MONOTONIC,&b);
    printf("%lld %u\n",1000000000LL*(b.tv_sec-a.tv_sec)+b.tv_nsec-a.tv_nsec,sink);
  }
  return 0;
}
