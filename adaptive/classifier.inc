 /* Prediction-only rival. Clear at most three ones. Decide whether a
    leaf matches the pruning criterion, skipping exact scores and answers. */
 for(U k=1;k<=tasks[0];k++){
   U t=tasks[k],expand=1;
   nx+=35;
   for(U i=0;i<35;i++){
     U x=bank[i]^t;
     x&=x-1; x&=x-1; x&=x-1;
     if(!x){expand=0; break;}
   }
   if(expand)na+=175;
 }
