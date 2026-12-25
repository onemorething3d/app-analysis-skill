import com.sun.net.httpserver.HttpServer;
import com.zin.jadxaimcp.server.PluginServer;
import jadx.api.JadxArgs;
import jadx.api.JadxDecompiler;
import jadx.gui.JadxWrapper;
import jadx.gui.events.types.JadxGuiEventsImpl;
import jadx.gui.settings.JadxProject;
import jadx.gui.ui.MainWindow;
import jadx.gui.utils.CacheObject;

import java.io.File;
import java.lang.reflect.Field;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.util.List;

/**
 * Headless backend for jadx-mcp-server (python). jadx-ai-mcp (the plugin that answers on :8650) is tied to the
 * jadx-gui MainWindow, so this builds a MainWindow/JadxWrapper shell WITHOUT running their Swing constructors and
 * hands it to the plugin's own PluginServer. Control API (127.0.0.1 only): /open?path=FILE  /status  /quit
 * usage: java -Djava.awt.headless=true -cp jadx-all.jar:jadx-ai-mcp.jar:. JadxHeadlessMcp [pluginPort] [controlPort] [file]
 */
public class JadxHeadlessMcp {
    static final sun.misc.Unsafe U;
    static {
        try { Field f = sun.misc.Unsafe.class.getDeclaredField("theUnsafe"); f.setAccessible(true); U = (sun.misc.Unsafe) f.get(null); }
        catch (Exception e) { throw new RuntimeException(e); }
    }
    static Object alloc(Class<?> c) throws Exception { return U.allocateInstance(c); }
    static void set(Object o, String name, Object v) throws Exception {
        for (Class<?> c = o.getClass(); c != null; c = c.getSuperclass()) {
            try { Field f = c.getDeclaredField(name); f.setAccessible(true); f.set(o, v); return; }
            catch (NoSuchFieldException ignore) { }
        }
        throw new NoSuchFieldException(name);
    }

    static int pluginPort = 8650;
    static MainWindow window;
    static JadxWrapper wrapper;
    static PluginServer server;
    static String current = "";

