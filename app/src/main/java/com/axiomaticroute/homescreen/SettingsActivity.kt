package com.axiomaticroute.homescreen

import android.app.role.RoleManager
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import androidx.activity.ComponentActivity
import androidx.activity.result.PickVisualMediaRequest
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.foundation.Image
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
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

private enum class Page { ENTER, NEW, REPEAT, MENU, APPS, TOWN, NEWS, SONGS, PHOTOS }

/** For family. Everything here sits behind a PIN, and leaving the screen locks it again. */
class SettingsActivity : ComponentActivity() {
    private val pin by lazy { Pin(getSharedPreferences("pin", Context.MODE_PRIVATE)) }
    private val content by lazy { Content(applicationContext) }
    private var page by mutableStateOf(Page.ENTER)
    private var isHome by mutableStateOf(false)
    private var missing by mutableStateOf<List<Tile>>(emptyList())
    private val weather by lazy { Weather(applicationContext) }
    private val news by lazy { News(applicationContext) }
    private val songs by lazy { Songs(applicationContext) }
    private var copyNote by mutableStateOf("Everything she has finished, in one file")
    private var picking = false // choosing a file leaves this screen for a moment, which should not lock it
    private val saveCopy = registerForActivityResult(ActivityResultContracts.CreateDocument("application/json")) { uri ->
        picking = false
        if (uri != null) lifecycleScope.launch {
            copyNote = runCatching {
                val s = Saved(readGames(this@SettingsActivity), weather.place?.json(), news.sources, songs.folder)
                withContext(Dispatchers.IO) { contentResolver.openOutputStream(uri, "wt")!!.use { it.write(s.json().toByteArray()) } }
                "Saved a copy of everything she has finished"
            }.getOrDefault("That didn’t work. Nothing was changed.")
        }
    }
    private val bringBack = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        picking = false
        if (uri != null) lifecycleScope.launch {
            copyNote = runCatching {
                val s = Saved.of(withContext(Dispatchers.IO) { contentResolver.openInputStream(uri)!!.use { it.readBytes() } }.decodeToString())
                writeGames(this@SettingsActivity, s.games)
                Place.of(s.town)?.let { weather.place = it }; if (s.news.isNotEmpty()) news.sources = s.news
                s.songs?.let { songs.remember(it) }
                "Brought back everything in that copy"
            }.getOrDefault("That file can’t be used. Nothing was changed.")
        }
    }
    private val photos by lazy { Photos(applicationContext) }
    private var pics by mutableStateOf<List<Photos.Photo>>(emptyList())
    private var picNote by mutableStateOf("")
    private val choosePhotos = registerForActivityResult(ActivityResultContracts.PickMultipleVisualMedia(50)) { uris ->
        picking = false
        if (uris.isNotEmpty()) lifecycleScope.launch {
            picNote = "Copying photos…"
            val n = withContext(Dispatchers.IO) { photos.add(uris) { i -> picNote = "Copying photo $i of ${uris.size}…" } }
            pics = photos.list()
            picNote = when (n) { uris.size -> if (n == 1) "Added. It is in Jigsaw and Memory Match now." else "Added $n. They are in Jigsaw and Memory Match now."; 0 -> "Those photos couldn’t be used."; else -> "Added $n. ${uris.size - n} couldn’t be used." }
        }
    }
    private val askHome = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { look() }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge(SystemBarStyle.dark(0), SystemBarStyle.dark(0))
        page = if (pin.isSet) Page.ENTER else Page.NEW
        setContent {
            BackHandler { if (page in listOf(Page.APPS, Page.TOWN, Page.NEWS, Page.SONGS, Page.PHOTOS)) page = Page.MENU else finish() }
            Box(Modifier.fillMaxSize().background(Pine).safeDrawingPadding().padding(horizontal = 18.dp)) {
                when (page) {
                    Page.ENTER, Page.NEW, Page.REPEAT -> PinPad()
                    Page.MENU -> Menu()
                    Page.APPS -> Apps()
                    Page.TOWN -> Town()
                    Page.NEWS -> NewsPages()
                    Page.SONGS -> SongFolder()
                    Page.PHOTOS -> FamilyPhotos()
                }
            }
        }
    }

    override fun onResume() { super.onResume(); look() }
    override fun onStop() { super.onStop(); if (!isChangingConfigurations && pin.isSet && !picking) page = Page.ENTER }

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
            // these two read copyNote so that they are drawn again after a saved copy is brought back
            item { Line("Weather town", copyNote.let { weather.place }?.let { it.name + ", " + it.area } ?: "Not chosen yet, so no weather is shown") { page = Page.TOWN } }
            item { Line("News pages", copyNote.let { news.sources }.joinToString(", ") { it.name }.ifEmpty { "None yet, so the News tile is hidden" }) { page = Page.NEWS } }
            item { Line("Songs", copyNote.let { songs.folder }?.let { "${songs.name}, ${songs.list().size} on this phone" } ?: "No folder yet, so the tile is hidden") { page = Page.SONGS } }
            item { Line("Family photos", photos.list().size.let { if (it == 0) "None yet. They become puzzles in Jigsaw and Memory Match" else "$it in Jigsaw and Memory Match" }) { pics = photos.list(); picNote = ""; page = Page.PHOTOS } }
            item { Line("Save a copy of her games", copyNote) { picking = true; runCatching { saveCopy.launch("moms-phone-games.json") }.onFailure { picking = false } } }
            item {
                var sure by remember { mutableStateOf(false) }
                Line("Bring back a saved copy", if (sure) "This replaces the games on this phone. Tap again to choose the file." else "For a new phone, or after installing again") {
                    if (sure) { picking = true; runCatching { bringBack.launch(arrayOf("application/json", "application/octet-stream", "text/plain")) }.onFailure { picking = false } }
                    sure = !sure
                }
            }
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

    @Composable private fun Note(s: String) = Text(s, color = Color.White, fontFamily = Clear, fontSize = 18.sp, lineHeight = 24.sp, modifier = Modifier.padding(vertical = 8.dp))

    @Composable
    private fun Entry(text: String, hint: String, type: KeyboardType, many: Boolean, change: (String) -> Unit, done: () -> Unit) = OutlinedTextField(
        text, change, Modifier.fillMaxWidth().padding(vertical = 8.dp), singleLine = !many, maxLines = 6, placeholder = { Text(hint, fontFamily = Clear, fontSize = 18.sp) },
        textStyle = TextStyle(fontFamily = Clear, fontSize = 20.sp), shape = RoundedCornerShape(20.dp), keyboardOptions = KeyboardOptions(keyboardType = type, imeAction = if (many) ImeAction.Default else ImeAction.Search), keyboardActions = KeyboardActions(onSearch = { done() }),
        colors = OutlinedTextFieldDefaults.colors(focusedContainerColor = Color(0xFFFFFDF4), unfocusedContainerColor = Color(0xFFFFFDF4), focusedTextColor = Dark, unfocusedTextColor = Dark, focusedBorderColor = Sun, cursorColor = Dark),
    )

    @Composable
    private fun Town() {
        val scope = rememberCoroutineScope()
        var typed by remember { mutableStateOf("") }
        var found by remember { mutableStateOf<List<Place>>(emptyList()) }
        var note by remember { mutableStateOf("Type the town, then tap Find. It is kept only on this phone.") }
        fun find() {
            if (typed.isBlank()) return
            note = "Looking…"; found = emptyList()
            scope.launch {
                val r = withContext(Dispatchers.IO) { runCatching { weather.search(typed) } }
                found = r.getOrDefault(emptyList()); note = if (r.isFailure) "Couldn’t look just now. Check the internet and try again." else if (found.isEmpty()) "No town by that name was found." else "Tap the right one:"
            }
        }
        LazyColumn(Modifier.fillMaxSize().imePadding(), contentPadding = PaddingValues(vertical = 18.dp)) {
            item { Title("Weather town"); Spacer(Modifier.height(12.dp)); Line("Back") { page = Page.MENU } }
            item { Entry(typed, "Town", KeyboardType.Text, false, { typed = it }, ::find); Line("Find") { find() }; Note(note) }
            items(found) { p -> Line(p.name, p.area) { weather.place = p; page = Page.MENU } }
            if (weather.place != null) item { Line("Stop showing the weather") { weather.place = null; page = Page.MENU } }
        }
    }

    @Composable
    private fun NewsPages() {
        val scope = rememberCoroutineScope()
        var typed by remember { mutableStateOf("") }
        var list by remember { mutableStateOf(news.sources) }
        var note by remember { mutableStateOf("Paste the address of a news page, such as a TV station’s local news. More than one is fine. The first one’s newest stories go on top.") }
        var busy by remember { mutableStateOf(false) }
        fun add() {
            val all = typed.split(Regex("\\s+")).filter { it.contains('.') }.take(10)
            if (busy || all.isEmpty()) return
            busy = true; note = "Checking…"
            scope.launch {
                val bad = mutableListOf<String>(); var good = 0
                for (a in all) withContext(Dispatchers.IO) { runCatching { news.find(a) } }.onSuccess { s -> good++; news.sources = news.sources.filter { it.url != s.url } + s }.onFailure { bad += a }
                list = news.sources; busy = false; typed = bad.joinToString("\n")
                note = if (bad.isEmpty()) "Added. The News tile is on the home screen." else "${if (good > 0) "Added $good. " else ""}No headlines could be found at: " + bad.joinToString(", ")
            }
        }
        LazyColumn(Modifier.fillMaxSize().imePadding(), contentPadding = PaddingValues(vertical = 18.dp)) {
            item { Title("News pages"); Spacer(Modifier.height(12.dp)); Line("Back") { page = Page.MENU } }
            items(list) { s -> Line(s.name, "Tap to remove. " + s.url.removePrefix("https://")) { news.sources = news.sources.filter { it != s }; list = news.sources } }
            item { Entry(typed, "Web address", KeyboardType.Uri, true, { typed = it }) {}; Line("Add") { add() }; Note(note) }
        }
    }

    @Composable
    private fun SongFolder() {
        val scope = rememberCoroutineScope()
        var typed by remember { mutableStateOf("") }
        var on by remember { mutableStateOf(songs.folder != null) }
        var busy by remember { mutableStateOf(false) }
        fun count() = "${songs.name}: ${songs.list().size} on this phone."
        var note by remember { mutableStateOf(if (on) count() else "Paste the link of a Google Drive folder that is shared with “Anyone with the link”. The folder’s name becomes the name of the tile. Songs added to it later arrive by themselves.") }
        fun get(link: String?) {
            if (busy || link != null && link.isBlank()) return
            busy = true; note = "Looking in the folder…"
            scope.launch {
                val r = withContext(Dispatchers.IO) { runCatching { if (link != null) songs.connect(link); on = true; songs.sync { i, n -> note = "Getting song $i of $n…" } } }
                busy = false; if (r.isSuccess) typed = ""; on = songs.folder != null
                note = when {
                    r.isSuccess && songs.list().isEmpty() -> "Connected to “${songs.name}”. It has no songs yet."
                    r.isSuccess -> count()
                    folderId(link ?: "drive.google.com/folders/${songs.folder}") == null -> "That isn’t a Google Drive folder link. It should have “folders” in it."
                    songs.list().isEmpty() || link != null && folderId(link) != songs.folder -> "That folder can’t be opened. Check that it is shared with “Anyone with the link” and that there is internet."
                    else -> "Some songs didn’t arrive. " + count() + " The rest will be tried again."
                }
            }
        }
        LazyColumn(Modifier.fillMaxSize().imePadding(), contentPadding = PaddingValues(vertical = 18.dp)) {
            item { Title("Songs"); Spacer(Modifier.height(12.dp)); Line("Back") { page = Page.MENU } }
            item { Entry(typed, "Folder link", KeyboardType.Uri, false, { typed = it }) { get(typed) }; Line(if (on) "Use this folder instead" else "Connect") { get(typed) }; Note(note) }
            if (on) item { Line("Check for new songs") { get(null) }; Line("Stop, and take the songs off this phone") { if (!busy) { songs.stop(); on = false; note = "The Songs tile is hidden. The folder itself is not changed." } } }
        }
    }

    @Composable
    private fun FamilyPhotos() {
        var sure by remember { mutableStateOf<String?>(null) }
        LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(vertical = 18.dp)) {
            item { Title("Family photos"); Spacer(Modifier.height(12.dp)); Line("Back") { page = Page.MENU } }
            item {
                Line("Add photos", "Choose as many as you like") { sure = null; picking = true; runCatching { choosePhotos.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)) }.onFailure { picking = false } }
                Note(picNote.ifEmpty { "Copies are kept inside this app, only on this phone. They are never sent anywhere, and a saved copy of her games doesn’t include them." })
                if (pics.isNotEmpty()) Note(if (sure == null) "Tap a photo to take it out of the games." else "Tap it again to take it out. The photo in her Gallery stays.")
            }
            items(pics.chunked(3)) { row -> Row(Modifier.fillMaxWidth().padding(vertical = 5.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                for (p in row) {
                    val pic by produceState<ImageBitmap?>(null, p.id) { value = withContext(Dispatchers.IO) { runCatching { android.graphics.BitmapFactory.decodeFile(p.small.path).asImageBitmap() }.getOrNull() } }
                    Box(Modifier.weight(1f).aspectRatio(1f).clip(RoundedCornerShape(18.dp)).background(Dark).semantics { contentDescription = "Photo " + (pics.indexOf(p) + 1) }.clickable(role = Role.Button) {
                        if (sure == p.id) { photos.remove(p.id); pics = photos.list(); sure = null; picNote = "Taken out." } else sure = p.id
                    }, contentAlignment = Alignment.Center) {
                        pic?.let { Image(it, null, Modifier.fillMaxSize()) }
                        if (sure == p.id) Box(Modifier.fillMaxSize().background(Color(0xB8A01F38)), contentAlignment = Alignment.Center) { Text("Take out?", color = Color.White, fontFamily = Clear, fontWeight = FontWeight.Bold, fontSize = 19.sp) }
                    }
                }
                repeat(3 - row.size) { Spacer(Modifier.weight(1f)) }
            } }
        }
    }
}
