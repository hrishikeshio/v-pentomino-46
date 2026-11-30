import java.io.*;
import java.math.BigInteger;
import java.nio.file.*;

class TraceCenter46 extends PhysicalCenter46 {
    End[] chosen = new End[4];
    @Override boolean border(int[] order,int index,BigInteger occupied,int h) {
        if(index==4)return canFill(ALL.xor(occupied),h);
        int e=order[index];
        for(End end:ends[e].get(states[e])) {
            if(end.cost()<=h&&end.mask().and(occupied).signum()==0
                    &&border(order,index+1,occupied.or(end.mask()),h-end.cost())) {
                chosen[e]=end;return true;
            }
        }
        return false;
    }
    public static void main(String[] args)throws Exception {
        var g=new TraceCenter46();g.load(Path.of(args[0]));g.deadline=System.nanoTime()+1000000000L*(args.length>1?Integer.parseInt(args[1]):120);
        if(!g.visit()){System.out.println("EXHAUSTED");return;}
        if(args.length>1)System.out.println(java.util.Arrays.toString(g.rows));
        for(End x:g.chosen)System.out.println(x.mask().toString(16)+" "+x.cost());
    }
}

