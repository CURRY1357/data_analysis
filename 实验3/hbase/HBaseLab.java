import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashSet;
import java.util.Set;

import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.hbase.Cell;
import org.apache.hadoop.hbase.CellUtil;
import org.apache.hadoop.hbase.HBaseConfiguration;
import org.apache.hadoop.hbase.TableName;
import org.apache.hadoop.hbase.client.Admin;
import org.apache.hadoop.hbase.client.ColumnFamilyDescriptorBuilder;
import org.apache.hadoop.hbase.client.Connection;
import org.apache.hadoop.hbase.client.ConnectionFactory;
import org.apache.hadoop.hbase.client.Delete;
import org.apache.hadoop.hbase.client.Put;
import org.apache.hadoop.hbase.client.Result;
import org.apache.hadoop.hbase.client.ResultScanner;
import org.apache.hadoop.hbase.client.Scan;
import org.apache.hadoop.hbase.client.Table;
import org.apache.hadoop.hbase.client.TableDescriptorBuilder;
import org.apache.hadoop.hbase.util.Bytes;

/** Exercises for HBase 2.x. Runs against a real HBase cluster, not an in-memory mock. */
public class HBaseLab implements AutoCloseable {
    private final Connection connection;

    public HBaseLab() throws Exception {
        Configuration configuration = HBaseConfiguration.create();
        this.connection = ConnectionFactory.createConnection(configuration);
    }

    private static byte[] bytes(String s) {
        return Bytes.toBytes(s);
    }

    private static String[] splitColumn(String column) {
        int i = column.indexOf(':');
        // A column-family-only argument denotes an empty qualifier.
        return i < 0 ? new String[]{column, ""} :
                new String[]{column.substring(0, i), column.substring(i + 1)};
    }

    /** Creates a fresh table; as required, deletes a previous table with the same name. */
    public void createTable(String tableName, String[] fields) throws Exception {
        Set<String> families = new LinkedHashSet<>();
        for (String field : fields) {
            String fam = splitColumn(field)[0];
            if (fam.isEmpty()) throw new IllegalArgumentException("Empty column family");
            families.add(fam);
        }
        if (families.isEmpty()) throw new IllegalArgumentException("No column families");
        TableName name = TableName.valueOf(tableName);
        try (Admin admin = connection.getAdmin()) {
            if (admin.tableExists(name)) {
                if (admin.isTableEnabled(name)) admin.disableTable(name);
                admin.deleteTable(name);
                System.out.println("Deleted existing table: " + tableName);
            }
            TableDescriptorBuilder builder = TableDescriptorBuilder.newBuilder(name);
            for (String family : families) {
                builder.setColumnFamily(ColumnFamilyDescriptorBuilder.of(bytes(family)));
            }
            admin.createTable(builder.build());
        }
        System.out.println("Created: " + tableName + " families=" + families);
    }

    /** Adds one HBase row's cells, with optional family:qualifier syntax. */
    public void addRecord(String tableName, String row, String[] fields, String[] values) throws Exception {
        if (fields.length != values.length) throw new IllegalArgumentException("fields/values length mismatch");
        Put put = new Put(bytes(row));
        for (int i = 0; i < fields.length; i++) {
            String[] parts = splitColumn(fields[i]);
            put.addColumn(bytes(parts[0]), bytes(parts[1]), bytes(values[i]));
        }
        try (Table table = connection.getTable(TableName.valueOf(tableName))) {
            table.put(put);
        }
    }

    /** Prints a requested column; family-only prints all qualifiers; missing cell prints null. */
    public void scanColumn(String tableName, String column) throws Exception {
        boolean wholeFamily = column.indexOf(':') < 0;
        String[] parsed = splitColumn(column);
        try (Table table = connection.getTable(TableName.valueOf(tableName));
             ResultScanner scanner = table.getScanner(new Scan())) {
            for (Result r : scanner) {
                String key = Bytes.toString(r.getRow());
                if (!wholeFamily) {
                    byte[] data = r.getValue(bytes(parsed[0]), bytes(parsed[1]));
                    System.out.println(key + " " + column + "=" + (data == null ? "null" : Bytes.toString(data)));
                } else {
                    boolean found = false;
                    for (Cell cell : r.rawCells()) {
                        if (parsed[0].equals(Bytes.toString(CellUtil.cloneFamily(cell)))) {
                            found = true;
                            System.out.println(key + " " + parsed[0] + ":" +
                                    Bytes.toString(CellUtil.cloneQualifier(cell)) + "=" +
                                    Bytes.toString(CellUtil.cloneValue(cell)));
                        }
                    }
                    if (!found) System.out.println(key + " " + column + "=null");
                }
            }
        }
    }

