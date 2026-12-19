package studio.lport.atelier;

import android.app.Activity;
import android.app.DownloadManager;
import android.content.Context;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Insets;
import android.graphics.drawable.ColorDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.text.InputType;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.webkit.CookieManager;
import android.webkit.DownloadListener;
import android.webkit.URLUtil;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import java.io.File;

/**
 * Atelier 独立包入口：应用内自带 Python/Flask 后端与 dsh 引擎，
 * WebView 走本地 LocalServer（静态资源 + /api 反代到本机 Flask）。
 */
public class MainActivity extends Activity {
    private static final int LOCAL_HTTP_PORT = 18765;
    private static final int BACKEND_HTTP_PORT = 18766;
    private static final int REQ_FILE_PICKER = 1001;
    private static final int BG = 0xFF151224;
    private static final int PAPER = 0xFFFBF8F4;
    private static final int TEXT = 0xFFF5F1EA;
    private static final int MUTED = 0xFFA9A2BF;

    private WebView webView;
    private TextView statusView;
    private LocalServer localServer;
    private int localPort = -1;
    private boolean loaded = false;
    private long startedAt = 0;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private ValueCallback<Uri[]> pendingFileCallback;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        Window window = getWindow();
        window.setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);
        if (Build.VERSION.SDK_INT >= 30) {
            window.setDecorFitsSystemWindows(false);
            window.setBackgroundDrawable(new ColorDrawable(PAPER));
        } else {
            window.setStatusBarColor(PAPER);
            window.setNavigationBarColor(PAPER);
            window.getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR);
        }

        FrameLayout content = new FrameLayout(this);
        content.setBackgroundColor(PAPER);
        if (Build.VERSION.SDK_INT >= 30) {
            // Android 15 强制 edge-to-edge：自己吃掉状态栏/导航栏/输入法 inset，
            // 让 WebView 落在安全区内，同时横竖屏、刘海和键盘弹出都不遮内容。
            content.setOnApplyWindowInsetsListener((v, insets) -> {
                Insets barsInsets = insets.getInsets(
                        WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                Insets ime = insets.getInsets(WindowInsets.Type.ime());
                v.setPadding(barsInsets.left, barsInsets.top, barsInsets.right,
                        Math.max(barsInsets.bottom, ime.bottom));
                return WindowInsets.CONSUMED;
            });
        }
        webView = buildWebView();
        webView.setVisibility(View.INVISIBLE);
        content.addView(webView, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        statusView = new TextView(this);
        statusView.setTextColor(TEXT);
        statusView.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        statusView.setGravity(Gravity.CENTER);
        statusView.setPadding(dp(28), dp(28), dp(28), dp(28));
        statusView.setText("正在启动本地后端…\n首次启动会解压内置引擎，请稍候。");
        content.addView(statusView, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT, Gravity.CENTER));
        setContentView(content);
        if (Build.VERSION.SDK_INT >= 30) {
            // DecorView 在 setContentView 之后才挂到 Window 上；此前调 window.getInsetsController()
            // 会走 PhoneWindow → mDecor 为空直接 NPE（Android 16 实测）。所以栏色放到这里设。
            WindowInsetsController bars = window.getDecorView().getWindowInsetsController();
            if (bars != null) {
                int light = WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS
                        | WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
                bars.setSystemBarsAppearance(light, light);
            }
        }

        startedAt = System.currentTimeMillis();
        Intent svc = new Intent(this, AtelierService.class);
        if (Build.VERSION.SDK_INT >= 26) startForegroundService(svc);
        else startService(svc);
        pollBoot();
    }

    private void pollBoot() {
        if (isFinishing()) return;
        String st = AtelierBoot.state();
        if ("ready".equals(st)) {
            openLocal();
            return;
        }
        if ("error".equals(st)) {
            String msg = AtelierBoot.error();
            if (msg != null && msg.length() > 1800) msg = msg.substring(msg.length() - 1800);
            statusView.setText("本地后端启动失败\n\n" + msg + "\n\n日志：" + new File(getFilesDir(), "atelier-boot.log"));
            return;
        }
        long elapsed = (System.currentTimeMillis() - startedAt) / 1000;
        statusView.setText("正在启动本地后端… " + elapsed + "s\n首次启动会解压内置引擎，请稍候。");
        handler.postDelayed(this::pollBoot, 400);
    }

    private void openLocal() {
        if (loaded) return;
        loaded = true;
        try {
            localServer = new LocalServer(getAssets()::open,
                    "http://127.0.0.1:" + BACKEND_HTTP_PORT, LOCAL_HTTP_PORT);
            localPort = localServer.start();
        } catch (Exception e) {
            statusView.setText("本地页面服务启动失败：" + e.getMessage());
            return;
        }
        statusView.setVisibility(View.GONE);
        webView.setVisibility(View.VISIBLE);
        webView.loadUrl("http://127.0.0.1:" + localPort + "/");
    }

    private WebView buildWebView() {
        WebView view = new WebView(this);
        view.setBackgroundColor(BG);
        WebSettings settings = view.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setDatabaseEnabled(true);
        settings.setLoadWithOverviewMode(true);
        settings.setUseWideViewPort(true);
        settings.setSupportZoom(false);
        settings.setBuiltInZoomControls(false);
        settings.setDisplayZoomControls(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_ALWAYS_ALLOW);
        settings.setMediaPlaybackRequiresUserGesture(false);
        settings.setCacheMode(WebSettings.LOAD_DEFAULT);
        settings.setUserAgentString(settings.getUserAgentString() + " AtelierFull/1.0.0");

        CookieManager.getInstance().setAcceptCookie(true);
        CookieManager.getInstance().setAcceptThirdPartyCookies(view, true);

        view.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest request) {
                Uri uri = request.getUrl();
                String scheme = uri.getScheme();
                if ("http".equals(scheme) || "https".equals(scheme)) return false;
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, uri));
                } catch (Exception ignored) {
                }
                return true;
            }

            @Override
            public void onReceivedError(WebView v, WebResourceRequest request, WebResourceError error) {
                if (request.isForMainFrame()) {
                    Toast.makeText(MainActivity.this, "本地后端连接中断，请重新打开应用",
                            Toast.LENGTH_LONG).show();
                }
            }
        });

        view.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> callback,
                                             FileChooserParams params) {
                pendingFileCallback = callback;
                Intent intent = new Intent(Intent.ACTION_GET_CONTENT);
                intent.addCategory(Intent.CATEGORY_OPENABLE);
                intent.setType("*/*");
                if (params != null && params.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE) {
                    intent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
                }
                try {
                    startActivityForResult(Intent.createChooser(intent, "选择文件"), REQ_FILE_PICKER);
                } catch (Exception e) {
                    pendingFileCallback = null;
                    return false;
                }
                return true;
            }
        });

        view.setDownloadListener(new DownloadListener() {
            @Override
            public void onDownloadStart(String url, String userAgent, String contentDisposition,
                                        String mimeType, long contentLength) {
                try {
                    DownloadManager.Request request = new DownloadManager.Request(Uri.parse(url));
                    request.setMimeType(mimeType);
                    String cookie = CookieManager.getInstance().getCookie(url);
                    if (cookie != null) request.addRequestHeader("Cookie", cookie);
                    request.addRequestHeader("User-Agent", userAgent);
                    String fileName = URLUtil.guessFileName(url, contentDisposition, mimeType);
                    request.setTitle(fileName);
                    request.setNotificationVisibility(
                            DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
                    request.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, fileName);
                    DownloadManager manager = (DownloadManager) getSystemService(Context.DOWNLOAD_SERVICE);
                    manager.enqueue(request);
                    Toast.makeText(MainActivity.this, "已开始下载", Toast.LENGTH_SHORT).show();
                } catch (Exception e) {
                    Toast.makeText(MainActivity.this, "下载失败", Toast.LENGTH_SHORT).show();
                }
            }
        });
        return view;
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode == REQ_FILE_PICKER) {
            if (pendingFileCallback == null) return;
            Uri[] results = null;
            if (resultCode == RESULT_OK && data != null) {
                if (data.getClipData() != null) {
                    int count = data.getClipData().getItemCount();
                    results = new Uri[count];
                    for (int i = 0; i < count; i++) {
                        results[i] = data.getClipData().getItemAt(i).getUri();
                    }
                } else if (data.getData() != null) {
                    results = new Uri[]{data.getData()};
                }
            }
            pendingFileCallback.onReceiveValue(results);
            pendingFileCallback = null;
            return;
        }
        super.onActivityResult(requestCode, resultCode, data);
    }

    @Override
    public void onBackPressed() {
        if (webView != null && webView.getVisibility() == View.VISIBLE && webView.canGoBack()) {
            webView.goBack();
            return;
        }
        super.onBackPressed();
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (webView != null) webView.onResume();
    }

    @Override
    protected void onPause() {
        if (webView != null) webView.onPause();
        CookieManager.getInstance().flush();
        super.onPause();
    }

    @Override
    protected void onDestroy() {
        handler.removeCallbacksAndMessages(null);
        if (localServer != null) {
            localServer.stop();
            localServer = null;
        }
        if (isFinishing()) stopService(new Intent(this, AtelierService.class));
        if (webView != null) {
            webView.destroy();
            webView = null;
        }
        super.onDestroy();
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }
}
