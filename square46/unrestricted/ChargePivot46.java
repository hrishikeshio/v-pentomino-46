import java.math.BigInteger;
import java.nio.file.*;
import java.util.*;

/** Test the area and four additive tile invariants before trying the last two arm ends. */
class ChargePivot46 extends PivotInverse46 {
    BigInteger[] positive=new BigInteger[4],negative=new BigInteger[4];
    List<Set<Long>> vacancies=new ArrayList<>();
    record Signature(long q,int area){}
    record Item(long q,int area,int cost){}
    record Query(int s0,int s1,long q,int area,int h){}
    Map<Integer,Item[]>[] summarized=new Map[]{new HashMap<>(),new HashMap<>()};
    Map<Query,Boolean> checked=new HashMap<>();
    long rejected,cornerRejected;
    long[][] cornerCharge;
    static final int[][] V={{1,0},{0,1},{-1,-1}};
    static long cell(int x,int y){
        int a=1-2*(x%2),b=1-2*(y%2);
        return (long)(a*V[y%3][0])+((long)(a*V[y%3][1])<<10)+((long)(b*V[x%3][0])<<20)+((long)(b*V[x%3][1])<<30);
    }
    static long cornerPoint(int j,int x,int y){return cell(j==1||j==2?45-x:x,j>=2?45-y:y);}
    void fullCorners(){
        cornerCharge=new long[4][];
        for(int j=0;j<4;j++){
            cornerCharge[j]=new long[corners[j].length];
            for(int i=0;i<corners[j].length;i++){
                Row r=corners[j][i];long sum=0;
                for(int u=r.east();u!=0;u&=u-1){int k=Integer.numberOfTrailingZeros(u);sum+=cornerPoint(j,16+k%2,k/2);}
                for(int u=r.south();u!=0;u&=u-1){int k=Integer.numberOfTrailingZeros(u);sum+=cornerPoint(j,k/2,16+k%2);}
                for(var m=r.mask();m.signum()!=0;m=m.clearBit(m.getLowestSetBit())){
                    int k=m.getLowestSetBit();sum+=cell(16+k%14,16+k/14);
                }
                cornerCharge[j][i]=sum;
            }
        }
    }
    @Override boolean border(int[] order,int index,BigInteger occupied,int h){
        if(index==0&&cornerCharge!=null&&allowance<vacancies.size()){
            long needed=0;for(int j=0;j<4;j++)needed-=cornerCharge[j][rows[cmap[j]]];
            boolean ok=false;for(int n=allowance%5;n<=allowance;n+=5)if(vacancies.get(n).contains(needed)){ok=true;break;}
            if(!ok){cornerRejected++;return false;}
        }
        return super.border(order,index,occupied,h);
    }
    long charge(BigInteger x){
        long s=0;
        for(int j=0;j<4;j++)s+=(long)(x.and(positive[j]).bitCount()-x.and(negative[j]).bitCount())<<(10*j);
        return s;
    }
    void setup(){
        int[][] v={{1,0},{0,1},{-1,-1}};
        Arrays.fill(positive,BigInteger.ZERO);Arrays.fill(negative,BigInteger.ZERO);
        for(int x=0;x<W;x++)for(int y=0;y<W;y++){
            int a=1-2*(x%2),b=1-2*(y%2),i=x+W*y;
            int[] z={a*v[y%3][0],a*v[y%3][1],b*v[x%3][0],b*v[x%3][1]};
            for(int j=0;j<4;j++)if(z[j]>0)positive[j]=positive[j].setBit(i);else if(z[j]<0)negative[j]=negative[j].setBit(i);
        }
        Set<Long> types=new HashSet<>();
        for(int i=0;i<196;i++){types.add(charge(BigInteger.ZERO.setBit(i)));for(var t:through[i])if(charge(t)!=0)throw new IllegalStateException();}
        vacancies.add(Set.of(0L));
        for(int n=1;n<=Math.min(8,allowance);n++){
            Set<Long> next=new HashSet<>();
            for(long a:vacancies.get(n-1))for(long b:types)next.add(a+b);
            vacancies.add(next);
        }
    }
    Item[] options(int e){
        return summarized[e-2].computeIfAbsent(states[e],s->{
            Map<Signature,Integer> costs=new HashMap<>();
            for(End z:ends[e].get(s)){
                var k=new Signature(charge(z.mask()),z.mask().bitCount()%5);
                costs.merge(k,z.cost(),Math::min);
            }
            return costs.entrySet().stream().map(r->new Item(r.getKey().q,r.getKey().area,r.getValue())).toArray(Item[]::new);
        });
    }
    boolean reachable(long q,int area,int h){
        Item[] x=options(2),y=options(3);
        if((long)x.length*y.length>50000)return true;
        for(Item a:x)if(a.cost<=h)for(Item b:y){
            int cap=h-a.cost-b.cost;if(cap<0)continue;
            long remainder=q-a.q-b.q;
            for(int n=Math.floorMod(area-a.area-b.area,5);n<=cap;n+=5)
                if(n>=vacancies.size()||vacancies.get(n).contains(remainder))return true;
        }return false;
    }
    @Override boolean finish(BigInteger free,int h){
        long q=charge(free);int a=free.bitCount()%5;
        Query key=new Query(states[2],states[3],q,a,h);
        if(checked.size()>200000)checked.clear();
        if(!checked.computeIfAbsent(key,k->reachable(q,a,h))){rejected++;return false;}
        return super.finish(free,h);
    }
    public static void main(String[] args)throws Exception{
        var g=new ChargePivot46();g.load(Path.of(args[0]));if(args.length>3&&args[3].equals("full"))g.fullCorners();
        g.orient(args.length>2&&!args[2].equals("auto")?Integer.parseInt(args[2]):g.choose());
        g.init();g.setup();g.deadline=System.nanoTime()+1000000000L*Integer.parseInt(args[1]);
        try{if(g.visit()){
            int[] original=new int[4];for(int i=0;i<4;i++)original[i]=g.rows[g.cmap[i]];
            System.out.println("FOUND "+Arrays.toString(original));
        }else System.out.println("EXHAUSTED");}
        catch(TimeLimit err){System.out.println("INTERRUPTED");}
        System.out.println("isometry "+g.symmetry+"; "+g.cycles+" cycles "+g.requests+" boundary calls "+g.nodes+" central covers "+g.hits+" cache hits "+g.real+" center joins "+g.rejected+" charge exclusions "+g.cornerRejected+" corner exclusions");
    }
}
