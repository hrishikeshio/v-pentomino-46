import java.io.*;
import java.math.BigInteger;
import java.nio.file.*;
import java.util.*;

/** A cache entry fixes every remaining edge state, the occupied sites and the vacancy allowance. */
class MemoInverse46 extends Inverse46 {
    record K0(BigInteger taken,int h,int s0,int s1,int s2,int s3){}
    record K1(BigInteger taken,int h,int s1,int s2,int s3){}
    record K2(BigInteger taken,int h,int s2,int s3){}
    HashSet<K0> first=new HashSet<>();
    HashSet<K1> second=new HashSet<>();
    HashSet<K2> third=new HashSet<>();
    long hits,real;
    @Override boolean border(int[] order,int index,BigInteger occupied,int h){
        if(index==0){
            K0 k=new K0(occupied,h,states[0],states[1],states[2],states[3]);
            if(first.contains(k)){hits++;return false;}
            if(super.border(order,index,occupied,h))return true;
            if(first.size()>400000)first.clear();first.add(k);return false;
        }
        if(index==1){
            K1 k=new K1(occupied,h,states[1],states[2],states[3]);
            if(second.contains(k)){hits++;return false;}
            if(super.border(order,index,occupied,h))return true;
            if(second.size()>400000)second.clear();second.add(k);return false;
        }
        K2 k=new K2(occupied,h,states[2],states[3]);
        if(third.contains(k)){hits++;return false;}real++;
        if(super.border(order,index,occupied,h))return true;
        if(third.size()>400000)third.clear();third.add(k);return false;
    }
    public static void main(String[] args)throws Exception{
        var g=new MemoInverse46();g.load(Path.of(args[0]));g.init();g.deadline=System.nanoTime()+1000000000L*Integer.parseInt(args[1]);
        try{System.out.println(g.visit()?"FOUND "+Arrays.toString(g.rows):"EXHAUSTED");}
        catch(TimeLimit err){System.out.println("INTERRUPTED");}
        System.out.println(g.cycles+" cycles "+g.requests+" boundary calls "+g.nodes+" central covers "+g.hits+" cache hits "+g.real+" center joins");
    }
}
