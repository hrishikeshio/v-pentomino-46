import java.io.*;
import java.math.BigInteger;
import java.nio.file.*;
import java.util.*;

/** Enumerate half-turn paired corners, strip ends, and orbits of central tiles. */
class HalfTurn46 extends ConservedCenter46 {
    Map<BigInteger,BigInteger> reversed=new HashMap<>();
    List<BigInteger>[] dominoes=new List[196];
    Map<Integer,Map<BigInteger,Integer>>[] endCost=new Map[4];
    BigInteger rot(BigInteger z){
        BigInteger cached=reversed.get(z);
        if(cached!=null)return cached;
        BigInteger v=BigInteger.ZERO;
        for(BigInteger a=z;a.signum()!=0;a=a.clearBit(a.getLowestSetBit()))v=v.setBit(195-a.getLowestSetBit());
        if(reversed.size()>200000)reversed.clear();reversed.put(z,v);return v;
    }
    void initialize(){
        init();for(int i=0;i<196;i++){
            dominoes[i]=new ArrayList<>();
            for(BigInteger t:through[i]){BigInteger m=rot(t);if(m.and(t).signum()==0)dominoes[i].add(t.or(m));}
        }
        for(int i=0;i<4;i++){
            endCost[i]=new HashMap<>();
            for(var r:ends[i].entrySet()){
                var prices=new HashMap<BigInteger,Integer>();
                for(End e:r.getValue())prices.merge(e.mask(),e.cost(),Math::min);
                endCost[i].put(r.getKey(),prices);
            }
        }
    }
    boolean tilePairs(BigInteger free,int h){
        nodes++;ticking();
        if(free.signum()==0)return true;
        if(free.bitCount()%10>h||minimum(free,h)>h)return false;
        Cache k=new Cache(free,h);if(failed.contains(k))return false;
        int best=99,pivot=-1;
        for(BigInteger a=free;a.signum()!=0;a=a.clearBit(a.getLowestSetBit())){
            int i=a.getLowestSetBit();if(i>=98)break;
            int count=0;
            for(var t:dominoes[i])if(t.and(free).equals(t)&&++count>=best)break;
            if(count<best){best=count;pivot=i;if(count==0)break;}
        }
        if(pivot<0)throw new IllegalStateException("Nonsymmetric residue");
        for(var t:dominoes[pivot])if(t.and(free).equals(t)&&tilePairs(free.xor(t),h))return true;
        if(h>=2&&tilePairs(free.clearBit(pivot).clearBit(195-pivot),h-2))return true;
        if(failed.size()>300000)failed.clear();failed.add(k);return false;
    }
    int[] opposite(int j){
        Map<Row,Integer> index=new HashMap<>();for(int i=0;i<corners[j+2].length;i++)index.put(corners[j+2][i],i);
        int[] out=new int[corners[j].length];for(int i=0;i<out.length;i++){
            Row r=corners[j][i];out[i]=index.getOrDefault(new Row(r.east(),r.south(),rot(r.mask())),-1);
        }return out;
    }
    record Pair(End a,End b,BigInteger taken,int charge){}
    record Key(int edge,int a,int b){}
    Map<Key,List<Pair>> pairs=new HashMap<>();
    List<Pair> pairs(int e){
        return pairs.computeIfAbsent(new Key(e,states[e],states[e+2]),k->{
            List<Pair> out=new ArrayList<>();
            for(End a:ends[e].get(states[e])){
                BigInteger image=rot(a.mask());Integer price=endCost[e+2].get(states[e+2]).get(image);
                if(price!=null&&image.and(a.mask()).signum()==0)
                    out.add(new Pair(a,new End(image,price),a.mask().or(image),a.cost()+price));
            }
            return out;
        });
    }
    boolean search()throws IOException{
        int[] c=opposite(0),d=opposite(1);
        for(int i=0;i<c.length;i++)if(c[i]>=0){
            positions:for(Walk w:lists[0][i]){
                int j=w.row();if(d[j]<0)continue;
                Row A=corners[0][i],B=corners[1][j],C=corners[2][c[i]],D=corners[3][d[j]];
                Integer s=links[1].get(pair(B.south(),C.south()));
                Integer t=links[2].get(pair(D.east(),C.east()));
                Integer u=links[3].get(pair(A.south(),D.south()));
                if(s==null||t==null||u==null)continue;
                cycles++;ticking();states[0]=w.state();states[1]=s;states[2]=t;states[3]=u;
                BigInteger taken=A.mask().or(B.mask()).or(C.mask()).or(D.mask());
                for(Pair x:pairs(0))if(x.charge<=allowance&&taken.and(x.taken).signum()==0){
                    var occ=taken.or(x.taken);
                    for(Pair y:pairs(1)){
                        requests++;ticking();
                        if(x.charge+y.charge<=allowance&&occ.and(y.taken).signum()==0&&
                            tilePairs(ALL.xor(occ.or(y.taken)),allowance-x.charge-y.charge)){
                            rows=new int[]{i,j,c[i],d[j]};chosen=new End[]{x.a,y.a,x.b,y.b};
                            if(output==null)return true;
                            for(int v:rows)output.writeInt(v);
                            found++;continue positions;
                        }
                    }
                }
            }
        }return false;
    }
    public static void main(String[] argv)throws Exception{
        var g=new HalfTurn46();g.load(Path.of(argv[0]));g.initialize();g.deadline=System.nanoTime()+1000000000L*Integer.parseInt(argv[1]);
        if(argv.length>2)g.output=new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(Path.of(argv[2]))));
        try{if(g.search()){
            System.out.println(Arrays.toString(g.rows));for(End z:g.chosen)System.out.println(z.mask().toString(16)+" "+z.cost());
        }else System.out.println("EXHAUSTED");}
        catch(TimeLimit e){System.out.println("INTERRUPTED");}
        finally{if(g.output!=null)g.output.close();}
        System.err.println(g.cycles+" pairs of corners "+g.requests+" pairs of ends "+g.nodes+" central calls "+g.found+" retained");
    }
}
