// Hrishikesh Huilgolkar. Project attainable pairs of corner boundary words.
import java.io.BufferedOutputStream;
import java.io.DataOutputStream;
import java.nio.ByteOrder;
import java.nio.LongBuffer;
import java.nio.channels.FileChannel;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;

class ProjectPorts {
    public static void main(String[] args) throws Exception {
        int[] records = {0, 0, 37078, 1475166, 33664204};
        for (int holes = 2; holes <= 4; holes++) {
            Path path = Path.of("v33-16-16-" + Math.max(3, holes) + ".bin");
            long[] ports = new long[records[holes]];
            int count = 0;
            try (FileChannel file = FileChannel.open(path)) {
                LongBuffer buffer = file.map(FileChannel.MapMode.READ_ONLY, 0, file.size())
                        .order(ByteOrder.LITTLE_ENDIAN).asLongBuffer();
                while (buffer.hasRemaining()) {
                    long port = buffer.get();
                    long vacancies = buffer.get() & ((1L << 60) - 1);
                    int length = (72 - Long.numberOfLeadingZeros(vacancies)) / 9;
                    if (length == holes) ports[count++] = port;
                }
            }
            if (count != ports.length) throw new IllegalStateException("Incomplete corner catalogue");
            for (int depth : new int[]{9, 12, 14}) {
                long low = (1L << (2 * depth)) - 1;
                long mask = low | (low << 32);
                long[] prefix = new long[count];
                for (int i = 0; i < count; i++) prefix[i] = ports[i] & mask;
                Arrays.sort(prefix);
                Path out = Path.of("v35-pair-" + depth + "-" + holes + ".bin");
                try (DataOutputStream stream = new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(out)))) {
                    for (int i = 0; i < count; i++) {
                        if (i == 0 || prefix[i] != prefix[i - 1]) stream.writeLong(Long.reverseBytes(prefix[i]));
                    }
                }
                System.out.printf("corner holes %d, depth %d, %d word pairs%n", holes, depth, Files.size(out) / 8);
            }
        }
    }
}
