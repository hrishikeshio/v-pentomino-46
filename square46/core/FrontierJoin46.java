import java.io.*;
import java.nio.*;
import java.nio.file.*;
import java.util.*;

/** Width-14 strip transfer on the supplied corner boundary words. */
class FrontierJoin46 {
    static final int w=14, mask=(1<<w)-1, span=1<<(2*w);
    int cap,dead,depth=16;
    ArrayList<int[]> edges=new ArrayList<>(),states=new ArrayList<>();
    Map<Key,Integer> ids=new HashMap<>();
    record Key(int[] v) {
        public boolean equals(Object b){ return b instanceof Key k && Arrays.equals(v,k.v); }
        public int hashCode(){return Arrays.hashCode(v);}
    }
    record Piece(int a,int b,int c){}
    List<Piece> pieces=new ArrayList<>();
    Set<Integer>[] opts;
    int[][] options;
    byte[] best=new byte[span]; int[] touched=new int[2048]; int count;
    Map<Integer,int[]> choices=new HashMap<>();
    int[][] child;int used=1;
    DataOutputStream output;
    Set<Integer> terminals=new TreeSet<>();
    FrontierJoin46(int q){
        cap=q;
        opts=new Set[1<<w];for(int i=0;i<(1<<w);i++)opts[i]=new HashSet<>();
        for(int x=0;x<w-2;x++)for(int a=0;a<2;a++)for(int b=0;b<2;b++){
            int[] v=new int[3];Arrays.fill(v,1<<(x+2*a));v[2*b]|=7<<x;pieces.add(new Piece(v[0],v[1],v[2]));
        }
        subsets(0,0,0,0);options=new int[1<<w][];
        for(int i=0;i<(1<<w);i++)options[i]=opts[i].stream().mapToInt(x->x).toArray();
        Arrays.fill(best,(byte)100);intern(new int[]{0});dead=intern(new int[]{});
    }
    void subsets(int start,int a,int b,int c){
        opts[a].add(b|(c<<w));
        for(int i=start;i<pieces.size();i++){Piece z=pieces.get(i);
            if(((a&z.a)|(b&z.b)|(c&z.c))==0)subsets(i+1,a|z.a,b|z.b,c|z.c);}
    }
    int intern(int[] v){Key k=new Key(v);Integer id=ids.get(k);if(id!=null)return id;
        int i=ids.size();ids.put(k,i);states.add(v);
        int[] z=new int[16];Arrays.fill(z,-1);edges.add(z);return i;
    }
    int[] fill(int a,int b){
        int k=a|(b<<w);int[] found=choices.get(k);if(found!=null)return found;
        int clear=mask^a;int part=clear;ArrayList<Integer> z=new ArrayList<>();
        while(true){
            int h=Integer.bitCount(clear^part);
            if(h<=cap)for(int v:options[part])if((v&b)==0)z.add((v|b)|(h<<(2*w)));
            if(part==0)break;part=(part-1)&clear;
        }
        found=z.stream().mapToInt(i->i).toArray();choices.put(k,found);return found;
    }
    int step(int state,int digit){
        int[] row=edges.get(state);int ready=row[digit];if(ready>=0)return ready;
        int left=digit&3,right=digit>>2;
        int side=left|((right&1)<<(w-1))|((right>>1)<<(w-2));count=0;
        for(int u:states.get(state)){
            int a=u&mask,b=(u>>w)&mask,c=u>>>(2*w);
            if((a&side)!=0)continue;
            for(int v:fill(a|side,b)){
                int h=c+(v>>>(2*w)),key=v&(span-1);
                if(h<=cap && h<best[key]){
                    if(best[key]==100){if(count==touched.length)touched=Arrays.copyOf(touched,count*2);touched[count++]=key;}
                    best[key]=(byte)h;
                }
            }
        }
        int[] next=new int[count];
        for(int i=0;i<count;i++){int k=touched[i];next[i]=k|(best[k]<<(2*w));best[k]=100;}
        Arrays.sort(next);return row[digit]=intern(next);
    }
    void descend(int node,int depth,int left,int right,int state,int original)throws Exception{
        if(depth==this.depth){output.writeInt(original);output.writeInt(right);output.writeInt(state);if(this.depth==16)terminals.add(state);return;}
        for(int r=0;r<4;r++){
            int j=child[r][node];if(j==0)continue;
            int ns=step(state,(left&3)|(r<<2));if(ns!=dead)descend(j,depth+1,left>>>2,right|(r<<(2*depth)),ns,original);
        }
    }
    void run(String dir)throws Exception{
        Path base=Path.of(dir);int[] left,right;
        try(DataInputStream f=new DataInputStream(new BufferedInputStream(Files.newInputStream(base.resolve("input"))))){
            int n=f.readInt(),m=f.readInt();left=new int[n];right=new int[m];
            for(int i=0;i<n;i++)left[i]=f.readInt();for(int i=0;i<m;i++)right[i]=f.readInt();
        }
        child=new int[4][right.length*depth+2];
        for(int value:right){
            int node=1,z=value;
            for(int i=0;i<depth;i++){int k=z&3;if(child[k][node]==0)child[k][node]=++used;node=child[k][node];z>>>=2;}
        }
        try(var out=new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(base.resolve("pairs"))))){
            output=out;for(int v:left)descend(1,0,v,0,0,v);
        }
        if(depth==16)try(var out=new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(base.resolve("states"))))){
            for(int st:terminals){out.writeInt(st);int[] found=states.get(st);out.writeInt(found.length);for(int v:found)out.writeInt(v);}
        }
    }
    public static void main(String[] args)throws Exception{
        var use=new FrontierJoin46(Integer.parseInt(args[0]));if(args.length>2)use.depth=Integer.parseInt(args[2]);use.run(args[1]);
    }
}
