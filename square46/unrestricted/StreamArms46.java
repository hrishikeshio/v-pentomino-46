import java.io.*;

/** Binary pipe version of the fixed and crossing-grammar arm calculations. */
class StreamArms46 {
    static void fixed(FrontierJoin46 g,DataInputStream input,DataOutputStream output)throws Exception{
        int n=input.readInt(),m=input.readInt();int[] left=new int[n],right=new int[m];
        for(int i=0;i<n;i++)left[i]=input.readInt();for(int i=0;i<m;i++)right[i]=input.readInt();
        g.child=new int[4][m*g.depth+2];
        for(int z:right){int node=1;for(int i=0;i<g.depth;i++){int k=z&3;if(g.child[k][node]==0)g.child[k][node]=++g.used;node=g.child[k][node];z>>>=2;}}
        var bytes=new ByteArrayOutputStream();g.output=new DataOutputStream(bytes);
        for(int v:left)g.descend(1,0,v,0,0,v);
        output.writeLong(bytes.size());bytes.writeTo(output);
        if(g.depth==16)for(int s:g.terminals){int[] row=g.states.get(s);output.writeInt(s);output.writeInt(row.length);for(int v:row)output.writeInt(v);}
    }
    static void grammar(GrammarFrontier46 g,DataInputStream input,DataOutputStream output)throws Exception{
        g.words=new int[input.readInt()];for(int i=0;i<g.words.length;i++)g.words[i]=input.readInt();
        var bytes=new ByteArrayOutputStream();g.output=new DataOutputStream(bytes);g.walk(0,0,g.words.length,new long[]{0});
        output.writeLong(bytes.size());bytes.writeTo(output);
        for(int s:g.visible){int[] row=g.states.get(s);output.writeInt(s);output.writeInt(row.length);for(int v:row)output.writeInt(v);}
    }
    public static void main(String[] args)throws Exception{
        try(var in=new DataInputStream(new BufferedInputStream(System.in));var out=new DataOutputStream(new BufferedOutputStream(System.out))){
            if(args[0].equals("fixed")){var g=new FrontierJoin46(Integer.parseInt(args[1]));g.depth=Integer.parseInt(args[2]);fixed(g,in,out);}
            else if(args[0].equals("grammar")){var g=new GrammarFrontier46(Integer.parseInt(args[1]),args[2].equals("1"));grammar(g,in,out);}
            else throw new IllegalArgumentException(args[0]);
        }
    }
}
