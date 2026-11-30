import java.io.*;
import java.math.BigInteger;
import java.nio.file.*;
import java.util.*;

/** Project every geometrically relaxed completion to its three physical corner row indices. */
class CollectCorner46 extends WindowMRV46 {
    record Three(int a,int b,int c) {}
    Set<Three> foundRows = new HashSet<>();
    DataOutputStream sink;
    @Override boolean border(int[] order,int index,BigInteger occupied,int h) {
        if(index!=0) return super.border(order,index,occupied,h);
        Three k=new Three(rows[cmap[0]],rows[cmap[1]],rows[cmap[2]]);
        if(foundRows.contains(k)) return false;
        if(super.border(order,index,occupied,h)) {
            foundRows.add(k);
            try {sink.writeInt(k.a());sink.writeInt(k.b());sink.writeInt(k.c());}
            catch(IOException ex){throw new UncheckedIOException(ex);}
        }
        return false;
    }
    public static void main(String[] args)throws Exception {
        var g=new CollectCorner46();g.load(Path.of(args[0]));g.orient(g.choose());g.init();g.setup();g.setupWords();
        g.deadline=System.nanoTime()+1000000000L*Integer.parseInt(args[1]);
        try(var out=new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(Path.of(args[2]))))) {
            g.sink=out;
            try {if(g.visit())throw new AssertionError();System.out.println("EXHAUSTED");}
            catch(TimeLimit ex){System.out.println("INTERRUPTED");}
        }
        System.out.printf("%d physical corner triples, %d boundary cycles, %d cover nodes%n",g.foundRows.size(),g.cycles,g.nodes);
    }
}