    static synchronized String open(String path) throws Exception {
        File file = new File(path);
        if (!file.isFile()) throw new IllegalArgumentException("not a file: " + path);
        if (server != null) { server.stop(); server = null; }
        JadxDecompiler old = wrapper == null ? null : (JadxDecompiler) get(wrapper, "decompiler");
        if (old != null) { try { old.close(); } catch (Throwable t) { } }

        if (window == null) {
            window = (MainWindow) alloc(MainWindow.class);
            wrapper = (JadxWrapper) alloc(JadxWrapper.class);
            JadxProject project = (JadxProject) alloc(JadxProject.class);
            set(wrapper, "mainWindow", window);
            set(window, "wrapper", wrapper);
            set(window, "project", project);
            jadx.gui.settings.JadxSettings settings = (jadx.gui.settings.JadxSettings) alloc(jadx.gui.settings.JadxSettings.class);
            set(settings, "settingsData", new jadx.gui.settings.JadxSettingsData());
            set(settings, "dataWriteSync", new Object());
            set(window, "settings", settings);
            set(project, "mainWindow", window);
            set(project, "data", new jadx.gui.settings.data.ProjectData());
            set(window, "events", new JadxGuiEventsImpl());
            // GUI's RenameService needs the BackgroundExecutor and pops Swing dialogs on errors; do the same job without UI
            ((JadxGuiEventsImpl) get(window, "events")).global().addListener(jadx.api.plugins.events.JadxEvents.NODE_RENAMED_BY_USER, JadxHeadlessMcp::onRename);
        }
        // one JadxCodeData shared by decompiler args and project: comments/renames mutate it, reloadCodeData() re-applies it
        jadx.api.data.impl.JadxCodeData codeData = new jadx.api.data.impl.JadxCodeData();
        ((jadx.gui.settings.data.ProjectData) get(get(window, "project"), "data")).setCodeData(codeData);
        JadxArgs args = new JadxArgs();
        args.setInputFile(file);
        args.setCodeData(codeData);
        args.setSkipResources(false);
        args.setThreadsCount(Math.max(2, Runtime.getRuntime().availableProcessors() / 2));
        JadxDecompiler dec = new JadxDecompiler(args);
        dec.load();

        set(wrapper, "decompiler", dec);
        set(window, "cacheObject", new CacheObject(wrapper)); // drop stale node cache from a previous file
        current = file.getAbsolutePath();
        server = new PluginServer(window, pluginPort);
        startLoopbackOnly(server, pluginPort);
        return current;
    }
    static synchronized void onRename(jadx.api.plugins.events.types.NodeRenamedByUser ev) {
        try {
            JadxDecompiler dec = (JadxDecompiler) get(wrapper, "decompiler");
            jadx.api.JavaNode jn = dec.getJavaNodeByRef(ev.getNode());
            jadx.gui.treemodel.JRenameNode rn = (jadx.gui.treemodel.JRenameNode) window.getCacheObject().getNodeCache().makeFrom(jn);
            jadx.api.data.impl.JadxCodeData cd = window.getProject().getCodeData();
            java.util.Set<jadx.api.data.ICodeRename> set = new java.util.HashSet<>(cd.getRenames());
            jadx.api.data.ICodeRename r = rn.buildCodeRename(ev.getNewName(), set);
            set.remove(r);
            if (!ev.isResetName() && !ev.getNewName().isEmpty()) set.add(r); else rn.removeAlias();
            java.util.List<jadx.api.data.ICodeRename> list = new java.util.ArrayList<>(set);
            java.util.Collections.sort(list);
            cd.setRenames(list);
            wrapper.reloadCodeData();
        } catch (Throwable t) { System.err.println("rename failed: " + t); t.printStackTrace(); }
    }
    /** PluginServer.start() binds every interface (*:port) with no auth; do the same steps but on 127.0.0.1 only. */
    static void startLoopbackOnly(PluginServer ps, int port) throws Exception {
        com.zin.jadxaimcp.deps.javalin.Javalin app = com.zin.jadxaimcp.deps.javalin.Javalin.create(c -> { c.showJavalinBanner = false; }).start("127.0.0.1", port);
        set(ps, "app", app);
        java.lang.reflect.Method m = PluginServer.class.getDeclaredMethod("registerRoutes");
        m.setAccessible(true); m.invoke(ps);
        set(ps, "isRunning", true);
    }
    static Object get(Object o, String name) throws Exception {
        for (Class<?> c = o.getClass(); c != null; c = c.getSuperclass()) {
            try { Field f = c.getDeclaredField(name); f.setAccessible(true); return f.get(o); }
            catch (NoSuchFieldException ignore) { }
        }
        throw new NoSuchFieldException(name);
    }

    public static void main(String[] a) throws Exception {
        jadx.gui.utils.NLS.setLocale(new jadx.gui.utils.LangLocale("en", "US"));
        pluginPort = a.length > 0 ? Integer.parseInt(a[0]) : 8650;
        int control = a.length > 1 ? Integer.parseInt(a[1]) : 8652;
        HttpServer http = HttpServer.create(new InetSocketAddress(InetAddress.getLoopbackAddress(), control), 0);
        http.createContext("/status", ex -> reply(ex, 200, "{\"file\":\"" + current.replace("\\", "\\\\").replace("\"", "\\\"") + "\",\"plugin_port\":" + pluginPort + "}"));
        http.createContext("/open", ex -> {
            try {
                String q = ex.getRequestURI().getRawQuery();
                String p = null;
                if (q != null) for (String kv : q.split("&")) if (kv.startsWith("path=")) p = URLDecoder.decode(kv.substring(5), StandardCharsets.UTF_8);
                if (p == null) { reply(ex, 400, "missing path"); return; }
                reply(ex, 200, "opened " + open(p));
            } catch (Throwable t) { reply(ex, 500, String.valueOf(t)); }
        });
        http.createContext("/quit", ex -> { reply(ex, 200, "bye"); new Thread(() -> System.exit(0)).start(); });
        http.start();
        if (a.length > 2) System.out.println("opened " + open(a[2]));
        System.out.println("JADX headless ready: plugin http://127.0.0.1:" + pluginPort + " control http://127.0.0.1:" + control);
        System.out.flush();
        Runtime.getRuntime().addShutdownHook(new Thread(() -> { try { if (server != null) server.stop(); } catch (Throwable t) { } }));
        Thread.currentThread().join();
    }
    static void reply(com.sun.net.httpserver.HttpExchange ex, int code, String body) throws java.io.IOException {
        byte[] b = body.getBytes(StandardCharsets.UTF_8);
        ex.sendResponseHeaders(code, b.length); ex.getResponseBody().write(b); ex.close();
    }
}
