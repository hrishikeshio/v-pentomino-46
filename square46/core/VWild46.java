import java.nio.*;
import java.nio.file.*;
import java.util.*;

class VWild46 {
    static int depth,previous,cap;
    static int[] k;
    static long[][] sets;
    static Map<Long,Integer> wildcard=new HashMap<>();
    static int wild(int word,int state,int length){
        if(length==0 || (VArmPrune.wide!=null && state==VArmPrune.dead))return VArmPrune.wide==null?0:VArmPrune.wideCost[state];
        long key=((long)length<<56)|((long)word<<28)|state;
        Integer old=wildcard.get(key);if(old!=null)return old;
        int best=100;
        for(int r=0;r<4;r++){
            if(VArmPrune.wide!=null){
                int v=VArmPrune.wide[state][(word&3)|(r<<2)];
                if(VArmPrune.wideCost[v]<best)best=Math.min(best,wild(word>>>2,v,length-1));
                if(best==VArmPrune.wideCost[state])break;
                continue;
            }
            int z=VArmPrune.single[state][(word&3)|(r<<2)];
            if(z<0 || (z>>>6)>=best)continue;
            best=Math.min(best,(z>>>6)+wild(word>>>2,z&63,length-1));
            if(best==0)break;
        }
        wildcard.put(key,best);return best;
    }
    static byte[] ends(int j,int edge){
        byte[] result=new byte[sets[j].length];
        int[] value=new int[VArmPrune.arms[k[j]].length];Arrays.fill(value,-1);
        for(int t=0;t<result.length;t++){
            int id=VArmPrune.arm(sets[j][t],edge);int v=value[id];
            if(v<0)v=value[id]=wild(VArmPrune.arms[k[j]][id],0,depth);
            result[t]=(byte)v;
        }
        return result;
    }
    static byte[] advance(byte[] from,int a,int b,int edge){
        int[] cost=new int[VArmPrune.arms[k[a]].length];Arrays.fill(cost,100);
        for(int i=0;i<from.length;i++){int arm=VArmPrune.arm(sets[a][i],edge);cost[arm]=Math.min(cost[arm],from[i]);}
        int[] dest=VArmPrune.active(sets[b],edge,k[b]);
        int[] allowed=new int[VArmPrune.arms[k[b]].length];Arrays.fill(allowed,cap+1);
        for(int c=0;c<=cap;c++){
            int count=0;for(int z:cost)if(z==c)count++;
            if(count==0)continue;
            int[] ids=new int[count];int n=0;
            for(int i=0;i<cost.length;i++)if(cost[i]==c)ids[n++]=i;
            VArmPrune.MinRight trie=new VArmPrune.MinRight(ids,VArmPrune.arms[k[a]]);
            for(int id:dest){
                if(allowed[id]<=c)continue;
                allowed[id]=Math.min(allowed[id],c+trie.min(VArmPrune.arms[k[b]][id],allowed[id]-c-1));
            }
        }
        byte[] out=new byte[sets[b].length];
        for(int i=0;i<out.length;i++)out[i]=(byte)allowed[VArmPrune.arm(sets[b][i],edge)];
        return out;
    }
    static void check(String profile)throws Exception{
        k=profile.chars().map(v->v=='A'?10:v-'0').toArray();
        cap=Integer.getInteger("vh",15)-Arrays.stream(k).sum();sets=new long[4][];
        List<int[]> chains=new ArrayList<>();
        for(int j=0;j<4;j++)if(k[j]<=4 && k[(j+3)%4]>4){
            List<Integer> chain=new ArrayList<>();int u=j;
            while(k[u]<=4){chain.add(u);u=(u+1)%4;}
            chains.add(chain.stream().mapToInt(Integer::intValue).toArray());
        }
        if(chains.isEmpty())throw new IllegalArgumentException("A wild corner is required");
        for(int j=0;j<4;j++)if(k[j]<=4){
            long[] base=VArmPrune.pairs[k[j]];
            if(previous==0){sets[j]=base;continue;}
            Path file=Paths.get(VArmPrune.prefix+"-wild-"+profile+"-"+j+"-"+previous+".bin");
            if(!Files.exists(file)){System.out.println(profile+" previously excluded");return;}
            LongBuffer b=ByteBuffer.wrap(Files.readAllBytes(file)).order(ByteOrder.LITTLE_ENDIAN).asLongBuffer();
            long[] allowed=new long[b.capacity()];b.get(allowed);Arrays.sort(allowed);
            long mask=(1L<<(2*previous))-1;long[] r=new long[base.length];int n=0;
            for(long v:base){
                long e=VArmPrune.arms[k[j]][(int)v]&mask,s=VArmPrune.arms[k[j]][(int)(v>>>32)]&mask;
                if(Arrays.binarySearch(allowed,e|(s<<32))>=0)r[n++]=v;
            }
            sets[j]=Arrays.copyOf(r,n);
        }
        byte[][] left=new byte[4][],right=new byte[4][];int[] baseCost=new int[4];int total=0;
        for(int[] chain:chains){
            int first=chain[0],last=chain[chain.length-1];left[first]=ends(first,(first+3)%4);right[last]=ends(last,last);
            for(int i=1;i<chain.length;i++){int a=chain[i-1],b=chain[i];left[b]=advance(left[a],a,b,a);}
            for(int i=chain.length-2;i>=0;i--){int a=chain[i+1],b=chain[i];right[b]=advance(right[a],a,b,b);}
            int best=100;
            for(int i=0;i<sets[first].length;i++)best=Math.min(best,left[first][i]+right[first][i]);
            for(int j:chain)baseCost[j]=best;total+=best;
        }
        if(total>cap){System.out.println(profile+" impossible with wild corners at "+depth);return;}
        int[] counts=new int[4];
        for(int j=0;j<4;j++)if(k[j]<=4){
            int other=total-baseCost[j],num=0;
            for(int i=0;i<sets[j].length;i++)if(left[j][i]+right[j][i]+other<=cap)num++;
            counts[j]=num;ByteBuffer b=ByteBuffer.allocate(num*8).order(ByteOrder.LITTLE_ENDIAN);
            for(int i=0;i<sets[j].length;i++)if(left[j][i]+right[j][i]+other<=cap){
                long v=sets[j][i],e=VArmPrune.arms[k[j]][(int)v],s=VArmPrune.arms[k[j]][(int)(v>>>32)];
                b.putLong(e|(s<<32));
            }
            Files.write(Paths.get(VArmPrune.prefix+"-wild-"+profile+"-"+j+"-"+depth+".bin"),b.array());
        }
        System.out.println(profile+" wild support "+Arrays.toString(counts)+" at "+depth);
    }
    static String canonical(String s){
        String a=s,r=new StringBuilder(s).reverse().toString();
        for(String u:new String[]{s,r})for(int j=0;j<4;j++){String v=u.substring(j)+u.substring(0,j);if(v.compareTo(a)<0)a=v;}
        return a;
    }
    public static void main(String[] args)throws Exception{
        depth=Integer.parseInt(args[0]);previous=Integer.parseInt(args[1]);VArmPrune.d=depth;VArmPrune.load();
        if(args.length>2){for(int j=2;j<args.length;j++)check(args[j]);return;}
        for(int a=2;a<=9;a++)for(int b=2;b<=9;b++)for(int c=2;c<=9;c++)for(int d=2;d<=9;d++){
            String s=""+a+b+c+d;if(a+b+c+d<=Integer.getInteger("vh",15)&&Math.max(Math.max(a,b),Math.max(c,d))>=5&&s.equals(canonical(s)))check(s);
        }
    }
}
