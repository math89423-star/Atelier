package studio.lport.atelier;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.DownloadManager;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.os.Environment;
import android.text.InputType;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowManager;
import android.view.inputmethod.EditorInfo;
import android.webkit.CookieManager;
import android.webkit.DownloadListener;
import android.webkit.URLUtil;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebChromeClient.FileChooserParams;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.EditText;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

public class MainActivity extends Activity {

    private static final String PREFS = "atelier_shell";
    private static final String KEY_SERVER = "server_url";
    private static final String DEFAULT_SERVER = "http://10.0.2.2:5001";
    private static final int REQ_FILE_PICKER = 1001;

    private static final int BG = 0xFF151224;
    private static final int PANEL = 0xFF1D1932;
    private static final int FIELD = 0xFF282342;
    private static final int TEXT = 0xFFF5F1EA;
    private static final int MUTED = 0xFFA9A2BF;
    private static final int ACCENT = 0xFFE3C49B;
    private static final int BORDER = 0xFF3A3358;

    private SharedPreferences prefs;
    private LinearLayout root;
    private LinearLayout topBar;
    private ScrollView setupScroll;
    private LinearLayout setupPanel;
    private EditText serverInput;
    private WebView webView;
    private LocalServer localServer;
    private int localPort = -1;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        prefs = getSharedPreferences(PREFS, MODE_PRIVATE);

