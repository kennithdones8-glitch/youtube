// Unknown Kitty Files for the Mac: a window of its own for the studio. The first time, it installs everything by itself.
// The studio works in the background (scripts/app.sh has macOS keep it running), so closing this window stops nothing.
import Cocoa
import WebKit

let service = "com.unknownkittyfiles.studio", name = "Unknown Kitty Files"
let files = FileManager.default, home = files.homeDirectoryForCurrentUser

final class App: NSObject, NSApplicationDelegate, NSWindowDelegate, WKNavigationDelegate, WKUIDelegate, WKDownloadDelegate {
    var window: NSWindow!, web: WKWebView!, root = "", busy = false, tail = [String](), step = 0, setup: Process?, saved = [ObjectIdentifier: URL]()

    // ------------------------------------------------ start
    func applicationDidFinishLaunching(_ n: Notification) {
        if settle() { return }
        menu()
        web = WKWebView(frame: .zero, configuration: WKWebViewConfiguration())
        web.navigationDelegate = self; web.uiDelegate = self
        web.setValue(false, forKey: "drawsBackground")
        web.allowsBackForwardNavigationGestures = true
        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1440, height: 920), styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
        window.title = name; window.contentView = web; window.minSize = NSSize(width: 420, height: 560)
        window.backgroundColor = NSColor(red: 0.047, green: 0.039, blue: 0.035, alpha: 1)
        window.appearance = NSAppearance(named: .darkAqua); window.titlebarAppearsTransparent = true; window.titleVisibility = .hidden
        window.delegate = self; window.isReleasedWhenClosed = false; window.center(); window.setFrameAutosaveName("studio")
        window.makeKeyAndOrderFront(nil); NSApp.activate(ignoringOtherApps: true)
        begin()
    }

    /// The first time, the app is opened from Downloads: put it in Applications and an icon on the desktop. True when the copy takes over.
    func settle() -> Bool {
        let me = Bundle.main.bundleURL, own = home.appendingPathComponent("Applications"), all = URL(fileURLWithPath: "/Applications")
        if ProcessInfo.processInfo.environment["STUDIO_STAY"] != nil { return false }
        if me.deletingLastPathComponent().path == all.path || me.deletingLastPathComponent().path == own.path { icon(me); return false }
        let folder = files.isWritableFile(atPath: all.path) ? all : own, place = folder.appendingPathComponent(name + ".app")
        try? files.createDirectory(at: folder, withIntermediateDirectories: true)
        let fresh = folder.appendingPathComponent("." + name + ".new.app")
        try? files.removeItem(at: fresh)
        do {
            try files.copyItem(at: me, to: fresh)
            if files.fileExists(atPath: place.path) { try files.removeItem(at: place) }  // the app of an earlier version
            try files.moveItem(at: fresh, to: place)
        } catch { try? files.removeItem(at: fresh); return false }  // no room or no right: it works from where it is
        _ = run("/usr/bin/xattr", ["-dr", "com.apple.quarantine", place.path])  // the owner has just allowed this very app
        let p = Process(); p.executableURL = URL(fileURLWithPath: "/bin/sh"); p.arguments = ["-c", "sleep 1; exec /usr/bin/open -n \"$0\"", place.path]
        do { try p.run() } catch { return false }
        NSApp.terminate(nil)
        return true
    }

    func icon(_ me: URL) {
        let spot = home.appendingPathComponent("Desktop/" + name)
        if UserDefaults.standard.bool(forKey: "icon") || files.fileExists(atPath: spot.path) { return }  // once; the owner may throw it away
        if let mark = try? me.bookmarkData(options: .suitableForBookmarkFile, includingResourceValuesForKeys: nil, relativeTo: nil), (try? URL.writeBookmarkData(mark, to: spot)) != nil { UserDefaults.standard.set(true, forKey: "icon") }
    }

    /// The folder of the installed studio, or nil when there is none yet.
    func studio() -> URL? {
        let plist = home.appendingPathComponent("Library/LaunchAgents/\(service).plist")
        guard let d = NSDictionary(contentsOf: plist), let a = d["ProgramArguments"] as? [String], let script = a.last else { return nil }
        let dir = URL(fileURLWithPath: script).deletingLastPathComponent().deletingLastPathComponent()
        return files.isExecutableFile(atPath: dir.appendingPathComponent(".venv/bin/ufiles").path) ? dir : nil
    }

    func begin() {
        if busy { return }
        busy = true
        page("Opening the studio", "", 0)
        guard let dir = studio() else { install(); return }
        DispatchQueue.global().async {
            let (ok, said) = self.run("/bin/bash", [dir.appendingPathComponent("scripts/open.sh").path], ["UFILES_APP": "1"])
            let url = said.split(separator: "\n").last { $0.hasPrefix("http://127.0.0.1:") }.map(String.init)
            DispatchQueue.main.async {
                self.busy = false
                if ok, let url = url, let u = URL(string: url) { self.root = url; self.go(u) } else { self.stuck("The studio did not start", "Restart your Mac and open this app again. If it still does not start, install it again: your videos and settings are kept.") }
            }
        }
    }

    // The studio can answer before the waiting page has loaded. Asked for too early its page is dropped without a word, so it waits for that, and is asked for again until it is there.
    var next: URL?, there = false, tries = 0
    func go(_ u: URL) { next = u; there = false; tries = 0; if !web.isLoading { ask() }; watch() }
    func ask() { if let u = next { next = nil; note("asks for the studio"); web.load(URLRequest(url: u)) } }
    func watch() {
        DispatchQueue.main.asyncAfter(deadline: .now() + 6) {
            if self.there || self.busy || self.root.isEmpty { return }
            self.tries += 1; self.note("not there yet, try \(self.tries)")
            if self.tries > 20 { self.stuck("The studio did not open", "It is running, but its page does not load. Restart your Mac and open this app again."); return }
            if !self.web.isLoading || self.tries % 3 == 0 { self.next = URL(string: self.root); self.ask() }
            self.watch()
        }
    }
    func note(_ s: String) {  // for the automatic test only
        guard let to = ProcessInfo.processInfo.environment["STUDIO_SNAP"], let d = "\(Date()) \(s)\n".data(using: .utf8) else { return }
        if let h = FileHandle(forWritingAtPath: to + ".log") { h.seekToEndOfFile(); h.write(d); h.closeFile() } else { try? d.write(to: URL(fileURLWithPath: to + ".log")) }
    }

    // ------------------------------------------------ installing
    static let steps: [(String, String)] = [("Studio folder", "Getting ready"), ("Updating the studio", "Copying the studio"), ("Installing uv", "Getting the tools"), ("1/5", "Getting the tools"), ("2/5", "Installing the 3D studio"),
        ("3/5", "Downloading the narrator's voice"), ("4/5", "Downloading rocks, trees and skies"), ("5/5", "Getting the script writer"), ("Writing program", "Installing the script writer"), ("This Mac", "Testing how fast your Mac draws"), ("Making the app", "Starting the studio"), ("Done", "Starting the studio")]

    func install() {
        busy = true; tail = []; step = 0
        page("Getting ready", "", 0.02)
        let awake = ProcessInfo.processInfo.beginActivity(options: [.idleSystemSleepDisabled, .userInitiated], reason: "Installing the studio")
        DispatchQueue.global().async {
            let from = files.temporaryDirectory.appendingPathComponent("studio-" + UUID().uuidString)
            try? files.createDirectory(at: from, withIntermediateDirectories: true)
            let pack = Bundle.main.url(forResource: "studio", withExtension: "tar.gz")
            guard let pack = pack, self.run("/usr/bin/tar", ["xzf", pack.path, "-C", from.path]).0 else { self.over(false, awake); return }
            let p = Process(), pipe = Pipe()
            p.executableURL = URL(fileURLWithPath: "/bin/bash"); p.arguments = [from.appendingPathComponent("scripts/mac.sh").path]
            p.environment = ProcessInfo.processInfo.environment.merging(["UFILES_APP": "1", "LC_ALL": "en_US.UTF-8"]) { $1 }
            p.currentDirectoryURL = home; p.standardOutput = pipe; p.standardError = pipe; p.standardInput = FileHandle.nullDevice
            self.setup = p
            do { try p.run() } catch { self.over(false, awake); return }
            var rest = Data()
            while true {
                let d = pipe.fileHandleForReading.availableData
                if d.isEmpty { break }
                rest.append(d)
                while let i = rest.firstIndex(where: { $0 == 10 || $0 == 13 }) {
                    let line = String(decoding: rest[rest.startIndex..<i], as: UTF8.self); rest.removeSubrange(rest.startIndex...i)
                    DispatchQueue.main.async { self.heard(line) }
                }
            }
            p.waitUntilExit()
            try? files.removeItem(at: from)
            self.over(p.terminationStatus == 0, awake)
        }
    }

    func heard(_ raw: String) {
        let line = raw.replacingOccurrences(of: "\u{1B}\\[[0-9;]*[A-Za-z]", with: "", options: .regularExpression).trimmingCharacters(in: .whitespaces)
        if line.isEmpty { return }
        tail = Array((tail + [line]).suffix(40))
        if raw.contains("\u{1B}[1m"), let i = App.steps.firstIndex(where: { line.hasPrefix($0.0) }), i >= step { step = i }
        page(App.steps[step].1, String(line.prefix(90)), 0.04 + 0.92 * Double(step) / Double(App.steps.count - 1))
    }

    func over(_ ok: Bool, _ awake: NSObjectProtocol) {
        DispatchQueue.main.async {
            ProcessInfo.processInfo.endActivity(awake); self.setup = nil; self.busy = false
            if ok, self.studio() != nil { self.begin(); return }
            self.stuck("The install stopped", "Check that this Mac is online and has 20 GB free, then try again. It carries on from where it stopped.")
        }
    }

    // ------------------------------------------------ the page shown before the studio's own
    var shown = false
    func page(_ title: String, _ line: String, _ part: Double) { draw(["title": title, "line": line, "part": part, "first": studio() == nil]) }
    func stuck(_ title: String, _ help: String) { draw(["title": title, "line": help, "log": tail.joined(separator: "\n"), "retry": true, "first": studio() == nil]) }
    var last: [String: Any] = [:]
    func draw(_ d: [String: Any]) {
        last = d
        if !shown || web.url?.isFileURL != true {
            shown = true
            if let u = Bundle.main.url(forResource: "wait", withExtension: "html") { web.loadFileURL(u, allowingReadAccessTo: u.deletingLastPathComponent()) }
        } else { push() }
    }
    func push() {
        guard let j = try? JSONSerialization.data(withJSONObject: last), let s = String(data: j, encoding: .utf8) else { return }
        web.evaluateJavaScript("typeof show === 'function' && show(\(s))")
    }

    // ------------------------------------------------ browsing
    func webView(_ w: WKWebView, didFinish n: WKNavigation!) { note("loaded \(w.url?.absoluteString ?? "-")"); if w.url?.isFileURL == true { push(); ask() } else { there = true; shown = false; snap() } }
    func webView(_ w: WKWebView, didFail n: WKNavigation!, withError e: Error) { note("broke off: \(e)") }
    func webView(_ w: WKWebView, didFailProvisionalNavigation n: WKNavigation!, withError e: Error) {
        note("failed: \(e)")
        if (e as NSError).code == NSURLErrorCancelled || (e as NSError).code == 102 { return }  // it became a download
        DispatchQueue.main.asyncAfter(deadline: .now() + 2) { self.begin() }
    }
    func webViewWebContentProcessDidTerminate(_ w: WKWebView) { begin() }

    func webView(_ w: WKWebView, decidePolicyFor a: WKNavigationAction, decisionHandler done: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let u = a.request.url else { done(.cancel); return }
        if u.scheme == "studio" { done(.cancel); if u.host == "retry" { studio() == nil ? install() : begin() }; if u.host == "again" { install() }; return }
        if u.isFileURL || u.absoluteString.hasPrefix(root + "/") || u.absoluteString == root { done(a.shouldPerformDownload ? .download : .allow); return }
        done(.cancel)
        if ["http", "https", "mailto"].contains(u.scheme ?? "") { NSWorkspace.shared.open(u) }  // the rest of the web belongs in the owner's browser
    }
    func webView(_ w: WKWebView, decidePolicyFor r: WKNavigationResponse, decisionHandler done: @escaping (WKNavigationResponsePolicy) -> Void) { done(r.canShowMIMEType ? .allow : .download) }
    func webView(_ w: WKWebView, createWebViewWith c: WKWebViewConfiguration, for a: WKNavigationAction, windowFeatures f: WKWindowFeatures) -> WKWebView? {
        if let u = a.request.url, ["http", "https"].contains(u.scheme ?? "") { NSWorkspace.shared.open(u) }
        return nil
    }

    func webView(_ w: WKWebView, navigationAction a: WKNavigationAction, didBecome d: WKDownload) { d.delegate = self }
    func webView(_ w: WKWebView, navigationResponse r: WKNavigationResponse, didBecome d: WKDownload) { d.delegate = self }
    func download(_ d: WKDownload, decideDestinationUsing r: URLResponse, suggestedFilename s: String, completionHandler done: @escaping (URL?) -> Void) {
        let folder = home.appendingPathComponent("Downloads"), base = (s as NSString).deletingPathExtension, ext = (s as NSString).pathExtension
        var to = folder.appendingPathComponent(s), n = 2
        while files.fileExists(atPath: to.path) { to = folder.appendingPathComponent("\(base) \(n)" + (ext.isEmpty ? "" : "." + ext)); n += 1 }
        saved[ObjectIdentifier(d)] = to; done(to)
    }
    func downloadDidFinish(_ d: WKDownload) { if let u = saved.removeValue(forKey: ObjectIdentifier(d)) { NSWorkspace.shared.activateFileViewerSelecting([u]) } }
    func download(_ d: WKDownload, didFailWithError e: Error, resumeData: Data?) { ask("The download did not finish. Try once more.", ["OK"]) { _ in } }

    func ask(_ text: String, _ buttons: [String], _ done: @escaping (Bool) -> Void) {
        let a = NSAlert(); a.messageText = text; buttons.forEach { a.addButton(withTitle: $0) }
        a.beginSheetModal(for: window) { done($0 == .alertFirstButtonReturn) }
    }
    func webView(_ w: WKWebView, runJavaScriptAlertPanelWithMessage m: String, initiatedByFrame f: WKFrameInfo, completionHandler done: @escaping () -> Void) { ask(m, ["OK"]) { _ in done() } }
    func webView(_ w: WKWebView, runJavaScriptConfirmPanelWithMessage m: String, initiatedByFrame f: WKFrameInfo, completionHandler done: @escaping (Bool) -> Void) { ask(m, ["OK", "Cancel"], done) }
    func webView(_ w: WKWebView, runOpenPanelWith p: WKOpenPanelParameters, initiatedByFrame f: WKFrameInfo, completionHandler done: @escaping ([URL]?) -> Void) {
        let o = NSOpenPanel(); o.allowsMultipleSelection = p.allowsMultipleSelection
        o.beginSheetModal(for: window) { done($0 == .OK ? o.urls : nil) }
    }

    // ------------------------------------------------ closing
    func applicationShouldTerminateAfterLastWindowClosed(_ a: NSApplication) -> Bool { true }
    func windowShouldClose(_ w: NSWindow) -> Bool { NSApp.terminate(nil); return false }
    func applicationShouldTerminate(_ a: NSApplication) -> NSApplication.TerminateReply {
        guard let p = setup, p.isRunning else { return .terminateNow }
        ask("The studio is still installing. Stop now? It carries on the next time you open it.", ["Keep installing", "Stop"]) { keep in
            if !keep { _ = self.run("/bin/sh", ["-c", "end() { for c in $(pgrep -P $1); do end $c; done; kill $1 2>/dev/null; }; end $0", String(p.processIdentifier)]) }  // and everything it started
            NSApp.reply(toApplicationShouldTerminate: !keep)
        }
        return .terminateLater
    }
    func applicationShouldHandleReopen(_ a: NSApplication, hasVisibleWindows v: Bool) -> Bool { window?.makeKeyAndOrderFront(nil); return true }

    @objc func reload() { if web.url?.isFileURL == true { begin() } else { web.reload() } }
    func menu() {
        func sub(_ title: String, _ items: [(String, Selector, String)]) -> NSMenuItem {
            let i = NSMenuItem(), m = NSMenu(title: title); i.submenu = m
            for (t, s, k) in items { t == "-" ? m.addItem(.separator()) : m.addItem(NSMenuItem(title: t, action: s, keyEquivalent: k)) }
            return i
        }
        let bar = NSMenu()
        bar.addItem(sub(name, [("Hide", #selector(NSApplication.hide(_:)), "h"), ("Close (the studio keeps working)", #selector(NSApplication.terminate(_:)), "q")]))
        bar.addItem(sub("Edit", [("Undo", Selector(("undo:")), "z"), ("Redo", Selector(("redo:")), "Z"), ("-", #selector(reload), ""), ("Cut", #selector(NSText.cut(_:)), "x"), ("Copy", #selector(NSText.copy(_:)), "c"), ("Paste", #selector(NSText.paste(_:)), "v"), ("Select All", #selector(NSText.selectAll(_:)), "a")]))
        bar.addItem(sub("View", [("Reload", #selector(reload), "r"), ("Full Screen", #selector(NSWindow.toggleFullScreen(_:)), "f")]))
        bar.addItem(sub("Window", [("Minimize", #selector(NSWindow.performMiniaturize(_:)), "m"), ("Close", #selector(NSWindow.performClose(_:)), "w")]))
        NSApp.mainMenu = bar
    }

    /// For the automatic test: a picture of the window, and what a script in the page answers.
    func snap() {
        guard let to = ProcessInfo.processInfo.environment["STUDIO_SNAP"] else { return }
        DispatchQueue.main.asyncAfter(deadline: .now() + 4) {
            self.web.callAsyncJavaScript(ProcessInfo.processInfo.environment["STUDIO_JS"] ?? "return document.title", arguments: [:], in: nil, in: .page) { r in
                try? "\(r)".write(toFile: to + ".txt", atomically: true, encoding: .utf8)
                self.web.takeSnapshot(with: nil) { i, _ in
                    if let t = i?.tiffRepresentation, let b = NSBitmapImageRep(data: t), let png = b.representation(using: .png, properties: [:]) { try? png.write(to: URL(fileURLWithPath: to)) }
                }
            }
        }
    }

    func run(_ path: String, _ args: [String], _ env: [String: String] = [:]) -> (Bool, String) {
        let p = Process(), out = Pipe()
        p.executableURL = URL(fileURLWithPath: path); p.arguments = args; p.standardOutput = out; p.standardError = FileHandle.nullDevice
        p.environment = ProcessInfo.processInfo.environment.merging(env) { $1 }
        do { try p.run() } catch { return (false, "") }
        let d = out.fileHandleForReading.readDataToEndOfFile(); p.waitUntilExit()
        return (p.terminationStatus == 0, String(decoding: d, as: UTF8.self))
    }
}

let app = NSApplication.shared, me = App()
app.setActivationPolicy(.regular); app.delegate = me; app.run()