    /** The exact three-argument method specified by the exercise; asks for the replacement value. */
    public void modifyData(String tableName, String row, String column) throws Exception {
        System.out.print("New value for " + tableName + "/" + row + "/" + column + ": ");
        BufferedReader reader = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        String newValue = reader.readLine();
        if (newValue == null) throw new IllegalStateException("No input supplied");
        modifyData(tableName, row, column, newValue);
    }

    /** Noninteractive overload used by the reproducible demonstration. */
    public void modifyData(String tableName, String row, String column, String newValue) throws Exception {
        addRecord(tableName, row, new String[]{column}, new String[]{newValue});
    }

    public void deleteRow(String tableName, String row) throws Exception {
        try (Table table = connection.getTable(TableName.valueOf(tableName))) {
            table.delete(new Delete(bytes(row)));
        }
    }

    public void deleteColumn(String tableName, String row, String column) throws Exception {
        String[] parts = splitColumn(column);
        Delete delete = new Delete(bytes(row));
        delete.addColumns(bytes(parts[0]), bytes(parts[1]));
        try (Table table = connection.getTable(TableName.valueOf(tableName))) {
            table.delete(delete);
        }
    }

    public void addColumnFamily(String tableName, String family) throws Exception {
        try (Admin admin = connection.getAdmin()) {
            admin.addColumnFamily(TableName.valueOf(tableName), ColumnFamilyDescriptorBuilder.of(bytes(family)));
        }
    }

    public void deleteColumnFamily(String tableName, String family) throws Exception {
        try (Admin admin = connection.getAdmin()) {
            admin.deleteColumnFamily(TableName.valueOf(tableName), bytes(family));
        }
    }

    public void truncateTable(String tableName) throws Exception {
        TableName name = TableName.valueOf(tableName);
        try (Admin admin = connection.getAdmin()) {
            if (admin.isTableEnabled(name)) admin.disableTable(name);
            admin.truncateTable(name, true);
        }
    }

    public long countRows(String tableName) throws Exception {
        long count = 0;
        try (Table table = connection.getTable(TableName.valueOf(tableName));
             ResultScanner scanner = table.getScanner(new Scan())) {
            for (Result ignored : scanner) count++;
        }
        return count;
    }

    public void listTables() throws Exception {
        try (Admin admin = connection.getAdmin()) {
            for (TableName name : admin.listTableNames()) {
                System.out.println(name.getNameAsString());
            }
        }
    }

    public void scanTable(String tableName) throws Exception {
        try (Table table = connection.getTable(TableName.valueOf(tableName));
             ResultScanner scanner = table.getScanner(new Scan())) {
            for (Result r : scanner) {
                for (Cell c : r.rawCells()) {
                    System.out.printf("%s %s:%s = %s%n",
                            Bytes.toString(r.getRow()),
                            Bytes.toString(CellUtil.cloneFamily(c)),
                            Bytes.toString(CellUtil.cloneQualifier(c)),
                            Bytes.toString(CellUtil.cloneValue(c)));
                }
            }
        }
    }

