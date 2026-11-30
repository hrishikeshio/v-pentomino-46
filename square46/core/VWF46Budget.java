import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.LongBuffer;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.stream.IntStream;

/** Filter each physical arm at a separately assigned vacancy allowance. */
class VWF46Budget {
    static int[] words(long[] rows, int edge) {
        return Arrays.stream(rows).mapToInt(v -> edge % 2 == 0 ? (int)v : (int)(v >>> 32)).distinct().sorted().toArray();
    }
    static int part(long word,int edge) { return edge%2 == 0 ? (int)word : (int)(word>>>32); }
    static int[] supported(int[] left,int[] right,int cap) {
        if (cap>=3) return left;
        VArmPrune.MinRight trie=new VArmPrune.MinRight(IntStream.range(0,right.length).toArray(),right);
        return Arrays.stream(left).filter(w->trie.min(w,cap)<=cap).toArray();
    }
    static void filter(String profile,String caps)throws Exception {
        long[][] rows=new long[4][];
        for(int j=0;j<4;j++) {
            Path path=Path.of("vwf46all-trim-"+profile+"-"+j+"-14.bin");
            LongBuffer buffer=ByteBuffer.wrap(Files.readAllBytes(path)).order(ByteOrder.LITTLE_ENDIAN).asLongBuffer();
            rows[j]=new long[buffer.remaining()];buffer.get(rows[j]);
        }
        boolean changed=true;
        while(changed) {
            changed=false;
            for(int j=0;j<4;j++) {
                int k=(j+1)%4,limit=caps.charAt(j)-'0';
                if(limit>=3)continue;
                int[] a=words(rows[j],j),b=words(rows[k],j);
                int[] aok=supported(a,b,limit),bok=supported(b,a,limit);
                final int edge=j;
                long[] nextA=Arrays.stream(rows[j]).filter(v->Arrays.binarySearch(aok,part(v,edge))>=0).toArray();
                long[] nextB=Arrays.stream(rows[k]).filter(v->Arrays.binarySearch(bok,part(v,edge))>=0).toArray();
                if(nextA.length!=rows[j].length||nextB.length!=rows[k].length)changed=true;
                rows[j]=nextA;rows[k]=nextB;
                if(nextA.length==0||nextB.length==0) {
                    for(int q=0;q<4;q++)rows[q]=new long[0];
                    changed=false;break;
                }
            }
        }
        for(int j=0;j<4;j++) {
            ByteBuffer out=ByteBuffer.allocate(8*rows[j].length).order(ByteOrder.LITTLE_ENDIAN);
            for(long row:rows[j])out.putLong(row);
            Files.write(Path.of("vwf46cap-"+profile+"-"+caps+"-"+j+".bin"),out.array());
        }
        System.out.println(profile+" "+caps+" "+Arrays.toString(Arrays.stream(rows).mapToInt(z->z.length).toArray()));
    }
    public static void main(String[] args)throws Exception {
        VArmPrune.d=14;VArmPrune.transfers();
        for(int i=1;i<args.length;i++)filter(args[0],args[i]);
    }
}

