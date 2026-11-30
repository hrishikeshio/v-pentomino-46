import java.math.BigInteger;
import java.nio.file.*;
import java.util.*;

/** Four exact 64-bit words represent the 196 cells in the layered center recurrence. */
class FourWord46 extends ChargePivot46 {
    record Bits(long a,long b,long c,long d){}
    record Suffix(long a,long b,long c,long d,int left){}
    static final int[] CUT={5,9};
    Bits interior,tailsMask;
    Bits[] pref=new Bits[2],pieces;
    Bits[][] local=new Bits[196][];
    long[] endMasks;
    Map<Suffix,Map<Long,Integer>>[] saved=new Map[]{new HashMap<>(),new HashMap<>()};
    int[] savedSizes=new int[2];
    Seen[] visited={new Seen(),new Seen(),new Seen()};
    long merges,duplicates;
    static Bits bits(BigInteger x){
        return new Bits(x.longValue(),x.shiftRight(64).longValue(),x.shiftRight(128).longValue(),x.shiftRight(192).longValue());
    }
    static class Seen{
        static final int N=1<<17;
        long[] a=new long[N],b=new long[N],c=new long[N],d=new long[N];
        int[] stamp=new int[N];int epoch=16,size;
        void clear(){epoch+=16;size=0;if(epoch==0){Arrays.fill(stamp,0);epoch=16;}}
        boolean contained(long x,long y,long z,long u,int left){
            if(size>80000)clear();
            long h=x*0x9e3779b97f4a7c15L+Long.rotateLeft(y,17)+Long.rotateLeft(z,37)+u*0xc2b2ae3d27d4eb4fL;
            h=(h^(h>>>32))*0x9e3779b97f4a7c15L;int i=(int)(h^(h>>>29))&(N-1);
            while((stamp[i]&~15)==epoch){
                if(a[i]==x&&b[i]==y&&c[i]==z&&d[i]==u){
                    if((stamp[i]&15)>=left)return true;
                    stamp[i]=epoch|left;return false;
                }
                i=(i+1)&(N-1);
            }
            a[i]=x;b[i]=y;c[i]=z;d[i]=u;stamp[i]=epoch|left;size++;return false;
        }
    }
    void setupWords(){
        interior=bits(middle);tailsMask=bits(ALL.xor(middle));
        for(int i=0;i<196;i++)local[i]=through[i].stream().map(FourWord46::bits).toArray(Bits[]::new);
        endMasks=new long[endPieces.size()];
        for(int k=0;k<endMasks.length;k++)endMasks[k]=asMask(endPieces.get(k));
        for(int j=0;j<2;j++){
            BigInteger m=BigInteger.ONE.shiftLeft((CUT[j]-2)*W).subtract(BigInteger.ONE);
            pref[j]=bits(m);for(var t:endPieces)if(t.and(m).signum()!=0)throw new IllegalStateException();
        }
    }
    long convert(long a,long b,long c,long d){
        long v=0;
        for(long x=a&tailsMask.a;x!=0;x&=x-1)v|=1L<<where[Long.numberOfTrailingZeros(x)];
        for(long x=b&tailsMask.b;x!=0;x&=x-1)v|=1L<<where[64+Long.numberOfTrailingZeros(x)];
        for(long x=c&tailsMask.c;x!=0;x&=x-1)v|=1L<<where[128+Long.numberOfTrailingZeros(x)];
        for(long x=d&tailsMask.d;x!=0;x&=x-1)v|=1L<<where[192+Long.numberOfTrailingZeros(x)];
        return v;
    }
    void tailWords(long m,int start,int used,Map<Long,Integer> out){
        out.merge(m,used,Math::min);
        for(int k=start;k<endMasks.length;k++){long t=endMasks[k];if((m&t)==t)tailWords(m^t,k+1,used,out);}
    }
    @Override void explore(BigInteger free,int left,int used,Map<Long,Integer> out){
        if(left>=16)throw new IllegalStateException("Four-word cache supports at most fifteen vacancies");
        Bits r=bits(free);visited[0].clear();walk(r.a,r.b,r.c,r.d,left,used,out,0);
    }
    int chooseCell(long a,long b,long c,long d,int first,int left){return first;}
    void walk(long a,long b,long c,long d,int left,int used,Map<Long,Integer> out,int stage){
        nodes++;ticking();int k;
        if((a&interior.a)!=0)k=Long.numberOfTrailingZeros(a&interior.a);
        else if((b&interior.b)!=0)k=64+Long.numberOfTrailingZeros(b&interior.b);
        else if((c&interior.c)!=0)k=128+Long.numberOfTrailingZeros(c&interior.c);
        else if((d&interior.d)!=0)k=192+Long.numberOfTrailingZeros(d&interior.d);
        else{tailWords(convert(a,b,c,d),0,used,out);return;}
        if(visited[stage].contained(a,b,c,d,left)){duplicates++;return;}
        if(stage<2&&k>=W*CUT[stage]){
            Bits q=pref[stage];long ax=a&~q.a,bx=b&~q.b,cx=c&~q.c,dx=d&~q.d;
            var key=new Suffix(ax,bx,cx,dx,left);var map=saved[stage].get(key);
            if(map==null){
                map=new HashMap<>();visited[stage+1].clear();walk(ax,bx,cx,dx,left,0,map,stage+1);
                if(map.size()<25000){
                    if(savedSizes[stage]+map.size()>250000||saved[stage].size()>65000){saved[stage].clear();savedSizes[stage]=0;}
                    saved[stage].put(key,map);savedSizes[stage]+=map.size();
                }
            }else merges++;
            long fixed=convert(a^ax,b^bx,c^cx,d^dx);
            for(var t:map.entrySet())out.merge(fixed|t.getKey(),used+t.getValue(),Math::min);
            return;
        }
        k=chooseCell(a,b,c,d,k,left);if(k<0)return;
        for(Bits t:local[k])if(((t.a&~a)|(t.b&~b)|(t.c&~c)|(t.d&~d))==0)
            walk(a^t.a,b^t.b,c^t.c,d^t.d,left,used,out,stage);
        if(left>0){
            long bit=1L<<k;
            switch(k>>>6){case 0->a^=bit;case 1->b^=bit;case 2->c^=bit;case 3->d^=bit;}
            walk(a,b,c,d,left-1,used+1,out,stage);
        }
    }
    public static void main(String[] args)throws Exception{
        run(new FourWord46(),args);
    }
    static void run(FourWord46 g,String[] args)throws Exception{
        g.load(Path.of(args[0]));if(args.length>3&&args[3].equals("full"))g.fullCorners();
        g.orient(args.length>2&&!args[2].equals("auto")?Integer.parseInt(args[2]):g.choose());
        g.init();g.setup();g.setupWords();g.deadline=System.nanoTime()+1000000000L*Integer.parseInt(args[1]);
        try{if(g.visit()){
            int[] original=new int[4];for(int i=0;i<4;i++)original[i]=g.rows[g.cmap[i]];
            System.out.println("FOUND "+Arrays.toString(original));
        }else System.out.println("EXHAUSTED");}
        catch(TimeLimit err){System.out.println("INTERRUPTED");}
        System.out.println("isometry "+g.symmetry+"; "+g.cycles+" cycles "+g.nodes+" central calls "+g.rejected+" charge exclusions "+g.cornerRejected+" corner exclusions "+g.merges+" suffix hits "+g.duplicates+" repeated partial tilings");
    }
}
