import java.io.*;
import java.math.BigInteger;
import java.nio.file.*;
import java.util.*;

/** Apply a square symmetry to all masks and relations before the two enumerated edges are chosen. */
class PivotInverse46 extends MemoInverse46 {
    int[] cmap,emap;int symmetry;
    int site(int i,int s){
        int x=i%W,y=i/W;
        if(s>=4)x=W-1-x;
        for(int t=0;t<(s&3);t++){int z=x;x=W-1-y;y=z;}
        return x+W*y;
    }
    int[] cMap(int s){
        int[] corners={0,W-1,W*W-1,W*(W-1)},out=new int[4];
        for(int i=0;i<4;i++)for(int j=0;j<4;j++)if(site(corners[i],s)==corners[j])out[i]=j;
        return out;
    }
    int[] eMap(int[] c){
        int[] em=new int[4];
        for(int i=0;i<4;i++)for(int j=0;j<4;j++){
            int a=c[LEFT[i]],b=c[RIGHT[i]];
            if((a==LEFT[j]&&b==RIGHT[j])||(a==RIGHT[j]&&b==LEFT[j]))em[i]=j;
        }return em;
    }
    int choose(){
        double[] size=new double[4];
        for(int i=0;i<4;i++){double total=0;for(int v:links[i].values())total+=ends[i].get(v).length;size[i]=total/Math.max(1,links[i].size());}
        int best=0;double least=Double.POSITIVE_INFINITY;
        for(int s=0;s<8;s++){
            int[] e=eMap(cMap(s));double[] z=new double[4];for(int i=0;i<4;i++)z[e[i]]=size[i];
            double score=(z[0]+0.01)*(z[1]+0.01)+z[0]*.015;
            if(score<least){least=score;best=s;}
        }return best;
    }
    static BigInteger change(BigInteger a,int[] dest){
        BigInteger b=BigInteger.ZERO;for(;a.signum()!=0;a=a.clearBit(a.getLowestSetBit()))b=b.setBit(dest[a.getLowestSetBit()]);
        return b;
    }
    void orient(int s){
        symmetry=s;cmap=cMap(s);emap=eMap(cmap);if(s==0)return;
        int[] dest=new int[W*W];for(int i=0;i<dest.length;i++)dest[i]=site(i,s);
        Row[][] oldCorners=corners;var oldLinks=links;var oldEnds=ends;
        corners=new Row[4][];links=new Map[4];ends=new Map[4];lists=new List[4][];
        Map<BigInteger,BigInteger> moved=new HashMap<>();
        for(int j=0;j<4;j++){
            corners[cmap[j]]=new Row[oldCorners[j].length];
            for(int i=0;i<oldCorners[j].length;i++){
                Row r=oldCorners[j][i];BigInteger movedMask=moved.computeIfAbsent(r.mask(),k->change(k,dest));
                corners[cmap[j]][i]=emap[0]%2==0?new Row(r.east(),r.south(),movedMask):new Row(r.south(),r.east(),movedMask);
            }
        }
        for(int old=0;old<4;old++){
            int e=emap[old];links[e]=new HashMap<>();ends[e]=new HashMap<>();
            boolean keep=cmap[LEFT[old]]==LEFT[e];Map<Integer,List<int[]>> groups=new HashMap<>();
            for(var r:oldLinks[old].entrySet()){
                long key=r.getKey();int u=(int)(key>>>32),v=(int)key,x=keep?u:v,y=keep?v:u;
                links[e].put(pair(x,y),r.getValue());
                groups.computeIfAbsent(x,k->new ArrayList<>()).add(new int[]{y,r.getValue()});
            }
            for(var r:oldEnds[old].entrySet()){
                End[] a=r.getValue(),b=new End[a.length];
                for(int i=0;i<a.length;i++){End z=a[i];b[i]=new End(moved.computeIfAbsent(z.mask(),k->change(k,dest)),z.cost());}
                ends[e].put(r.getKey(),b);
            }
            if(e==2)continue;
            Map<Integer,List<Integer>> right=new HashMap<>();Row[] rb=corners[RIGHT[e]];
            for(int i=0;i<rb.length;i++)right.computeIfAbsent(word(rb[i],e),k->new ArrayList<>()).add(i);
            Row[] lb=corners[LEFT[e]];lists[e]=new List[lb.length];
            for(int i=0;i<lb.length;i++){
                lists[e][i]=new ArrayList<>();
                for(int[] r:groups.getOrDefault(word(lb[i],e),List.of()))
                    for(int j:right.getOrDefault(r[0],List.of()))lists[e][i].add(new Walk(j,r[1]));
            }
        }
    }
    public static void main(String[] args)throws Exception{
        var g=new PivotInverse46();g.load(Path.of(args[0]));g.orient(args.length>2?Integer.parseInt(args[2]):g.choose());
        g.init();g.deadline=System.nanoTime()+1000000000L*Integer.parseInt(args[1]);
        try{if(g.visit()){
            int[] original=new int[4];for(int i=0;i<4;i++)original[i]=g.rows[g.cmap[i]];
            System.out.println("FOUND "+Arrays.toString(original));
        }else System.out.println("EXHAUSTED");}
        catch(TimeLimit err){System.out.println("INTERRUPTED");}
        System.out.println("isometry "+g.symmetry+"; "+g.cycles+" cycles "+g.requests+" boundary calls "+g.nodes+" central covers "+g.hits+" cache hits "+g.real+" center joins");
    }
}
