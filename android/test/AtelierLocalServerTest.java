package studio.lport.atelier;

import java.io.*;
import java.net.*;
import java.net.http.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.time.Duration;
import java.util.*;

public class AtelierLocalServerTest {
    private static Path resolveAssetsRoot() {
        String override = System.getProperty("atelier.assets", System.getenv("ATELIER_ASSETS"));
        if (override != null && !override.isBlank()) return Paths.get(override);
        Path fromRepo = Paths.get("android/assets");
        return Files.isDirectory(fromRepo) ? fromRepo : Paths.get("assets");
    }

    public static void main(String[] args) throws Exception {
        Path assetsRoot = resolveAssetsRoot();
        LocalServer.AssetSource source = path -> Files.newInputStream(assetsRoot.resolve(path));
        LocalServer server = new LocalServer(source, "http://127.0.0.1:5001", 18765);
        int port = server.start();
        String base = "http://127.0.0.1:" + port;
        System.out.println("local=" + base);

        HttpClient client = HttpClient.newBuilder()
                .connectTimeout(Duration.ofSeconds(5))
                .followRedirects(HttpClient.Redirect.NEVER)
                .build();

        check(client, base + "/", 200, "text/html");
        check(client, base + "/agent", 200, "text/html");
        check(client, base + "/assets/index-C31EdTdP.js", 200, "application/javascript");
        check(client, base + "/agent-lilune.png", 200, "image/png");

        HttpResponse<String> health = client.send(
                HttpRequest.newBuilder(URI.create(base + "/api/health")).GET().build(),
                HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
        System.out.println("api/health status=" + health.statusCode() + " body=" + health.body().substring(0, Math.min(80, health.body().length())));
        if (health.statusCode() != 200 || !health.body().contains("blueprints")) throw new AssertionError("health proxy failed");

        sseTest();
        postTest();
        server.stop();
        System.out.println("ALL OK");
    }

    private static void check(HttpClient client, String url, int status, String type) throws Exception {
        HttpResponse<byte[]> res = client.send(HttpRequest.newBuilder(URI.create(url)).GET().build(),
                HttpResponse.BodyHandlers.ofByteArray());
        System.out.println(url + " -> " + res.statusCode() + " " + res.headers().firstValue("content-type").orElse(""));
        if (res.statusCode() != status) throw new AssertionError("status " + url);
        String ct = res.headers().firstValue("content-type").orElse("");
        if (!ct.startsWith(type)) throw new AssertionError("type " + url + " " + ct);
        if (res.body().length == 0) throw new AssertionError("empty " + url);
    }

    private static void sseTest() throws Exception {
        final ServerSocket backend = new ServerSocket(0, 10, InetAddress.getByName("127.0.0.1"));
        Thread t = new Thread(() -> {
            try (Socket s = backend.accept();
                 InputStream in = s.getInputStream();
                 OutputStream out = s.getOutputStream()) {
                BufferedReader r = new BufferedReader(new InputStreamReader(in, StandardCharsets.UTF_8));
                String line;
                while ((line = r.readLine()) != null && !line.isEmpty()) {}
                out.write("HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nCache-Control: no-cache\r\nConnection: close\r\n\r\n".getBytes(StandardCharsets.UTF_8));
                out.flush();
                out.write("data: one\n\n".getBytes(StandardCharsets.UTF_8)); out.flush();
                Thread.sleep(600);
                out.write("data: two\n\n".getBytes(StandardCharsets.UTF_8)); out.flush();
            } catch (Exception e) {
                e.printStackTrace();
            }
        });
        t.setDaemon(true); t.start();

        LocalServer.AssetSource source = path -> Files.newInputStream(resolveAssetsRoot().resolve(path));
        LocalServer sse = new LocalServer(source, "http://127.0.0.1:" + backend.getLocalPort(), 18766);
        int ssePort = sse.start();
        HttpClient client = HttpClient.newHttpClient();
        HttpResponse<InputStream> res = client.send(
                HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + ssePort + "/api/v1/dsh/stream"))
                        .header("Content-Type", "application/json")
                        .POST(HttpRequest.BodyPublishers.ofString("{}"))
                        .build(),
                HttpResponse.BodyHandlers.ofInputStream());
        System.out.println("sse status=" + res.statusCode() + " ct=" + res.headers().firstValue("content-type").orElse("") + " te=" + res.headers().firstValue("transfer-encoding").orElse(""));
        if (res.statusCode() != 200) throw new AssertionError("sse status");
        if (!res.headers().firstValue("content-type").orElse("").startsWith("text/event-stream")) throw new AssertionError("sse type");
        try (BufferedReader br = new BufferedReader(new InputStreamReader(res.body(), StandardCharsets.UTF_8))) {
            String l1 = br.readLine(); String l2 = br.readLine(); String l3 = br.readLine(); String l4 = br.readLine();
            System.out.println("sse lines=" + l1 + "|" + l2 + "|" + l3 + "|" + l4);
            if (!"data: one".equals(l1) || !"data: two".equals(l3)) throw new AssertionError("sse content");
        }
        sse.stop();
        backend.close();
    }

    private static void postTest() throws Exception {
        final ServerSocket backend = new ServerSocket(0, 10, InetAddress.getByName("127.0.0.1"));
        Thread t = new Thread(() -> {
            try (Socket s = backend.accept();
                 InputStream in = s.getInputStream();
                 OutputStream out = s.getOutputStream()) {
                BufferedReader r = new BufferedReader(new InputStreamReader(in, StandardCharsets.UTF_8));
                String request = r.readLine();
                String line;
                int contentLength = 0;
                while ((line = r.readLine()) != null && !line.isEmpty()) {
                    if (line.toLowerCase(Locale.ROOT).startsWith("content-length:")) {
                        contentLength = Integer.parseInt(line.substring(line.indexOf(':') + 1).trim());
                    }
                }
                StringBuilder body = new StringBuilder();
                for (int i = 0; i < contentLength; i++) body.append((char) r.read());
                String response = "method=" + request.split(" ")[0] + " body=" + body;
                out.write(("HTTP/1.1 200 OK\r\nContent-Type: text/plain; charset=utf-8\r\nContent-Length: "
                        + response.getBytes(StandardCharsets.UTF_8).length + "\r\nConnection: close\r\n\r\n").getBytes(StandardCharsets.UTF_8));
                out.write(response.getBytes(StandardCharsets.UTF_8));
                out.flush();
            } catch (Exception e) {
                e.printStackTrace();
            }
        });
        t.setDaemon(true); t.start();

        LocalServer.AssetSource source = path -> Files.newInputStream(resolveAssetsRoot().resolve(path));
        LocalServer proxy = new LocalServer(source, "http://127.0.0.1:" + backend.getLocalPort(), 18767);
        int port = proxy.start();
        HttpClient client = HttpClient.newHttpClient();
        HttpResponse<String> res = client.send(
                HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + "/api/echo"))
                        .header("Content-Type", "application/json")
                        .POST(HttpRequest.BodyPublishers.ofString("{\"x\":1}"))
                        .build(),
                HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
        System.out.println("post status=" + res.statusCode() + " body=" + res.body());
        if (res.statusCode() != 200 || !res.body().contains("POST body={\"x\":1}")) throw new AssertionError("post body failed");
        proxy.stop();
        backend.close();
    }
}
