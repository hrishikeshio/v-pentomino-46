import java.io.*;
import java.nio.file.*;
class StateDump46 extends FrontierJoin46 {
    StateDump46(int q){super(q);}
    public static void main(String[] args)throws Exception{
        int q=Integer.parseInt(args[0]);var g=new StateDump46(q);
        for(int s=0;s<g.states.size();s++)for(int c=0;c<16;c++)g.step(s,c);
        try(var in=new DataInputStream(new BufferedInputStream(Files.newInputStream(Path.of("v-armdfa-14-"+q+".bin"))));
            var out=new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(Path.of("physical-states-"+q+".bin"))))){
            if(in.readInt()!=g.states.size()||in.readInt()!=g.dead)throw new IllegalStateException();
            for(int s=0;s<g.states.size();s++){
                int[] row=g.states.get(s);int min=100;for(int x:row)min=Math.min(min,x>>>(2*g.w));
                if(in.readInt()!=min)throw new IllegalStateException();
                for(int x:g.edges.get(s))if(in.readInt()!=x)throw new IllegalStateException();
                out.writeInt(s);out.writeInt(row.length);for(int x:row)out.writeInt(x);
            }
        }
        System.out.println("Verified complete transitions, costs, and physical ends for "+g.states.size()+" states.");
    }
}
