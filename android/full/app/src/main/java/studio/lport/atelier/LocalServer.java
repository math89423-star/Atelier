package studio.lport.atelier;

import java.io.BufferedInputStream;
import java.io.BufferedOutputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.net.URL;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * 本地 HTTP 端点：把 APK 里的 dist 静态资源发出去，并把 /api 反代到 Atelier Flask。
 * WebView 只看到 http://127.0.0.1:<port>/，因此前端的相对 /api、图片和 SSE 都不用改。
 *
 * 只依赖 Java 标准库（AssetSource 由 Android 侧注入），方便在桌面 JVM 上做代理回归。
 */
final class LocalServer implements Runnable {

    interface AssetSource {
        InputStream open(String path) throws IOException;
    }

    private final AssetSource assets;
    private final int requestedPort;
    private volatile String backendBase;
    private ServerSocket serverSocket;
    private Thread acceptThread;
    private volatile boolean running;
    private int port = -1;

    LocalServer(AssetSource assets, String backendBase) {
        this(assets, backendBase, LOCAL_PORT);
    }

    LocalServer(AssetSource assets, String backendBase, int requestedPort) {
        this.assets = assets;
        this.backendBase = stripSlash(backendBase);
        this.requestedPort = requestedPort;
    }

    private static final int LOCAL_PORT = 18765;

    synchronized int start() throws IOException {
        if (running) return port;
        // 固定端口很重要：WebView 的 localStorage、项目 id 和登录态都按 origin 隔离，
        // 每次启动换随机端口会把它们全部丢掉。
        serverSocket = new ServerSocket();
        serverSocket.setReuseAddress(true);
        serverSocket.bind(new InetSocketAddress(InetAddress.getByName("127.0.0.1"), requestedPort), 64);
        port = requestedPort;
        running = true;
        acceptThread = new Thread(this, "atelier-local-http");
        acceptThread.setDaemon(true);
        acceptThread.start();
        return port;
    }

    synchronized void stop() {
        running = false;
        if (serverSocket != null) {
            try { serverSocket.close(); } catch (IOException ignored) {}
            serverSocket = null;
        }
        acceptThread = null;
    }

    int getPort() { return port; }

    void setBackendBase(String backendBase) {
        this.backendBase = stripSlash(backendBase);
    }

    private static String stripSlash(String value) {
        if (value == null) return "";
        String v = value.trim();
        while (v.endsWith("/")) v = v.substring(0, v.length() - 1);
        return v;
    }

    @Override
    public void run() {
        while (running) {
            try {
                Socket client = serverSocket.accept();
                Thread worker = new Thread(() -> handle(client), "atelier-http-client");
                worker.setDaemon(true);
                worker.start();
            } catch (IOException e) {
                if (running) {
                    // 端口被关闭或系统回收：继续等下一次；真退出时 running 已经是 false。
                    continue;
                }
            }
        }
    }

    private void handle(Socket socket) {
        try (Socket client = socket) {
            client.setSoTimeout(30000);
            InputStream in = new BufferedInputStream(socket.getInputStream());
            OutputStream out = new BufferedOutputStream(socket.getOutputStream());

            String requestLine = readLine(in);
            if (requestLine == null || requestLine.isEmpty()) return;
            String[] parts = requestLine.split(" ");
            if (parts.length < 2) return;

            String method = parts[0].toUpperCase(Locale.ROOT);
            String rawPath = parts[1];
            String path = rawPath;
            int queryIndex = path.indexOf('?');
            if (queryIndex >= 0) path = path.substring(0, queryIndex);

            Map<String, String> headers = new LinkedHashMap<>();
            String line;
            while ((line = readLine(in)) != null && !line.isEmpty()) {
                int colon = line.indexOf(':');
                if (colon > 0) {
                    headers.put(line.substring(0, colon).trim().toLowerCase(Locale.ROOT),
                            line.substring(colon + 1).trim());
                }
            }

            byte[] body = readBody(in, headers);
            if ("/api".equals(path) || path.startsWith("/api/")) {
                proxyApi(path + (queryIndex >= 0 ? rawPath.substring(queryIndex) : ""), method, headers, body, out);
            } else if ("OPTIONS".equals(method)) {
                writeResponse(out, 204, "No Content", null, null, new byte[0], method);
            } else {
                serveAsset(path, method, out);
            }
        } catch (Exception ignored) {
            // WebView 断开、后端中断或客户端取消都不应该影响下一次请求。
        }
    }

    private void serveAsset(String path, String method, OutputStream out) throws IOException {
        String rel = path;
        if (rel.startsWith("/")) rel = rel.substring(1);
        rel = URLDecoder.decode(rel, StandardCharsets.UTF_8.name());
        if (rel.isEmpty()) rel = "index.html";
        if (rel.contains("..") || rel.contains("\\")) {
            writeResponse(out, 400, "Bad Request", "text/plain; charset=utf-8", null,
                    "bad path".getBytes(StandardCharsets.UTF_8), method);
            return;
        }

        byte[] bytes;
        try {
            bytes = readAsset("dist/" + rel);
        } catch (IOException missing) {
            // SPA 的 /agent、/project/... 都回 index.html；Vue Router 自己解析路由。
            bytes = readAsset("dist/index.html");
            rel = "index.html";
        }

        writeResponse(out, 200, "OK", contentType(rel), null, bytes, method);
    }

