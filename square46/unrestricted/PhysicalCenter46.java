import java.io.*;
import java.math.BigInteger;
import java.nio.file.*;
import java.util.*;
/** Enumerate four-arm cycles and tile their full 12-square remainder with exact cell masks. */
class PhysicalCenter46 {
    record Row(int east,int south,BigInteger mask){}
    record End(BigInteger mask,int cost){}
    record Walk(int row,int state){}
    record Cache(BigInteger available,int holes){}
    static final int W=14;
    static final BigInteger ALL=BigInteger.ONE.shiftLeft(W*W).subtract(BigInteger.ONE);
    static final int[] LEFT={0,1,3,0},RIGHT={1,2,2,3};
    Row[][] corners=new Row[4][];
    Map<Integer,End[]>[] ends=new Map[4];
    Map<Long,Integer>[] links=new Map[4];
    List<Walk>[][] lists=new List[4][];
    List<BigInteger>[] through=new List[W*W];
    Set<Cache> failed=new HashSet<>();
    int[] rows=new int[4],states=new int[4];
    int allowance;
    long deadline,requests,nodes,cycles,found;
    DataOutputStream output;
    static BigInteger fromLong(long v){
        return v>=0?BigInteger.valueOf(v):BigInteger.valueOf(v&Long.MAX_VALUE).setBit(63);
    }
    static BigInteger readBits(DataInputStream f)throws IOException{
        BigInteger a=fromLong(f.readLong()),b=fromLong(f.readLong()),c=fromLong(f.readLong());
        return a.or(b.shiftLeft(64)).or(c.shiftLeft(128)).or(fromLong(f.readLong()).shiftLeft(192));
    }
    static long pair(int a,int b){return ((long)a<<32)|(b&0xffffffffL);}
    static int word(Row r,int e){return e%2==0?r.east:r.south;}
    static End unpackEnd(int packed,int edge){
        int remaining=packed&0x0fffffff;BigInteger cells=BigInteger.ZERO;
        while(remaining!=0){
            int k=Integer.numberOfTrailingZeros(remaining),i=k%14,j=k/14;remaining&=remaining-1;
            int x=switch(edge){case 0,2->i;case 1->13-j;default->j;};
            int y=switch(edge){case 1,3->i;case 0->j;default->13-j;};
            cells=cells.setBit(x+14*y);
        }
        return new End(cells,packed>>>28);
    }
    void load(Path file)throws IOException{
        try(var f=new DataInputStream(new BufferedInputStream(file.toString().equals("-")?System.in:Files.newInputStream(file)))){
            allowance=f.readInt();boolean compact=allowance==-4646;if(compact)allowance=f.readInt();
            for(int j=0;j<4;j++){
                int n=f.readInt();corners[j]=new Row[n];
                for(int k=0;k<n;k++)corners[j][k]=new Row(f.readInt(),f.readInt(),readBits(f));
            }
            for(int e=0;e<4;e++){
                ends[e]=new HashMap<>();links[e]=new HashMap<>();
                final int edge=e;Map<Integer,End> cache=new HashMap<>();
                int n=f.readInt();
                for(int i=0;i<n;i++){
                    int s=f.readInt(),k=f.readInt();End[] row=new End[k];
                    for(int j=0;j<k;j++)row[j]=compact?cache.computeIfAbsent(f.readInt(),z->unpackEnd(z,edge)):new End(readBits(f),f.readInt());
                    ends[e].put(s,row);
                }
                n=f.readInt();Map<Integer,List<int[]>> groups=new HashMap<>();
                for(int i=0;i<n;i++){
                    int x=f.readInt(),y=f.readInt(),s=f.readInt();
                    links[e].put(pair(x,y),s);
                    groups.computeIfAbsent(x,k->new ArrayList<>()).add(new int[]{y,s});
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
        for(int i=0;i<W*W;i++)through[i]=new ArrayList<>();
        for(int x=0;x<W-2;x++)for(int y=0;y<W-2;y++)for(int a=0;a<2;a++)for(int b=0;b<2;b++){
            BigInteger t=BigInteger.ZERO;
            for(int i=0;i<3;i++)t=t.setBit(x+2*a+W*(y+i)).setBit(x+i+W*(y+2*b));
            for(BigInteger z=t;z.signum()!=0;z=z.clearBit(z.getLowestSetBit()))through[z.getLowestSetBit()].add(t);
        }
    }
    static class TimeLimit extends RuntimeException{}
    void ticking(){if(((nodes+requests+cycles)&65535)==0&&System.nanoTime()>deadline)throw new TimeLimit();}
    boolean canFill(BigInteger free,int h){
        nodes++;ticking();
        if(free.signum()==0)return true;
        int need=free.bitCount()%5;if(need>h)return false;
        Cache key=new Cache(free,h);
        if(failed.contains(key))return false;
        int k=free.getLowestSetBit();
        for(BigInteger t:through[k])if(t.and(free).equals(t)&&canFill(free.xor(t),h))return true;
        if(h>0&&canFill(free.clearBit(k),h-1))return true;
        if(failed.size()>750000)failed.clear();failed.add(key);return false;
    }
    boolean border(int[] order,int index,BigInteger occupied,int h){
        requests++;ticking();
        if(index==4)return canFill(ALL.xor(occupied),h);
        int e=order[index];
        for(End end:ends[e].get(states[e]))
            if(end.cost<=h&&end.mask.and(occupied).signum()==0&&border(order,index+1,occupied.or(end.mask),h-end.cost))return true;
        return false;
    }
    boolean visit()throws IOException{
        for(int i=0;i<corners[0].length;i++)for(Walk n:lists[0][i])for(Walk w:lists[3][i])for(Walk s:lists[1][n.row]){
            Row a=corners[0][i],b=corners[1][n.row],c=corners[2][s.row],d=corners[3][w.row];
            Integer fourth=links[2].get(pair(d.east,c.east));if(fourth==null)continue;
            rows[0]=i;rows[1]=n.row;rows[2]=s.row;rows[3]=w.row;
            states[0]=n.state;states[1]=s.state;states[2]=fourth;states[3]=w.state;
            int[] order={0,1,2,3};
            for(int k=0;k<3;k++)for(int j=k+1;j<4;j++)if(ends[order[j]].get(states[order[j]]).length<ends[order[k]].get(states[order[k]]).length){
                int v=order[k];order[k]=order[j];order[j]=v;
            }
            cycles++;ticking();
            if(border(order,0,a.mask.or(b.mask).or(c.mask).or(d.mask),allowance)){
                found++;if(output==null)return true;
                for(int v:rows)output.writeInt(v);
            }
        }
        return false;
    }
    public static void main(String[] args)throws Exception{
        var g=new PhysicalCenter46();g.load(Path.of(args[0]));
        g.deadline=System.nanoTime()+1000000000L*Integer.parseInt(args[1]);
        if(args.length>2)g.output=new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(Path.of(args[2]))));
        try{if(g.visit())System.out.println("FOUND "+Arrays.toString(g.rows));else System.out.println("EXHAUSTED");}
        catch(TimeLimit t){System.out.println("INTERRUPTED");}
        if(g.output!=null)g.output.close();
        System.out.println("cycles "+g.cycles+" frontier nodes "+g.requests+" cover nodes "+g.nodes+" accepted "+g.found);
    }
}

