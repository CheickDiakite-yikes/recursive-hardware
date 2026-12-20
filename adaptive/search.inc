 /* Optimize errors + 3 for using a MUX. A good enough leaf prunes
    the whole bank of decompositions, changing the dynamic profile. */
 for(U k=1;k<=tasks[0];k++){
   U t=tasks[k], best=33, sol=0, total[35];
   for(U i=0;i<35;i++){
     U a=bank[i],diff=a^t;
     U err=(hw&2)?PC(2,a,t):(hw&1)?PC(1,diff,0u):count(diff);
     total[i]=err; nx++;
     if(err<best){best=err; sol=(255u<<16)|i;}
   }
   if(best>3){
     U low[5],high[5],li[5],hi[5];
     for(U s=0;s<5;s++) low[s]=high[s]=33;
     for(U i=0;i<35;i++){
       U diff=bank[i]^t;
       for(U s=0;s<5;s++){
         U mask=var[s];
         U h=(hw&4)?PC(4,diff,mask):(hw&1)?PC(1,diff&mask,0u):count(diff&mask);
         na++;
         if(h<high[s]){ high[s]=h; hi[s]=i; }
         if(total[i]-h<low[s]){ low[s]=total[i]-h; li[s]=i; }
       }
     }
     for(U s=0;s<5;s++){
       U err=high[s]+low[s]+3;
       if(err<best){best=err;sol=(s<<16)|(hi[s]<<8)|li[s];}
     }
   }
   emit(3,(best<<24)|sol);
 }
