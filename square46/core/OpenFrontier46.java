import java.io.*;
import java.nio.file.*;
import java.util.*;
/** All fillings of a width-14 strip when one or both side boundaries are unspecified. */
class OpenFrontier46 extends FrontierJoin46 {
    boolean knownLeft,neither;
    OpenFrontier46(int q,boolean knownLeft,boolean neither)throws Exception{super(q);this.knownLeft=knownLeft;this.neither=neither;}
    int open(int state,int digit){
        int[] row=edges.get(state);int ready=row[digit];if(ready>=0)return ready;count=0;
        for(int z=0;z<(neither?16:4);z++){
            int left=neither?(z&3):knownLeft?digit:z,right=neither?(z>>>2):knownLeft?z:digit;
            int side=left|((right&1)<<(w-1))|((right>>1)<<(w-2));
            for(int u:states.get(state)){
                int a=u&mask,b=(u>>w)&mask,c=u>>>(2*w);if((a&side)!=0)continue;
                for(int t:fill(a|side,b)){
                    int h=c+(t>>>(2*w)),k=t&(span-1);if(h<=cap && h<best[k]){
                        if(best[k]==100){if(count==touched.length)touched=Arrays.copyOf(touched,count*2);touched[count++]=k;}best[k]=(byte)h;}
                }
            }
        }
        int[] result=new int[count];for(int i=0;i<count;i++){int k=touched[i];result[i]=k|(best[k]<<(2*w));best[k]=100;}
        Arrays.sort(result);return row[digit]=intern(result);
    }
    void collect(Path root)throws Exception{
        var seen=new TreeSet<Integer>();
        try(var in=new DataInputStream(new BufferedInputStream(Files.newInputStream(root.resolve("words"))));
            var out=new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(root.resolve("map"))))){
            int n=in.readInt();for(int i=0;i<n;i++){int w=in.readInt(),v=w,s=0;
                for(int j=0;j<16 && s!=dead;j++){s=open(s,v&3);v>>>=2;}
                if(s!=dead){out.writeInt(w);out.writeInt(s);seen.add(s);}}
        }
        try(var out=new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(root.resolve("frontiers"))))){
            for(int s:seen){int[] z=states.get(s);out.writeInt(s);out.writeInt(z.length);for(int k:z)out.writeInt(k);}
        }
    }
    public static void main(String[] args)throws Exception{
        new OpenFrontier46(Integer.parseInt(args[0]),args[1].equals("1"),args[1].equals("-1")).collect(Path.of(args[2]));
    }
}