    private byte[] readAsset(String path) throws IOException {
        try (InputStream is = assets.open(path);
             ByteArrayOutputStream os = new ByteArrayOutputStream()) {
            byte[] buf = new byte[8192];
            int n;
            while ((n = is.read(buf)) != -1) os.write(buf, 0, n);
            return os.toByteArray();
        }
    }

    private void proxyApi(String pathWithQuery, String method, Map<String, String> headers,
                          byte[] body, OutputStream out) throws IOException {
        String base = stripSlash(backendBase);
        URL url = new URL(base + pathWithQuery);
        HttpURLConnection conn = (HttpURLConnection) url.openConnection();
        conn.setRequestMethod(method);
        conn.setConnectTimeout(15000);
        conn.setReadTimeout(0);
        conn.setInstanceFollowRedirects(false);
        conn.setDoInput(true);

        copyHeader(conn, headers, "accept");
        copyHeader(conn, headers, "accept-language");
        copyHeader(conn, headers, "content-type");
        copyHeader(conn, headers, "authorization");
        copyHeader(conn, headers, "cookie");
        copyHeader(conn, headers, "user-agent");
        copyHeader(conn, headers, "x-requested-with");
        // 登录后所有写请求都要带 CSRF；本地代理不转发就会 403。
        copyHeader(conn, headers, "x-csrf-token");
        copyHeader(conn, headers, "range");
        conn.setRequestProperty("Accept-Encoding", "identity");

        if (body.length > 0) {
            conn.setDoOutput(true);
            conn.setFixedLengthStreamingMode(body.length);
            try (OutputStream request = conn.getOutputStream()) {
                request.write(body);
            }
        }

        int status = conn.getResponseCode();
        InputStream response = status >= 400 ? conn.getErrorStream() : conn.getInputStream();
        String contentLength = conn.getHeaderField("Content-Length");
        String contentType = conn.getContentType();
        if (contentType == null) contentType = "application/octet-stream";
        String transferEncoding = contentLength == null ? "chunked" : null;

        writeHead(out, status, reason(status), contentType, contentLength, transferEncoding);
        copyHeaderLine(out, "Content-Disposition", conn.getHeaderField("Content-Disposition"));
        copyHeaderLine(out, "Content-Encoding", conn.getHeaderField("Content-Encoding"));
        copyHeaderLine(out, "Cache-Control", conn.getHeaderField("Cache-Control"));
        copyHeaderLine(out, "ETag", conn.getHeaderField("ETag"));
        copyHeaderLine(out, "Last-Modified", conn.getHeaderField("Last-Modified"));
        copyHeaderLine(out, "Accept-Ranges", conn.getHeaderField("Accept-Ranges"));
        copyHeaderLine(out, "Content-Range", conn.getHeaderField("Content-Range"));
        copyHeaderLine(out, "Location", conn.getHeaderField("Location"));
        List<String> cookies = conn.getHeaderFields().get("Set-Cookie");
        if (cookies != null) {
            for (String cookie : cookies) {
                // 本地页面走 http://127.0.0.1，Secure Cookie 会被 WebView 丢；
                // 上游仍是 HTTPS，回环到本地服务这一段去掉 Secure 才能把会话带回来。
                copyHeaderLine(out, "Set-Cookie", cookie.replaceAll("(?i);\\s*Secure", ""));
            }
        }
        out.write("\r\n".getBytes(StandardCharsets.UTF_8));

        if (!"HEAD".equals(method) && response != null) {
            if (transferEncoding != null) {
                byte[] buf = new byte[8192];
                int n;
                while ((n = response.read(buf)) != -1) {
                    out.write((Integer.toHexString(n) + "\r\n").getBytes(StandardCharsets.UTF_8));
                    out.write(buf, 0, n);
                    out.write("\r\n".getBytes(StandardCharsets.UTF_8));
                    out.flush();
                }
                out.write("0\r\n\r\n".getBytes(StandardCharsets.UTF_8));
            } else {
                copyStream(response, out);
            }
        }
        out.flush();
    }

    private void copyHeader(HttpURLConnection conn, Map<String, String> headers, String key) {
        String value = headers.get(key);
        if (value != null && !value.isEmpty()) conn.setRequestProperty(key, value);
    }

    private void copyHeaderLine(OutputStream out, String name, String value) throws IOException {
        if (value != null && !value.isEmpty()) {
            out.write((name + ": " + value + "\r\n").getBytes(StandardCharsets.UTF_8));
        }
    }

    private void writeResponse(OutputStream out, int status, String reason, String contentType,
                               String contentLength, byte[] body, String method) throws IOException {
        writeHead(out, status, reason, contentType, body == null ? null : String.valueOf(body.length), null);
        out.write("\r\n".getBytes(StandardCharsets.UTF_8));
        if (!"HEAD".equals(method) && body != null && body.length > 0) out.write(body);
        out.flush();
    }

