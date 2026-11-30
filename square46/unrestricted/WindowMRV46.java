/** Count legal tiles through any cell from its 5 by 5 neighbourhood. */
class WindowMRV46 extends FourWord46 {
    static final byte[] counts=new byte[1<<24];
    static {
        for(int x=-2;x<=0;x++)for(int y=-2;y<=0;y++)for(int a=0;a<2;a++)for(int b=0;b<2;b++){
            int mask=0;boolean center=false;
            for(int i=0;i<3;i++)for(int j=0;j<3;j++)if(i==2*a||j==2*b){
                int k=x+i+2+5*(y+j+2);
                if(k==12)center=true;else mask|=1<<(k<12?k:k-1);
            }
            if(center)counts[mask]++;
        }
        for(int bit=1;bit<counts.length;bit<<=1)
            for(int k=0;k<counts.length;k+=2*bit)
                for(int j=k;j<k+bit;j++)counts[j+bit]+=counts[j];
        if(counts[counts.length-1]!=20)throw new IllegalStateException();
    }
    int span=Integer.getInteger("scan",48);
    long word(long a,long b,long c,long d,int i){return switch(i){case 0->a;case 1->b;case 2->c;case 3->d;default->0;};}
    int row(long a,long b,long c,long d,int y){
        if(y<0||y>=14)return 0;
        int shift=14*y,offset=shift&63,word=shift>>>6;
        long v=word(a,b,c,d,word)>>>offset;
        if(offset>50)v|=word(a,b,c,d,word+1)<<(64-offset);
        return ((int)v&16383)<<2;
    }
    @Override int chooseCell(long a,long b,long c,long d,int first,int left){
        int stop=Math.min(196,first+span),firstRow=first/14,end=(stop-1)/14;
        int u=row(a,b,c,d,firstRow-2),v=row(a,b,c,d,firstRow-1),w=row(a,b,c,d,firstRow),z=row(a,b,c,d,firstRow+1);
        int best=25,chosen=first,zeros=0;
        for(int y=firstRow;y<=end;y++){
            int q=row(a,b,c,d,y+2);
            // The inverse solver's intrinsic cells are x >= 2 and y < 12.
            int act=(w>>>2)&0x3ffc;
            if(y>=12)break;
            if(y==firstRow)act&=-1<<(first%14);
            if(y==end)act&=(1<<((stop-1)%14+1))-1;
            while(act!=0){
                int x=Integer.numberOfTrailingZeros(act);act&=act-1;
                int center=(w>>>x)&31;
                int key=((u>>>x)&31)|(((v>>>x)&31)<<5)|(((center&3)|((center>>>1)&12))<<10)|(((z>>>x)&31)<<14)|(((q>>>x)&31)<<19);
                int n=counts[key];
                if(n==0&&++zeros>left)return -1;
                if(n<best){best=n;chosen=14*y+x;}
            }
            u=v;v=w;w=z;z=q;
        }
        return chosen;
    }
    @Override void setupWords(){
        super.setupWords();
        for(int i=0;i<196;i++)if(middle.testBit(i)!=(i%14>=2&&i/14<12))throw new IllegalStateException("unexpected central scan geometry");
    }
    public static void main(String[] args)throws Exception{run(new WindowMRV46(),args);}
}
