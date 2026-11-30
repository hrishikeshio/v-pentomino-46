import java.io.*;
import java.nio.file.*;
import java.util.*;
/** Synchronized products of the physical visible strip and the unknown corner's crossing grammar. */
class GrammarFrontier46 extends FrontierJoin46 {
    int[][] grammar;int[] ends;int gd;
    boolean left;Map<Integer,int[]>[][] unused;
    GrammarFrontier46(int q,boolean l)throws Exception{
        super(q);left=l;
        try(var f=new DataInputStream(new BufferedInputStream(Files.newInputStream(Path.of("side-grammar.bin"))))){
            int n=f.readInt();gd=f.readInt();grammar=new int[n][4];ends=new int[n];
            for(int i=0;i<n;i++){ends[i]=f.readInt();for(int j=0;j<4;j++)grammar[i][j]=f.readInt();}
        }
    }
    long[] evolve(long[] prev,int k){
        long[] temp=new long[4*prev.length];int n=0;
        for(long t:prev){int g=(int)(t&1023),s=(int)(t>>>10);
            for(int w=0;w<4;w++){
                int gs=grammar[g][w];if(gs==gd)continue;
                int ss=step(s,left?k+(w<<2):w+(k<<2));if(ss!=dead)temp[n++]=((long)ss<<10)|gs;
            }
        }
        Arrays.sort(temp,0,n);int j=0;
        for(int i=0;i<n;i++)if(i==0||temp[i-1]!=temp[i])temp[j++]=temp[i];
        return Arrays.copyOf(temp,j);
    }
    DataOutputStream output;int[] words;TreeSet<Integer> visible=new TreeSet<>();long walks;
    static int reverse(int x){return Integer.reverse(x & 0x55555555)<<1 | Integer.reverse(x & 0xaaaaaaaa)>>>1;}
    void walk(int depth,int lo,int hi,long[] prev)throws Exception{
        if(prev.length==0)return;walks++;
        if(depth==16){
            HashMap<Integer,Integer> mask=new HashMap<>();
            for(long t:prev)mask.merge((int)(t>>>10),ends[(int)(t&1023)],(x,y)->x|y);
            output.writeInt(words[lo]);output.writeInt(mask.size());
            for(var e:mask.entrySet()){output.writeInt(e.getKey());output.writeInt(e.getValue());visible.add(e.getKey());}
            return;
        }
        int z=lo;while(z<hi){int k=(words[z]>>>(2*depth))&3,next=z+1;
            while(next<hi && ((words[next]>>>(2*depth))&3)==k)next++;
            walk(depth+1,z,next,evolve(prev,k));z=next;
        }
    }
    void get(Path root)throws Exception{
        try(var in=new DataInputStream(new BufferedInputStream(Files.newInputStream(root.resolve("words"))))){
            words=new int[in.readInt()];for(int i=0;i<words.length;i++)words[i]=in.readInt();
        }
        // Input is supplied in lexicographic order on low two-bit digits.
        try(var f=new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(root.resolve("grammar-map"))))){
            output=f;walk(0,0,words.length,new long[]{0});}
        try(var f=new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(root.resolve("grammar-states"))))){
            for(int s:visible){int[] row=states.get(s);f.writeInt(s);f.writeInt(row.length);for(int t:row)f.writeInt(t);}}
    }
    public static void main(String[] args)throws Exception{
        new GrammarFrontier46(Integer.parseInt(args[0]),args[1].equals("1")).get(Path.of(args[2]));
    }
}
