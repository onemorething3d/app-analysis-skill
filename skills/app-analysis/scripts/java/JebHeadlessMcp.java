import com.pnfsoftware.jeb.client.HeadlessClientContext;
import com.pnfsoftware.jeb.client.mcp.JebMcpServer;
import com.pnfsoftware.jeb.client.mcp.JebMcpServerInstance;

/**
 * Starts JEB's MCP server with no GUI (this JEB build ignores "-c --mcp").
 * usage: java -cp jeb.jar:. JebHeadlessMcp [host] [port] [endpoint]
 */
public class JebHeadlessMcp {
    public static void main(String[] args) throws Exception {
        String host = args.length > 0 ? args[0] : "localhost";
        int port = args.length > 1 ? Integer.parseInt(args[1]) : 8425;
        String endpoint = args.length > 2 ? args[2] : "/mcp";

        HeadlessClientContext ctx = new HeadlessClientContext();
        ctx.initialize(new String[0]);
        ctx.start();

        JebMcpServer server = JebMcpServerInstance.start(host, port, endpoint, ctx);
        if (server == null) {
            System.err.println("JEB MCP server failed to start (port in use?)");
            ctx.stop();
            System.exit(1);
        }
        System.out.println("JEB MCP ready: http://" + host + ":" + port + endpoint);
        System.out.flush();

        Runtime.getRuntime().addShutdownHook(new Thread(() -> {
            try { JebMcpServerInstance.stop(); } catch (Throwable t) { }
            try { ctx.stop(); } catch (Throwable t) { }
        }));
        server.join();
    }
}
