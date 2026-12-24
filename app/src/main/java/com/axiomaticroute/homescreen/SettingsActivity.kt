package com.axiomaticroute.homescreen

import android.app.role.RoleManager
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

private enum class Page { ENTER, NEW, REPEAT, MENU, APPS }

/** For family. Everything here sits behind a PIN, and leaving the screen locks it again. */
class SettingsActivity : ComponentActivity() {
    private val pin by lazy { Pin(getSharedPreferences("pin", Context.MODE_PRIVATE)) }
    private val content by lazy { Content(applicationContext) }
    private var page by mutableStateOf(Page.ENTER)
    private var isHome by mutableStateOf(false)
    private var missing by mutableStateOf<List<Tile>>(emptyList())
    private val askHome = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { look() }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge(SystemBarStyle.dark(0), SystemBarStyle.dark(0))
        page = if (pin.isSet) Page.ENTER else Page.NEW
        setContent {
            BackHandler { if (page == Page.APPS) page = Page.MENU else finish() }
            Box(Modifier.fillMaxSize().background(Pine).safeDrawingPadding().padding(horizontal = 18.dp)) {
                when (page) {
                    Page.ENTER, Page.NEW, Page.REPEAT -> PinPad()
                    Page.MENU -> Menu()
                    Page.APPS -> Apps()
                }
            }
        }
    }

    override fun onResume() { super.onResume(); look() }
    override fun onStop() { super.onStop(); if (!isChangingConfigurations && pin.isSet) page = Page.ENTER }

    private fun look() {
        val home = packageManager.resolveActivity(Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME), android.content.pm.PackageManager.MATCH_DEFAULT_ONLY)
        isHome = home?.activityInfo?.packageName == packageName
        missing = content.layout().filter { it.kind == Kind.APP && launchIntent(this, it) == null }
    }

    private fun go(i: Intent) { runCatching { startActivity(i) } }

    private fun makeHome() {
        val roles = if (Build.VERSION.SDK_INT >= 29) getSystemService(RoleManager::class.java) else null
        if (Build.VERSION.SDK_INT >= 29 && roles?.isRoleAvailable(RoleManager.ROLE_HOME) == true && !roles.isRoleHeld(RoleManager.ROLE_HOME))
            askHome.launch(roles.createRequestRoleIntent(RoleManager.ROLE_HOME))
        else go(Intent(Settings.ACTION_HOME_SETTINGS))
    }

    @Composable
    private fun PinPad() {
        val scope = rememberCoroutineScope()
        var typed by remember(page) { mutableStateOf("") }
        var first by remember { mutableStateOf("") }
        var note by remember { mutableStateOf("") }
        var wait by remember { mutableLongStateOf(pin.locked()) }
        var busy by remember { mutableStateOf(false) }
        LaunchedEffect(wait) { if (wait > 0) { delay(1000); wait = pin.locked() } }
        fun key(d: Char) {
            if (busy || wait > 0 || typed.length == 4) return
            typed += d; note = ""
            if (typed.length < 4) return
            when (page) {
                Page.NEW -> { first = typed; page = Page.REPEAT }
                Page.REPEAT -> if (typed == first) { pin.set(typed); page = Page.MENU } else { note = "Those didn’t match. Start again."; page = Page.NEW }
                else -> { busy = true; scope.launch {
                    val ok = withContext(Dispatchers.Default) { pin.check(typed) }
                    busy = false
                    if (ok) page = Page.MENU else { typed = ""; note = "That’s not the PIN."; wait = pin.locked() }
                } }
            }
        }
        Column(Modifier.fillMaxSize(), horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center) {
            Title(when (page) { Page.NEW -> "Choose a 4-digit PIN"; Page.REPEAT -> "Type it once more"; else -> "Family settings" })
            Text(when { wait > 0 -> "Too many tries. Wait ${(wait + 999) / 1000} seconds."; note.isNotEmpty() -> note; page == Page.ENTER -> "Enter the PIN"; else -> "It keeps these settings from being changed by accident" },
                color = Color.White, fontFamily = Clear, fontSize = 18.sp, textAlign = TextAlign.Center, modifier = Modifier.padding(top = 6.dp).heightIn(min = 52.dp))
            Row(Modifier.padding(vertical = 18.dp).semantics { contentDescription = "${typed.length} of 4 digits typed" }, horizontalArrangement = Arrangement.spacedBy(18.dp)) {
                repeat(4) { Box(Modifier.size(20.dp).clip(CircleShape).background(if (it < typed.length) Sun else Color.White.copy(alpha = .25f))) }
            }
            for (row in listOf("123", "456", "789", "<0 ")) Row(Modifier.padding(6.dp), horizontalArrangement = Arrangement.spacedBy(16.dp)) {
                for (c in row) if (c == ' ') Spacer(Modifier.size(84.dp, 76.dp)) else Key(Modifier.size(84.dp, 76.dp), { if (c == '<') typed = typed.dropLast(1) else key(c) }) {
                    if (c == '<') Text("Delete", color = Dark, fontFamily = Round, fontWeight = FontWeight.Bold, fontSize = 18.sp)
                    else Text("$c", color = Dark, fontFamily = Round, fontWeight = FontWeight.ExtraBold, fontSize = 32.sp)
                }
            }
            Text("Back to home", color = Color.White, fontFamily = Clear, fontWeight = FontWeight.Bold, fontSize = 19.sp, modifier = Modifier.padding(top = 14.dp).clip(RoundedCornerShape(20.dp)).clickable { finish() }.padding(18.dp, 12.dp))
        }
    }

    @Composable private fun Title(s: String) = Text(s, color = Color.White, fontFamily = Round, fontWeight = FontWeight.ExtraBold, fontSize = 32.sp, lineHeight = 36.sp, textAlign = TextAlign.Center)

    @Composable
    private fun Line(title: String, sub: String = "", onClick: () -> Unit) = Column(
        Modifier.fillMaxWidth().padding(vertical = 5.dp).clip(RoundedCornerShape(20.dp)).background(Color(0xFFFFFDF4)).clickable(onClick = onClick).heightIn(min = 64.dp).padding(18.dp, 11.dp),
        verticalArrangement = Arrangement.Center,
    ) {
        Text(title, color = Dark, fontFamily = Clear, fontWeight = FontWeight.Bold, fontSize = 20.sp)
        if (sub.isNotEmpty()) Text(sub, color = Dark.copy(alpha = .8f), fontFamily = Clear, fontSize = 16.sp, lineHeight = 20.sp)
    }

    @Composable
    private fun Menu() {
        val scope = rememberCoroutineScope()
        var status by remember { mutableStateOf("Version ${content.version}") }
        var busy by remember { mutableStateOf(false) }
        LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(vertical = 18.dp)) {
            item { Title("Family settings"); Spacer(Modifier.height(12.dp)) }
            item {
                if (isHome) Line("This is the home screen", "Tap to choose a different one") { go(Intent(Settings.ACTION_HOME_SETTINGS)) }
                else Line("Use as the home screen", "Shows these big tiles whenever Home is pressed") { makeHome() }
            }
            items(missing) { t -> Line("${t.label} isn’t on this phone", "Its tile is hidden. Tap to get it from Google Play") { go(Intent(Intent.ACTION_VIEW, Uri.parse("https://play.google.com/store/apps/details?id=${t.pkg}"))) } }
            item { Line("Check for new tiles and games", status) {
                if (!busy) { busy = true; status = "Checking…"; scope.launch {
                    status = withContext(Dispatchers.IO) { runCatching { content.update() } }.fold({ if (it) "Updated to version ${content.version}" else "Up to date, version ${content.version}" }, { "Couldn’t check just now. Everything still works." })
                    busy = false; look()
                } }
            } }
            item { Line("All apps", "Open anything on this phone") { page = Page.APPS } }
            item { Line("Phone settings") { go(Intent(Settings.ACTION_SETTINGS)) } }
            item { Line("Change the PIN") { page = Page.NEW } }
            item { Line("Back to home", "App ${BuildConfig.VERSION_NAME}") { finish() } }
        }
    }

    @Composable
    private fun Apps() {
        val apps by produceState(emptyList<Pair<String, String>>()) {
            value = withContext(Dispatchers.IO) {
                packageManager.queryIntentActivities(Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER), 0)
                    .map { it.loadLabel(packageManager).toString() to it.activityInfo.packageName }.filter { it.second != packageName }.distinct().sortedBy { it.first.lowercase() }
            }
        }
        LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(vertical = 18.dp)) {
            item { Title("All apps"); Spacer(Modifier.height(12.dp)); Line("Back") { page = Page.MENU } }
            items(apps) { (label, pkg) -> Line(label) { packageManager.getLaunchIntentForPackage(pkg)?.let(::go) } }
        }
    }
}
