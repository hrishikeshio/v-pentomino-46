import java.io.*;
import java.nio.file.*;
class WholeTransfer extends FrontierJoin46 {
    WholeTransfer(int q){super(q);}
    void write(Path f)throws Exception{
        for(int s=0;s<states.size();s++){
            for(int b=0;b<16;b++)step(s,b);
            if(s>0 && s%250000==0)System.out.println(s+" of at least "+states.size()+" states");
            if(states.size()>=1<<26)throw new IllegalStateException("wide-state identifier overflow");
        }
        try(var d=new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(f)))){
            d.writeInt(states.size());d.writeInt(dead);
            for(int i=0;i<states.size();i++){
                int price=100;for(int t:states.get(i))price=Math.min(price,t>>>(2*w));
                d.writeInt(price);for(int t:edges.get(i))d.writeInt(t);
            }
        }
        System.out.println("width 14, cap "+cap+", states "+states.size());
    }
    public static void main(String[] args)throws Exception{
        int h=Integer.parseInt(args[0]);new WholeTransfer(h).write(Path.of("v-armdfa-14-"+h+".bin"));
    }
}