    public void loadAssignmentTables() throws Exception {
        // Use lab_ names so existing HBase tables aren't accidentally replaced.
        createTable("lab_student", new String[]{"info"});
        addRecord("lab_student", "Zhangsan", new String[]{"info:S_No", "info:S_Name", "info:S_Sex", "info:S_Age"},
                new String[]{"2015001", "Zhangsan", "male", "23"});
        addRecord("lab_student", "Mary", new String[]{"info:S_No", "info:S_Name", "info:S_Sex", "info:S_Age"},
                new String[]{"2015003", "Mary", "female", "22"});
        addRecord("lab_student", "Lisi", new String[]{"info:S_No", "info:S_Name", "info:S_Sex", "info:S_Age"},
                new String[]{"2015003", "Lisi", "male", "24"});

        createTable("lab_course", new String[]{"info"});
        addRecord("lab_course", "123001", new String[]{"info:C_No", "info:C_Name", "info:C_Credit"},
                new String[]{"123001", "Math", "2.0"});
        addRecord("lab_course", "123002", new String[]{"info:C_No", "info:C_Name", "info:C_Credit"},
                new String[]{"123002", "Computer Science", "5.0"});
        addRecord("lab_course", "123003", new String[]{"info:C_No", "info:C_Name", "info:C_Credit"},
                new String[]{"123003", "English", "3.0"});

        createTable("lab_sc", new String[]{"info"});
        String[][] sc = {
                {"2015001", "123001", "86"}, {"2015001", "123003", "69"},
                {"2015002", "123002", "77"}, {"2015002", "123003", "99"},
                {"2015003", "123001", "98"}, {"2015003", "123002", "95"}
        };
        for (String[] record : sc) {
            addRecord("lab_sc", record[0] + "_" + record[1],
                    new String[]{"info:SC_Sno", "info:SC_Cno", "info:SC_Score"}, record);
        }
        System.out.println("Student / Course / SC row counts: " + countRows("lab_student") + " / " +
                countRows("lab_course") + " / " + countRows("lab_sc"));
        System.out.println("Student data:");
        scanTable("lab_student");
    }

    public void demo() throws Exception {
        loadAssignmentTables();
        System.out.println("All HBase tables:");
        listTables();
        System.out.println("Scan one column:");
        scanColumn("lab_student", "info:S_Age");
        System.out.println("Scan full family:");
        scanColumn("lab_student", "info");
        // Perform destructive operations ONLY on an isolated exercise table.
        createTable("lab_ops_java", new String[]{"info", "Score:Math", "Score:English"});
        addRecord("lab_ops_java", "student1", new String[]{"info:name", "Score:Math", "Score:English"},
                new String[]{"Alice", "90", "92"});
        addRecord("lab_ops_java", "student2", new String[]{"info:name"}, new String[]{"Bob"});
        System.out.println("Missing cell test (student2 => null):");
        scanColumn("lab_ops_java", "Score:Math");
        modifyData("lab_ops_java", "student1", "Score:Math", "95");
        addColumnFamily("lab_ops_java", "extra");
        addRecord("lab_ops_java", "student1", new String[]{"extra:note"}, new String[]{"temporary"});
        deleteColumn("lab_ops_java", "student1", "extra:note");
        deleteColumnFamily("lab_ops_java", "extra");
        deleteRow("lab_ops_java", "student2");
        System.out.println("Row count after deletion: " + countRows("lab_ops_java"));
        scanTable("lab_ops_java");
        truncateTable("lab_ops_java");
        System.out.println("Row count after truncate: " + countRows("lab_ops_java"));
    }

    @Override
    public void close() throws Exception {
        connection.close();
    }

    public static void main(String[] args) throws Exception {
        try (HBaseLab lab = new HBaseLab()) {
            if (args.length == 0 || "demo".equals(args[0])) {
                lab.demo();
            } else if ("scan".equals(args[0]) && args.length == 2) {
                lab.scanTable(args[1]);
            } else if ("column".equals(args[0]) && args.length == 3) {
                lab.scanColumn(args[1], args[2]);
            } else if ("count".equals(args[0]) && args.length == 2) {
                System.out.println(lab.countRows(args[1]));
            } else if ("modify".equals(args[0]) && args.length == 4) {
                lab.modifyData(args[1], args[2], args[3]);
            } else if ("deleteRow".equals(args[0]) && args.length == 3) {
                lab.deleteRow(args[1], args[2]);
            } else if ("list".equals(args[0]) && args.length == 1) {
                lab.listTables();
            } else {
                System.err.println("Usage: HBaseLab [demo | list | scan TABLE | column TABLE COLUMN | count TABLE | modify TABLE ROW COLUMN | deleteRow TABLE ROW]");
                System.exit(2);
            }
        }
    }
}
