import java.io.*;
import java.math.BigInteger;
import java.nio.file.*;
import java.util.*;

/** Join the last two width-14 strip frontiers to a central tiling. */
class Inverse46 extends PhysicalCenter46 {
    static final int SIDE=(1<<24)-1;
    int[] where=new int[196];
    BigInteger middle=BigInteger.ZERO;
    List<BigInteger> endPieces=new ArrayList<>();
    Map<Cache,Map<Long,Integer>> tails=new HashMap<>();
    @SuppressWarnings("unchecked") Map<Integer,Prices>[] tables=new Map[]{new HashMap<>(),new HashMap<>()};
    void init(){
        int[] count=new int[3];
        for(int i=0;i<196;i++){
            int x=i%14,y=i/14;
            if(y<12 && x>=2){where[i]=-1;middle=middle.setBit(i);}
            else{int k=x<2?(y>=12?2:1):0;where[i]=24*k+count[k]++;}
        }
        if(!Arrays.equals(count,new int[]{24,24,4}))throw new IllegalStateException();
        for(int i=0;i<196;i++)for(BigInteger p:through[i])
            if(p.getLowestSetBit()==i&&p.and(middle).signum()==0)endPieces.add(p);
    }
    long asMask(BigInteger cells){
        long out=0;
        while(cells.signum()!=0){int i=cells.getLowestSetBit();cells=cells.clearBit(i);if(where[i]>=0)out|=1L<<where[i];}
        return out;
    }
    class Prices {
        Map<Integer,int[]> exact=new HashMap<>(),possible=new HashMap<>();
        int lowest=99;
        Prices(End[] rows,int edge){
            for(End z:rows){long m=asMask(z.mask());int ex=(int)(m>>>(24*edge))&SIDE,ov=(int)(m>>>48);
                int[] r=exact.computeIfAbsent(ex,j->unknown());r[ov]=Math.min(r[ov],z.cost());lowest=Math.min(lowest,z.cost());}
        }
        int[] unknown(){int[] r=new int[16];Arrays.fill(r,99);return r;}
        void relax(int pattern,int eligible,int remaining,int used,int[] out){
            int[] exactRow=exact.get(pattern);
            if(exactRow!=null)for(int j=0;j<16;j++)out[j]=Math.min(out[j],exactRow[j]+used);
            if(remaining>0)while(eligible!=0){int bit=eligible&-eligible;eligible^=bit;relax(pattern^bit,eligible,remaining-1,used+1,out);}
        }
        int[] get(int pattern,int h){
            if(h==0)return exact.get(pattern);
            int key=pattern|(h<<24);
            return possible.computeIfAbsent(key,k->{int[] a=unknown();relax(pattern,pattern,h,0,a);return a;});
        }
    }
    Prices lookup(int e){return tables[e].computeIfAbsent(states[e+2],k->new Prices(ends[e+2].get(k),e));}
    boolean tailCheck(long mask){return true;}
    void tail(BigInteger free,int start,int used,Map<Long,Integer> out){
        out.merge(asMask(free),used,Math::min);
        for(int i=start;i<endPieces.size();i++){
            BigInteger p=endPieces.get(i);if(p.and(free).equals(p))tail(free.xor(p),i+1,used,out);
        }
    }
    void explore(BigInteger free,int left,int used,Map<Long,Integer> result){
        nodes++;ticking();
        int i=free.and(middle).getLowestSetBit();
        if(i<0){tail(free,0,used,result);return;}
        for(BigInteger p:through[i])if(p.and(free).equals(p))explore(free.xor(p),left,used,result);
        if(left>0)explore(free.clearBit(i),left-1,used+1,result);
    }
    boolean finish(BigInteger free,int h){
        Prices a=lookup(0),b=lookup(1);int min=a.lowest+b.lowest;
        if(h<min)return false;
        int budget=h-min;
        BigInteger deferred=corners[0][rows[0]].mask().or(corners[2][rows[2]].mask()).or(corners[3][rows[3]].mask());
        // These three two-by-two corner masks are entirely in the bottom/left tails.
        // Allow their cells during middle enumeration, then require them in the residual.
        deferred=deferred.andNot(middle);
        long reserved=asMask(deferred);
        free=free.or(deferred);
        Cache k=new Cache(free,budget);Map<Long,Integer> sets=tails.get(k);
        if(sets==null){
            sets=new HashMap<>();explore(free,budget,0,sets);
            if(tails.size()>60000)tails.clear();tails.put(k,sets);
        }
        for(var it:sets.entrySet()){
            long m=it.getKey();if((m&reserved)!=reserved)continue;m^=reserved;if(!tailCheck(m))continue;
            int rem=h-it.getValue(),ov=(int)(m>>>48);
            int[] x=a.get((int)m&SIDE,rem),y=b.get((int)(m>>>24)&SIDE,rem);
            if(x==null||y==null)continue;
            for(int i=ov;;i=(i-1)&ov){
                if(x[i]<=rem){int mask=ov^i,slack=rem-x[i];for(int j=mask;;j=(j-1)&mask){
                    if(y[j]+Integer.bitCount(mask^j)<=slack)return true;if(j==0)break;
                }}
                if(i==0)break;
            }
        }
        return false;
    }
    @Override boolean border(int[] order,int index,BigInteger occupied,int h){
        requests++;ticking();
        if(index==2)return finish(ALL.xor(occupied),h);
        for(End e:ends[index].get(states[index]))
            if(e.cost()<=h&&e.mask().and(occupied).signum()==0&&border(order,index+1,occupied.or(e.mask()),h-e.cost()))return true;
        return false;
    }
    public static void main(String[] args)throws Exception{
        var g=new Inverse46();g.load(Path.of(args[0]));g.init();g.deadline=System.nanoTime()+1000000000L*Integer.parseInt(args[1]);
        if(args.length>2)g.output=new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(Path.of(args[2]))));
        try{System.out.println(g.visit()?"FOUND "+Arrays.toString(g.rows):"EXHAUSTED");}
        catch(TimeLimit err){System.out.println("INTERRUPTED");}
        finally{if(g.output!=null)g.output.close();}
        System.out.println(g.cycles+" cycles "+g.requests+" boundary calls "+g.nodes+" central covers "+g.found+" feasible tuples");
    }
}
