import java.io.*;
import java.math.BigInteger;
import java.nio.file.*;
import java.util.*;

/** Exact physical center search with vacancy charges, component area bounds and MRV branching. */
class ConservedCenter46 extends TraceCenter46 {
    BigInteger[] plus=new BigInteger[4],minus=new BigInteger[4];
    BigInteger left=ALL,right=ALL;
    List<Set<Long>> possible=new ArrayList<>();
    void init(){
        Arrays.fill(plus,BigInteger.ZERO);Arrays.fill(minus,BigInteger.ZERO);
        int[][] vectors={{1,0},{0,1},{-1,-1}};Set<Long> types=new HashSet<>();
        for(int y=0;y<W;y++){
            left=left.clearBit(W*y);right=right.clearBit(W*y+W-1);
            for(int x=0;x<W;x++){
                int a=1-2*(x%2),b=1-2*(y%2),i=x+W*y;
                int[] vals={a*vectors[y%3][0],a*vectors[y%3][1],b*vectors[x%3][0],b*vectors[x%3][1]};
                for(int j=0;j<4;j++){
                    if(vals[j]>0)plus[j]=plus[j].setBit(i);
                    if(vals[j]<0)minus[j]=minus[j].setBit(i);
                }
                types.add(code(vals[0],vals[1],vals[2],vals[3]));
            }
        }
        for(var per:through)for(var t:per)if(charge(t)!=0)throw new IllegalStateException("Invalid tile charge");
        possible.add(Set.of(0L));
        for(int h=1;h<=Math.min(allowance,10);h++){
            HashSet<Long> set=new HashSet<>();
            for(long u:possible.get(h-1))for(long v:types)set.add(u+v);
            possible.add(set);
        }
    }
    long code(int a,int b,int c,int d){return (long)a+((long)b<<10)+((long)c<<20)+((long)d<<30);}
    long charge(BigInteger z){
        int[] val=new int[4];
        for(int i=0;i<4;i++)val[i]=z.and(plus[i]).bitCount()-z.and(minus[i]).bitCount();
        return code(val[0],val[1],val[2],val[3]);
    }
    int minimum(BigInteger free,int cap){
        int n=free.bitCount()%5;if(n>cap)return cap+1;
        long c=charge(free);
        for(;n<=cap;n+=5)if(n>=possible.size()||possible.get(n).contains(c))return n;
        return cap+1;
    }
    BigInteger component(BigInteger free){
        BigInteger c=BigInteger.ZERO.setBit(free.getLowestSetBit()),prev;
        do{
            prev=c;c=c.or(c.and(left).shiftRight(1)).or(c.and(right).shiftLeft(1))
                 .or(c.shiftLeft(W)).or(c.shiftRight(W)).and(free);
        }while(!c.equals(prev));
        return c;
    }
    @Override boolean canFill(BigInteger free,int cap){
        nodes++;ticking();if(free.signum()==0)return true;
        if(minimum(free,cap)>cap)return false;
        Cache key=new Cache(free,cap);if(failed.contains(key))return false;
        if(failed.size()>450000)failed.clear();
        if(free.bitCount()<=90){
            BigInteger c=component(free);
            if(!c.equals(free)){
                BigInteger remaining=free.xor(c);int b=minimum(remaining,cap);
                for(int h=minimum(c,cap);h+b<=cap;h+=5)
                    if(canFill(c,h)&&canFill(remaining,cap-h))return true;
                failed.add(key);return false;
            }
        }
        int best=99,pivot=-1;
        for(BigInteger z=free;z.signum()!=0;z=z.clearBit(z.getLowestSetBit())){
            int i=z.getLowestSetBit(),n=0;
            for(BigInteger t:through[i])if(t.and(free).equals(t)&&++n>=best)break;
            if(n<best){best=n;pivot=i;if(n==0)break;}
        }
        if(best>0)for(BigInteger t:through[pivot])
            if(t.and(free).equals(t)&&canFill(free.xor(t),cap))return true;
        if(cap>0&&canFill(free.clearBit(pivot),cap-1))return true;
        failed.add(key);return false;
    }
    public static void main(String[] a)throws Exception{
        var g=new ConservedCenter46();g.load(Path.of(a[0]));g.init();
        g.deadline=System.nanoTime()+1000000000L*Integer.parseInt(a[1]);
        try{
            if(g.visit()){
                System.out.println(Arrays.toString(g.rows));
                for(End z:g.chosen)System.out.println(z.mask().toString(16)+" "+z.cost());
            }else System.out.println("EXHAUSTED");
        }catch(TimeLimit ex){System.out.println("INTERRUPTED");}
        System.err.println(g.cycles+" cycles "+g.nodes+" central calls");
    }
}
