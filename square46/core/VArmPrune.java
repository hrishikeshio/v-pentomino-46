import java.io.*;
import java.nio.*;
import java.nio.file.*;
import java.util.*;

class VArmPrune {
    static int d;
    static int previousDepth;
    static final int boardSize=Integer.getInteger("vn",35);
    static final String prefix=System.getProperty("vx","v"+boardSize);
    static final Path staticInputs=Path.of(System.getProperty("vstatic","."));
    static int[][] wide;
    static int[] wideCost;
    static int dead;
    static int[][] table, single;
    static int[][] arms=new int[5][];
    static long[][] pairs=new long[5][];
    static byte[][][][] dist=new byte[5][5][][];
    static int[] lo(long[] rows){return Arrays.stream(rows).mapToInt(v->(int)v).distinct().sorted().toArray();}
    static void transfers() throws Exception {
        if(boardSize!=35){
            int w=boardSize-32,q=Integer.getInteger("vg",0);
            try(var b=new java.io.DataInputStream(new java.io.BufferedInputStream(Files.newInputStream(staticInputs.resolve("v-armdfa-"+w+"-"+q+".bin")),1048576))){
            int n=b.readInt();dead=b.readInt();wide=new int[n][16];wideCost=new int[n];
            for(int i=0;i<n;i++){wideCost[i]=b.readInt();for(int j=0;j<16;j++)wide[i][j]=b.readInt();}
            wideCost[dead]=q+1;}
            return;
        }
        byte[] t=Files.readAllBytes(staticInputs.resolve("v35arm-trans.bin"));
        int ns=t.length/24;table=new int[ns][4096];single=new int[ns][16];
        for(int s=0;s<ns;s++)for(int p=0;p<16;p++){
            int a=p&3,b=p>>2;if((a&b&2)!=0){single[s][p]=-1;continue;}
            int m=a|(b&2)|((b&1)<<2),i=(s*8+m)*3;
            single[s][p]=(t[i]&255)|((t[i+2]&255)<<6);
        }
        for(int s=0;s<ns;s++)for(int a=0;a<64;a++)for(int b=0;b<64;b++){
            int v=s,cost=0;
            for(int j=0;j<3;j++){
                int next=single[v][((a>>(2*j))&3)|(((b>>(2*j))&3)<<2)];
                if(next<0){v=-1;break;}
                v=next&63;cost+=next>>>6;
            }
            table[s][a|(b<<6)]=v<0?-1:v|(cost<<6);
        }
    }
    static void load() throws Exception {
        transfers();
        for(int k=2;k<=4;k++){
            LongBuffer buf=ByteBuffer.wrap(Files.readAllBytes(staticInputs.resolve("v35-pair-"+d+"-"+k+".bin"))).order(ByteOrder.LITTLE_ENDIAN).asLongBuffer();
            pairs[k]=new long[buf.capacity()];buf.get(pairs[k]);arms[k]=lo(pairs[k]);
            Map<Integer,Integer> code=new HashMap<>();
            for(int i=0;i<arms[k].length;i++)code.put(arms[k][i],i);
            for(int i=0;i<pairs[k].length;i++){
                long x=pairs[k][i];pairs[k][i]=code.get((int)x) | ((long)code.get((int)(x>>>32))<<32);
            }
        }
    }
    static int cost(int a,int b){
        if(wide!=null){
            int s=0;
            for(int i=0;i<d;i++){
                s=wide[s][(a&3)|((b&3)<<2)];if(s==dead)return wideCost[dead];
                a>>>=2;b>>>=2;
            }
            return wideCost[s];
        }
        if((a&b&0xaaaaaaaa)!=0)return 100;
        int s=0,c=0,j=0;
        for(;j+3<=d;j+=3){
            int v=table[s][(a&63)|((b&63)<<6)];
            s=v&63;c+=v>>>6;a>>>=6;b>>>=6;
        }
        for(;j<d;j++){
            int v=single[s][(a&3)|((b&3)<<2)];s=v&63;c+=v>>>6;a>>>=2;b>>>=2;
        }
        return c;
    }
    static byte[][] matrix(int k,int h){
        if(dist[k][h]!=null)return dist[k][h];
        byte[][] v=new byte[arms[k].length][arms[h].length];
        for(int i=0;i<v.length;i++)for(int j=0;j<v[i].length;j++)v[i][j]=(byte)cost(arms[k][i],arms[h][j]);
        return dist[k][h]=v;
    }
    static int arm(long p,int edge){return (edge%2==0)?(int)p:(int)(p>>>32);}
    static class MinRight {
        int[][] next;
        int best,used=1;
        MinRight(int[] active,int[] codes){
            next=new int[4][2+active.length*d];
            for(int id:active){
                int a=codes[id],v=1;
                for(int i=0;i<d;i++){
                    int c=a&3;a>>>=2;
                    if(next[c][v]==0)next[c][v]=++used;
                    v=next[c][v];
                }
            }
        }
        void descend(int node,int level,int left,int state,int score){
            if(level==d){best=score;return;}
            if(wide!=null){
                int[] tr=wide[state];
                for(int r=0;r<4;r++){
                    int child=next[r][node];if(child==0)continue;
                    int ns=tr[(left&3)|(r<<2)],sc=wideCost[ns];if(sc>=best)continue;
                    if(ns==dead){best=sc;continue;}
                    descend(child,level+1,left>>>2,ns,sc);if(best==score)return;
                }
                return;
            }
            int[] transition=single[state];
            for(int r=0;r<4;r++){
                int child=next[r][node];if(child==0)continue;
                int step=transition[(left&3)|(r<<2)];
                if(step<0)continue;
                int s=score+(step>>>6);if(s>=best)continue;
                descend(child,level+1,left>>>2,step&63,s);
                if(best==score)return;
            }
        }
        int min(int left,int max){
            best=max+1;descend(1,0,left,0,0);return best;
        }
    }
    static int[] active(long[] ps,int edge,int k) {
        boolean[] seen=new boolean[arms[k].length];int count=0;
        for(long p:ps){int u=arm(p,edge);if(!seen[u]){seen[u]=true;count++;}}
        int[] list=new int[count];int pos=0;
        for(int u=0;u<seen.length;u++)if(seen[u])list[pos++]=u;
        return list;
    }
    static void check(String which,int budget,boolean save) throws Exception {
        int[] k=which.chars().map(c->c-'0').toArray();
        int cap=budget-Arrays.stream(k).sum();long[][] sets=new long[4][];
        for(int i=0;i<4;i++){
            sets[i]=pairs[k[i]];
            if(previousDepth!=0){
                Path file=Paths.get(prefix+"-trim-"+which+"-"+i+"-"+previousDepth+".bin");
                if(!Files.exists(file)){System.out.println(which+" previously excluded");return;}
                LongBuffer buf=ByteBuffer.wrap(Files.readAllBytes(file)).order(ByteOrder.LITTLE_ENDIAN).asLongBuffer();
                long[] allowed=new long[buf.capacity()];buf.get(allowed);Arrays.sort(allowed);
                long m=(1L<<(2*previousDepth))-1;int w=0;long[] accepted=new long[sets[i].length];
                for(long u:sets[i]){
                    long l=arms[k[i]][(int)u]&m,r=arms[k[i]][(int)(u>>>32)]&m;
                    if(Arrays.binarySearch(allowed,l|(r<<32))>=0)accepted[w++]=u;
                }
                sets[i]=Arrays.copyOf(accepted,w);
            }
        }
        int rounds=0;
        while(true){
            rounds++;
            int[][] left=new int[4][],right=new int[4][];int[] bound=new int[4];
            for(int e=0;e<4;e++){
                int f=(e+1)%4;int[] aa=active(sets[e],e,k[e]),bb=active(sets[f],e,k[f]);
                int[] l=left[e]=new int[arms[k[e]].length],r=right[e]=new int[arms[k[f]].length];
                Arrays.fill(l,100);Arrays.fill(r,100);int min=100;
                if(previousDepth==0 && d<=9){
                    byte[][] D=matrix(k[e],k[f]);
                    for(int i:aa){byte[] row=D[i];for(int j:bb){
                        if(l[i]==0 && r[j]==0)continue;
                        int v=row[j];if(v<l[i])l[i]=v;if(v<r[j])r[j]=v;if(v<min)min=v;
                    }}
                }else{
                    MinRight toRight=new MinRight(bb,arms[k[f]]),toLeft=new MinRight(aa,arms[k[e]]);
                    for(int i:aa){l[i]=toRight.min(arms[k[e]][i],cap);min=Math.min(min,l[i]);}
                    for(int j:bb)r[j]=toLeft.min(arms[k[f]][j],cap);
                }
                bound[e]=min;
            }
            boolean changed=false;
            for(int j=0;j<4;j++){
                int pred=(j+3)%4,others=bound[(j+1)%4]+bound[(j+2)%4],count=0;
                long[] orig=sets[j],next=new long[orig.length];
                for(long u:orig)
                    if(left[j][arm(u,j)]+right[pred][arm(u,pred)]+others<=cap)next[count++]=u;
                if(count==0){System.out.println(which+" impossible at depth "+d+", round "+rounds);return;}
                if(count<orig.length){changed=true;sets[j]=Arrays.copyOf(next,count);}
            }
            if(!changed)break;
        }
        System.out.println(which+" survivors "+Arrays.toString(Arrays.stream(sets).mapToInt(v->v.length).toArray())+" at "+d);
        if(save){
            for(int j=0;j<4;j++){
                ByteBuffer b=ByteBuffer.allocate(sets[j].length*8).order(ByteOrder.LITTLE_ENDIAN);
                for(long v:sets[j])b.putLong((long)arms[k[j]][(int)v]|((long)arms[k[j]][(int)(v>>>32)]<<32));
                Files.write(Paths.get(prefix+"-trim-"+which+"-"+j+"-"+d+".bin"),b.array());
            }
        }
    }
    public static void main(String[] args)throws Exception{
        d=Integer.parseInt(args[0]);previousDepth=Integer.parseInt(args[2]);load();
        for(int i=3;i<args.length;i++)check(args[i],Integer.parseInt(args[1]),true);
    }
}
