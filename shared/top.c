// Six distinct aggregated pair types. Three best, retain input order on ties.
typedef unsigned U;
int main(void) {
    volatile U *io=(volatile U *)0x10000;
    const U *words=(const U *)0x3010,*w=(const U *)0x5000;
    U n=*(const volatile U *)0x3000;
    if(n<3 || n>15){io[7]=~0u;for(;;){}}
    U a=0,b=0,c=0,i=0,j=0,k=0;
    for(U t=0;t<n;t++){
        if(!(words[t]>>31)){io[7]=~0u;for(;;){}}
        U d=w[t];
        if(d>a){c=b;k=j;b=a;j=i;a=d;i=t;}
        else if(d>b){c=b;k=j;b=d;j=t;}
        else if(d>c){c=d;k=t;}
    }
    // Emit the same ordering as enumeration over ascending input IDs.
    U u;
    if(i>j){u=i;i=j;j=u;}
    if(j>k){u=j;j=k;k=u;}
    if(i>j){u=i;i=j;j=u;}
    io[3]=words[i]&0xfffff;io[4]=w[i];
    io[3]=words[j]&0xfffff;io[4]=w[j];
    io[3]=words[k]&0xfffff;io[4]=w[k];
    io[7]=a+b+c;
    for(;;){}
}
