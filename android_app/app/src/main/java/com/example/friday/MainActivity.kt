package com.example.friday

import android.Manifest
import android.annotation.SuppressLint
import android.app.AlertDialog
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.net.Uri
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.view.WindowManager
import android.webkit.*
import android.widget.*
import androidx.activity.ComponentActivity
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat

class MainActivity : ComponentActivity() {

    private lateinit var webView: WebView
    private lateinit var errorLayout: LinearLayout
    private lateinit var urlEditText: EditText
    private lateinit var statusTextView: TextView

    private val PREFS_NAME = "FridayAppPrefs"
    private val KEY_SERVER_URL = "friday_server_url"
    private val DEFAULT_SERVER_URL = "http://192.168.1.8:8000"

    private val PERMISSION_REQUEST_CODE = 42

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        // Keep screen awake while talking to Friday
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)

        // Request microphone and camera permissions
        requestDevicePermissions()

        val root = FrameLayout(this).apply {
            layoutParams = ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
            )
            setBackgroundColor(Color.parseColor("#08090E"))
        }

        // 1. Full-screen WebView
        webView = WebView(this).apply {
            layoutParams = FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT,
                FrameLayout.LayoutParams.MATCH_PARENT
            )
            setBackgroundColor(Color.parseColor("#08090E"))
        }
        root.addView(webView)

        // 2. Fallback Connection Settings Panel (shown if server is unreachable)
        errorLayout = createErrorView()
        root.addView(errorLayout)

        // 3. Floating Quick Settings Button (top-right gear to change URL anytime)
        val gearButton = Button(this).apply {
            text = "⚙️"
            textSize = 18f
            setTextColor(Color.WHITE)
            setBackgroundColor(Color.parseColor("#44000000"))
            val pad = (8 * resources.displayMetrics.density).toInt()
            setPadding(pad, pad, pad, pad)
            val lp = FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.WRAP_CONTENT,
                FrameLayout.LayoutParams.WRAP_CONTENT
            ).apply {
                gravity = Gravity.TOP or Gravity.END
                topMargin = (24 * resources.displayMetrics.density).toInt()
                marginEnd = (16 * resources.displayMetrics.density).toInt()
            }
            layoutParams = lp
            setOnClickListener { showServerConfigDialog() }
        }
        root.addView(gearButton)

        setContentView(root)
        setupWebView()

        val prefs = getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        val initialUrl = prefs.getString(KEY_SERVER_URL, DEFAULT_SERVER_URL) ?: DEFAULT_SERVER_URL
        loadFridayUrl(initialUrl)
    }

    @SuppressLint("SetJavaScriptEnabled")
    private fun setupWebView() {
        val s = webView.settings
        s.javaScriptEnabled = true
        s.domStorageEnabled = true
        s.databaseEnabled = true
        s.mediaPlaybackRequiresUserGesture = false
        s.allowFileAccess = false
        s.allowContentAccess = true
        s.mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
        s.cacheMode = WebSettings.LOAD_DEFAULT
        s.useWideViewPort = true
        s.loadWithOverviewMode = true
        s.userAgentString = s.userAgentString + " FridayVoiceClient/3.0"

        webView.webViewClient = object : WebViewClient() {
            override fun onPageStarted(view: WebView?, url: String?, favicon: android.graphics.Bitmap?) {
                errorLayout.visibility = View.GONE
            }

            override fun onReceivedError(
                view: WebView?,
                request: WebResourceRequest?,
                error: WebResourceError?
            ) {
                if (request?.isForMainFrame == true) {
                    val failingUrl = request.url?.toString() ?: ""
                    statusTextView.text = "⚠️ Connection Failed: Could not connect to:\n$failingUrl\n\nEnsure Friday is running on your PC (python run_friday.py --remote) and enter your tunnel or Wi-Fi URL below."
                    errorLayout.visibility = View.VISIBLE
                }
            }

            private fun shouldOverride(uri: Uri): Boolean {
                val scheme = uri.scheme?.lowercase() ?: return true
                if (scheme == "http" || scheme == "https") {
                    if (isTrustedOrigin(uri)) {
                        // Keep internal Friday server navigation within the WebView
                        return false
                    }
                    // External link: open safely in external system browser with CATEGORY_BROWSABLE
                    return try {
                        val browserIntent = Intent(Intent.ACTION_VIEW, uri).apply {
                            addCategory(Intent.CATEGORY_BROWSABLE)
                        }
                        startActivity(browserIntent)
                        true
                    } catch (e: Exception) {
                        true
                    }
                }
                // Block/reject unsupported custom schemes (e.g. javascript:, file:, intent:, data:)
                return true
            }

            override fun shouldOverrideUrlLoading(view: WebView?, request: WebResourceRequest?): Boolean {
                val uri = request?.url ?: return false
                return shouldOverride(uri)
            }

            @Deprecated("Deprecated in Java")
            override fun shouldOverrideUrlLoading(view: WebView?, url: String?): Boolean {
                val uri = if (url != null) Uri.parse(url) else return false
                return shouldOverride(uri)
            }
        }

        webView.webChromeClient = object : WebChromeClient() {
            override fun onPermissionRequest(request: PermissionRequest) {
                runOnUiThread {
                    val origin = request.origin
                    if (isTrustedOrigin(origin)) {
                        val hasAudio = ContextCompat.checkSelfPermission(this@MainActivity, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
                        val hasCamera = ContextCompat.checkSelfPermission(this@MainActivity, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED

                        val granted = mutableListOf<String>()
                        for (res in request.resources) {
                            if (res == PermissionRequest.RESOURCE_AUDIO_CAPTURE && hasAudio) {
                                granted.add(res)
                            } else if (res == PermissionRequest.RESOURCE_VIDEO_CAPTURE && hasCamera) {
                                granted.add(res)
                            }
                        }

                        if (granted.isNotEmpty()) {
                            request.grant(granted.toTypedArray())
                        } else {
                            request.deny()
                        }
                    } else {
                        // Deny untrusted origins from accessing microphone or camera
                        request.deny()
                    }
                }
            }
        }
    }

    private fun isTrustedOrigin(originUri: Uri?): Boolean {
        if (originUri == null) return false
        val originHost = originUri.host?.lowercase() ?: return false
        val originScheme = originUri.scheme?.lowercase() ?: return false
        val prefs = getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        val configuredUrl = prefs.getString(KEY_SERVER_URL, DEFAULT_SERVER_URL) ?: DEFAULT_SERVER_URL
        val configuredUri = Uri.parse(configuredUrl)
        val configuredHost = configuredUri.host?.lowercase()

        // 1. Loopback addresses for local testing
        if (originHost == "127.0.0.1" || originHost == "localhost") return true

        // 2. Exact match with configured server URL
        if (configuredHost != null && originHost == configuredHost) {
            // For remote tunnels (trycloudflare.com), scheme MUST be https
            if (originHost.endsWith("trycloudflare.com") && originScheme != "https") {
                return false
            }
            return true
        }

        // Reject all other external origins
        return false
    }

    private fun loadFridayUrl(url: String) {
        val cleanUrl = if (!url.startsWith("http://") && !url.startsWith("https://")) {
            "http://$url"
        } else {
            url
        }
        val prefs = getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        prefs.edit().putString(KEY_SERVER_URL, cleanUrl).apply()
        webView.loadUrl(cleanUrl)
    }

    private fun createErrorView(): LinearLayout {
        return LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setBackgroundColor(Color.parseColor("#08090E"))
            val pad = (24 * resources.displayMetrics.density).toInt()
            setPadding(pad, pad, pad, pad)
            visibility = View.GONE
            layoutParams = FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT,
                FrameLayout.LayoutParams.MATCH_PARENT
            )

            val title = TextView(context).apply {
                text = "🕷️ FRIDAY AI SUIT"
                textSize = 22f
                setTextColor(Color.parseColor("#E51924"))
                gravity = Gravity.CENTER
            }
            addView(title)

            statusTextView = TextView(context).apply {
                text = "Connecting to Friday voice server..."
                textSize = 13f
                setTextColor(Color.parseColor("#C9D1D9"))
                gravity = Gravity.CENTER
                setPadding(0, pad / 2, 0, pad)
            }
            addView(statusTextView)

            urlEditText = EditText(context).apply {
                val prefs = getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
                setText(prefs.getString(KEY_SERVER_URL, DEFAULT_SERVER_URL))
                setTextColor(Color.WHITE)
                setBackgroundColor(Color.parseColor("#161B22"))
                setPadding(pad / 2, pad / 2, pad / 2, pad / 2)
                layoutParams = LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT
                ).apply {
                    bottomMargin = pad / 2
                }
            }
            addView(urlEditText)

            val connectBtn = Button(context).apply {
                text = "🚀 CONNECT TO SERVER"
                setTextColor(Color.WHITE)
                setBackgroundColor(Color.parseColor("#0066FF"))
                setOnClickListener {
                    val input = urlEditText.text.toString().trim()
                    if (input.isNotEmpty()) {
                        loadFridayUrl(input)
                    }
                }
                layoutParams = LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT
                )
            }
            addView(connectBtn)

            val retryBtn = Button(context).apply {
                text = "🔄 RETRY CURRENT URL"
                setTextColor(Color.parseColor("#00E5FF"))
                setBackgroundColor(Color.parseColor("#1C2128"))
                setOnClickListener {
                    webView.reload()
                }
                layoutParams = LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT
                ).apply {
                    topMargin = (8 * resources.displayMetrics.density).toInt()
                }
            }
            addView(retryBtn)
        }
    }

    private fun showServerConfigDialog() {
        val prefs = getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        val current = prefs.getString(KEY_SERVER_URL, DEFAULT_SERVER_URL) ?: DEFAULT_SERVER_URL

        val input = EditText(this).apply {
            setText(current)
            setTextColor(Color.BLACK)
        }

        AlertDialog.Builder(this)
            .setTitle("🕷️ Friday Server URL")
            .setMessage("Enter Cloudflare Tunnel (https://*.trycloudflare.com) or local IP (http://192.168.1.8:8000):")
            .setView(input)
            .setPositiveButton("Save & Connect") { _, _ ->
                val newUrl = input.text.toString().trim()
                if (newUrl.isNotEmpty()) {
                    loadFridayUrl(newUrl)
                }
            }
            .setNegativeButton("Cancel", null)
            .show()
    }

    private fun requestDevicePermissions() {
        val perms = arrayOf(
            Manifest.permission.RECORD_AUDIO,
            Manifest.permission.CAMERA,
            Manifest.permission.MODIFY_AUDIO_SETTINGS
        )
        val needed = perms.filter {
            ContextCompat.checkSelfPermission(this, it) != PackageManager.PERMISSION_GRANTED
        }
        if (needed.isNotEmpty()) {
            ActivityCompat.requestPermissions(this, needed.toTypedArray(), PERMISSION_REQUEST_CODE)
        }
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        if (webView.canGoBack()) {
            webView.goBack()
        } else {
            showServerConfigDialog()
        }
    }
}
