import java.nio.*;
import java.nio.file.*;
import java.util.*;

class VWF46WildBudget extends VWF46Budget {
    static long[] keep(long[] input,int edge,int[] words) {
        return Arrays.stream(input).filter(v->Arrays.binarySearch(words,part(v,edge))>=0).toArray();
    }
    static void check(String profile,String h)throws Exception {
        long[][] rows=new long[4][];
        for(int i=0;i<4;i++)if(profile.charAt(i)<='4') {
            LongBuffer buf=ByteBuffer.wrap(Files.readAllBytes(Path.of("vwf46wild-wild-"+profile+"-"+i+"-14.bin"))).order(ByteOrder.LITTLE_ENDIAN).asLongBuffer();
            rows[i]=new long[buf.remaining()];buf.get(rows[i]);
        }
        boolean changed=true,empty=false;
        while(changed&&!empty){
            changed=false;
            for(int j=0;j<4;j++) {
                int k=(j+1)%4,t=h.charAt(j)-'0';if(t>=3)continue;
                if(rows[j]==null&&rows[k]==null)continue;
                if(rows[j]==null||rows[k]==null){
                    int i=rows[j]==null?k:j;
                    int[] valid=Arrays.stream(words(rows[i],j)).filter(w->VWild46.wild(w,0,14)<=t).toArray();
                    long[] rest=keep(rows[i],j,valid);
                    changed|=rest.length!=rows[i].length;rows[i]=rest;empty=rest.length==0;
                }else{
                    int[] a=words(rows[j],j),b=words(rows[k],j);
                    long[] x=keep(rows[j],j,supported(a,b,t)),y=keep(rows[k],j,supported(b,a,t));
                    changed|=x.length!=rows[j].length||y.length!=rows[k].length;
                    rows[j]=x;rows[k]=y;empty=x.length==0||y.length==0;
                }
                if(empty)break;
            }
        }
        for(int i=0;i<4;i++)if(rows[i]!=null){
            ByteBuffer buf=ByteBuffer.allocate(empty?0:8*rows[i].length).order(ByteOrder.LITTLE_ENDIAN);
            if(!empty)for(long x:rows[i])buf.putLong(x);
            Files.write(Path.of("wildcap-"+profile+"-"+h+"-"+i+".bin"),buf.array());
        }
    }
    public static void main(String[] args)throws Exception{
        VArmPrune.d=14;VArmPrune.transfers();VWild46.depth=14;
        for(int i=1;i<args.length;i++)check(args[0],args[i]);
    }
}