    private void writeHead(OutputStream out, int status, String reason, String contentType,
                           String contentLength, String transferEncoding) throws IOException {
        out.write(("HTTP/1.1 " + status + " " + reason + "\r\n").getBytes(StandardCharsets.UTF_8));
        if (contentType != null) {
            out.write(("Content-Type: " + contentType + "\r\n").getBytes(StandardCharsets.UTF_8));
        }
        if (contentLength != null && !"chunked".equals(transferEncoding)) {
            out.write(("Content-Length: " + contentLength + "\r\n").getBytes(StandardCharsets.UTF_8));
        }
        if ("chunked".equals(transferEncoding)) {
            out.write("Transfer-Encoding: chunked\r\n".getBytes(StandardCharsets.UTF_8));
        }
        out.write("Connection: close\r\n".getBytes(StandardCharsets.UTF_8));
    }

    private String contentType(String path) {
        String lower = path.toLowerCase(Locale.ROOT);
        if (lower.endsWith(".html") || lower.equals("index.html")) return "text/html; charset=utf-8";
        if (lower.endsWith(".js") || lower.endsWith(".mjs")) return "application/javascript; charset=utf-8";
        if (lower.endsWith(".css")) return "text/css; charset=utf-8";
        if (lower.endsWith(".json")) return "application/json; charset=utf-8";
        if (lower.endsWith(".png")) return "image/png";
        if (lower.endsWith(".jpg") || lower.endsWith(".jpeg")) return "image/jpeg";
        if (lower.endsWith(".webp")) return "image/webp";
        if (lower.endsWith(".svg")) return "image/svg+xml";
        if (lower.endsWith(".ico")) return "image/x-icon";
        if (lower.endsWith(".woff2")) return "font/woff2";
        if (lower.endsWith(".woff")) return "font/woff";
        if (lower.endsWith(".ttf")) return "font/ttf";
        if (lower.endsWith(".mp4")) return "video/mp4";
        if (lower.endsWith(".webm")) return "video/webm";
        if (lower.endsWith(".txt") || lower.endsWith(".md")) return "text/plain; charset=utf-8";
        return "application/octet-stream";
    }

    private byte[] readBody(InputStream in, Map<String, String> headers) throws IOException {
        String transferEncoding = headers.get("transfer-encoding");
        if (transferEncoding != null && transferEncoding.toLowerCase(Locale.ROOT).contains("chunked")) {
            ByteArrayOutputStream os = new ByteArrayOutputStream();
            while (true) {
                String sizeLine = readLine(in);
                if (sizeLine == null) break;
                int semicolon = sizeLine.indexOf(';');
                int size = Integer.parseInt((semicolon >= 0 ? sizeLine.substring(0, semicolon) : sizeLine).trim(), 16);
                if (size == 0) {
                    readLine(in);
                    break;
                }
                byte[] chunk = new byte[size];
                int read = 0;
                while (read < size) {
                    int n = in.read(chunk, read, size - read);
                    if (n < 0) break;
                    read += n;
                }
                os.write(chunk, 0, read);
                readLine(in);
            }
            return os.toByteArray();
        }
        int length = 0;
        try {
            String raw = headers.get("content-length");
            if (raw != null) length = Integer.parseInt(raw.trim());
        } catch (NumberFormatException ignored) {}
        if (length <= 0) return new byte[0];
        byte[] body = new byte[length];
        int read = 0;
        while (read < length) {
            int n = in.read(body, read, length - read);
            if (n < 0) break;
            read += n;
        }
        return body;
    }

    private void copyStream(InputStream in, OutputStream out) throws IOException {
        byte[] buffer = new byte[8192];
        int n;
        while ((n = in.read(buffer)) != -1) {
            out.write(buffer, 0, n);
            out.flush();
        }
    }

    private String readLine(InputStream in) throws IOException {
        int b;
        StringBuilder sb = new StringBuilder(128);
        while ((b = in.read()) != -1) {
            if (b == '\n') return sb.toString();
            if (b != '\r') sb.append((char) b);
        }
        return sb.length() == 0 ? null : sb.toString();
    }

    private String reason(int status) {
        switch (status) {
            case 200: return "OK";
            case 201: return "Created";
            case 204: return "No Content";
            case 301: return "Moved Permanently";
            case 302: return "Found";
            case 304: return "Not Modified";
            case 400: return "Bad Request";
            case 401: return "Unauthorized";
            case 403: return "Forbidden";
            case 404: return "Not Found";
            case 405: return "Method Not Allowed";
            case 409: return "Conflict";
            case 413: return "Payload Too Large";
            case 422: return "Unprocessable Entity";
            case 429: return "Too Many Requests";
            case 500: return "Internal Server Error";
            case 502: return "Bad Gateway";
            case 503: return "Service Unavailable";
            default: return "";
        }
    }
}