        Window window = getWindow();
        window.setStatusBarColor(BG);
        window.setNavigationBarColor(BG);
        window.setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);

        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(BG);
        root.setFitsSystemWindows(true);
        setContentView(root);

        buildTopBar();
        buildSetupPanel();
        buildWebView();

        String saved = prefs.getString(KEY_SERVER, "");
        if (saved == null || saved.isEmpty()) {
            showSetup();
        } else {
            showWeb(saved);
        }
    }

    private void buildTopBar() {
        topBar = new LinearLayout(this);
        topBar.setOrientation(LinearLayout.HORIZONTAL);
        topBar.setGravity(Gravity.CENTER_VERTICAL);
        topBar.setPadding(dp(18), 0, dp(10), 0);
        topBar.setBackgroundColor(PANEL);
        topBar.setVisibility(View.GONE);

        TextView title = new TextView(this);
        title.setText("ATELIER");
        title.setTextColor(TEXT);
        title.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15);
        title.setTypeface(Typeface.SERIF, Typeface.BOLD);
        title.setLetterSpacing(0.18f);
        LinearLayout.LayoutParams titleParams = new LinearLayout.LayoutParams(
                0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        topBar.addView(title, titleParams);

        Button serverButton = new Button(this);
        serverButton.setText("后端");
        serverButton.setAllCaps(false);
        serverButton.setTextColor(ACCENT);
        serverButton.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12);
        serverButton.setBackgroundColor(Color.TRANSPARENT);
        serverButton.setPadding(dp(10), 0, dp(10), 0);
        serverButton.setOnClickListener(v -> showSetup());
        topBar.addView(serverButton, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, dp(44)));

        root.addView(topBar, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(52)));
    }

    private void buildSetupPanel() {
        setupScroll = new ScrollView(this);
        setupScroll.setFillViewport(true);
        setupScroll.setBackgroundColor(BG);
        setupScroll.setVisibility(View.GONE);

        setupPanel = new LinearLayout(this);
        setupPanel.setOrientation(LinearLayout.VERTICAL);
        setupPanel.setGravity(Gravity.CENTER_HORIZONTAL);
        setupPanel.setPadding(dp(30), dp(28), dp(30), dp(32));

        int iconId = getResources().getIdentifier("ic_launcher", "drawable", getPackageName());
        if (iconId != 0) {
            ImageView icon = new ImageView(this);
            icon.setImageResource(iconId);
            icon.setContentDescription("Atelier");
            LinearLayout.LayoutParams iconParams = new LinearLayout.LayoutParams(dp(76), dp(76));
            iconParams.gravity = Gravity.CENTER_HORIZONTAL;
            setupPanel.addView(icon, iconParams);
        }

        TextView title = new TextView(this);
        title.setText("Atelier");
        title.setTextColor(TEXT);
        title.setTextSize(TypedValue.COMPLEX_UNIT_SP, 31);
        title.setTypeface(Typeface.SERIF, Typeface.BOLD);
        title.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams titleParams = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        titleParams.topMargin = dp(14);
        setupPanel.addView(title, titleParams);

        TextView subtitle = new TextView(this);
        subtitle.setText("把创作留在自己的机器上");
        subtitle.setTextColor(MUTED);
        subtitle.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        subtitle.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams subtitleParams = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        subtitleParams.topMargin = dp(6);
        setupPanel.addView(subtitle, subtitleParams);

        TextView label = new TextView(this);
        label.setText("后端地址");
        label.setTextColor(MUTED);
        label.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12);
        LinearLayout.LayoutParams labelParams = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        labelParams.topMargin = dp(34);
        setupPanel.addView(label, labelParams);

        serverInput = new EditText(this);
        serverInput.setSingleLine(true);
        serverInput.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        serverInput.setHint("http://10.0.2.2:5001");
        serverInput.setText(DEFAULT_SERVER);
        serverInput.setSelectAllOnFocus(true);
        serverInput.setTextColor(TEXT);
        serverInput.setHintTextColor(0xFF77708F);
        serverInput.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        serverInput.setPadding(dp(14), 0, dp(14), 0);
        serverInput.setBackground(rounded(FIELD, 12, 1, BORDER));
        serverInput.setImeOptions(EditorInfo.IME_ACTION_GO);
        serverInput.setOnEditorActionListener((v, actionId, event) -> {
            if (actionId == EditorInfo.IME_ACTION_GO) {
                attemptConnect(serverInput.getText().toString());
                return true;
            }
            return false;
        });
        LinearLayout.LayoutParams inputParams = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(50));
        inputParams.topMargin = dp(9);
        setupPanel.addView(serverInput, inputParams);

        Button connect = new Button(this);
        connect.setText("进入工作台");
        connect.setAllCaps(false);
        connect.setTextColor(BG);
        connect.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        connect.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        connect.setBackground(rounded(ACCENT, 12, 0, ACCENT));
        connect.setOnClickListener(v -> attemptConnect(serverInput.getText().toString()));
        LinearLayout.LayoutParams connectParams = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(48));
        connectParams.topMargin = dp(12);
        setupPanel.addView(connect, connectParams);

        TextView help = new TextView(this);
        help.setText("APK 已内置前端，只需要后端在跑。\n"
                + "模拟器：10.0.2.2:5001；真机 USB：先 adb reverse tcp:5001 tcp:5001，再填 127.0.0.1:5001。\n"
                + "真机 Wi-Fi 需要把后端的 5001 暴露到局域网。");
        help.setTextColor(MUTED);
        help.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12);
        help.setLineSpacing(dp(3), 1f);
        help.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams helpParams = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        helpParams.topMargin = dp(22);
        setupPanel.addView(help, helpParams);

        setupScroll.addView(setupPanel, new ScrollView.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        root.addView(setupScroll, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));
    }

    private void buildWebView() {
        webView = new WebView(this);
        webView.setBackgroundColor(BG);
        webView.setVisibility(View.GONE);

        WebSettings settings = webView.getSettings();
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
        settings.setUserAgentString(settings.getUserAgentString() + " AtelierShell/0.2.0");

        CookieManager.getInstance().setAcceptCookie(true);
        CookieManager.getInstance().setAcceptThirdPartyCookies(webView, true);

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                String scheme = uri.getScheme();
                if ("http".equals(scheme) || "https".equals(scheme)) {
                    return false;
                }
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, uri));
                } catch (Exception ignored) {
                }
                return true;
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (request.isForMainFrame()) {
                    Toast.makeText(MainActivity.this,
                            "连不上服务器，检查地址和 Atelier 是否在运行。", Toast.LENGTH_LONG).show();
                }
            }
        });

        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView view,
                                             ValueCallback<Uri[]> callback,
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

        webView.setDownloadListener((url, userAgent, contentDisposition, mimeType, contentLength) -> {
            try {
                DownloadManager.Request request = new DownloadManager.Request(Uri.parse(url));
                request.setMimeType(mimeType);
                String cookie = CookieManager.getInstance().getCookie(url);
                if (cookie != null) request.addRequestHeader("Cookie", cookie);
                request.addRequestHeader("User-Agent", userAgent);
                String fileName = URLUtil.guessFileName(url, contentDisposition, mimeType);
                request.setTitle(fileName);
                request.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
                request.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, fileName);
                DownloadManager manager = (DownloadManager) getSystemService(Context.DOWNLOAD_SERVICE);
                manager.enqueue(request);
                Toast.makeText(this, "已开始下载", Toast.LENGTH_SHORT).show();
            } catch (Exception e) {
                Toast.makeText(this, "下载失败", Toast.LENGTH_SHORT).show();
            }
        });

        root.addView(webView, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));
    }

    private ValueCallback<Uri[]> pendingFileCallback;

    private void showSetup() {
        if (webView != null) {
            webView.stopLoading();
            webView.setVisibility(View.GONE);
        }
        topBar.setVisibility(View.GONE);
        setupScroll.setVisibility(View.VISIBLE);
        String saved = prefs.getString(KEY_SERVER, "");
        if (serverInput != null && saved != null && !saved.isEmpty()) {
            serverInput.setText(saved);
            serverInput.setSelection(serverInput.getText().length());
        }
    }

    private void showWeb(String rawUrl) {
        String url = normalizeServer(rawUrl);
        if (url == null) {
            Toast.makeText(this, "地址无效，请填 http:// 或 https:// 开头的后端根地址", Toast.LENGTH_SHORT).show();
            return;
        }
        try {
            if (localServer == null) {
                localServer = new LocalServer(getAssets()::open, url);
                localPort = localServer.start();
            } else {
                localServer.setBackendBase(url);
                if (localPort <= 0) localPort = localServer.start();
            }
        } catch (Exception e) {
            showSetup();
            new AlertDialog.Builder(this)
                    .setTitle("本地页面启动失败")
                    .setMessage("无法启动内置页面服务：" + e.getMessage())
                    .setPositiveButton("好", null)
                    .show();
            return;
        }
        prefs.edit().putString(KEY_SERVER, url).apply();
        setupScroll.setVisibility(View.GONE);
        topBar.setVisibility(View.VISIBLE);
        webView.setVisibility(View.VISIBLE);
        webView.loadUrl("http://127.0.0.1:" + localPort + "/");
    }

    private void attemptConnect(String rawUrl) {
        String url = normalizeServer(rawUrl);
        if (url == null) {
            new AlertDialog.Builder(this)
                    .setTitle("地址无效")
                    .setMessage("请填写后端根地址，例如 http://10.0.2.2:5001 或 http://<局域网IP>:5001。")
                    .setPositiveButton("好", null)
                    .show();
            return;
        }
        showWeb(url);
    }

    private String normalizeServer(String raw) {
        if (raw == null) return null;
        String value = raw.trim();
        if (value.isEmpty()) return null;
        if (!value.startsWith("http://") && !value.startsWith("https://")) {
            value = "http://" + value;
        }
        try {
            Uri uri = Uri.parse(value);
            if (uri.getScheme() == null || uri.getHost() == null) return null;
            if (!"http".equals(uri.getScheme()) && !"https".equals(uri.getScheme())) return null;
            while (value.endsWith("/")) value = value.substring(0, value.length() - 1);
            if (value.endsWith("/api")) value = value.substring(0, value.length() - 4);
            return value;
        } catch (Exception e) {
            return null;
        }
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
        if (setupScroll.getVisibility() == View.VISIBLE) {
            String saved = prefs.getString(KEY_SERVER, "");
            if (saved != null && !saved.isEmpty()) {
                showWeb(saved);
                return;
            }
        }
        if (webView.getVisibility() == View.VISIBLE && webView.canGoBack()) {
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
        if (localServer != null) {
            localServer.stop();
            localServer = null;
        }
        if (webView != null) {
            webView.destroy();
            webView = null;
        }
        super.onDestroy();
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    private GradientDrawable rounded(int fill, int radius, int strokeWidth, int strokeColor) {
        GradientDrawable drawable = new GradientDrawable();
        drawable.setColor(fill);
        drawable.setCornerRadius(dp(radius));
        if (strokeWidth > 0) drawable.setStroke(dp(strokeWidth), strokeColor);
        return drawable;
    }
}
