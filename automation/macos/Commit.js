// Run with osascript -l JavaScript. Access the selected process directly:
// System Events can return an empty window list for a visible Studio modal.
ObjC.import("AppKit")
ObjC.import("ApplicationServices")
ObjC.bindFunction("AXUIElementCopyAttributeValue", ["int", ["void *", "id", "void **"]])
ObjC.bindFunction("AXUIElementSetAttributeValue", ["int", ["void *", "id", "id"]])
ObjC.bindFunction("AXUIElementPerformAction", ["int", ["void *", "id"]])
ObjC.bindFunction("CFArrayGetCount", ["long", ["void *"]])
ObjC.bindFunction("CFArrayGetValueAtIndex", ["void *", ["void *", "long"]])
ObjC.bindFunction("CFEqual", ["bool", ["void *", "void *"]])
ObjC.bindFunction("CFGetTypeID", ["long", ["void *"]])
ObjC.bindFunction("CFStringCompare", ["long", ["void *", "id", "long"]])
ObjC.bindFunction("CFBooleanGetValue", ["bool", ["void *"]])

function requireValue(ok, reason) {
    if (!ok) throw Error(reason)
}

function read(el, key, optional) {
    const out = Ref()
    const status = $.AXUIElementCopyAttributeValue(el, $(key), out)
    if (optional && (status === -25212 || status === -25205)) return null
    requireValue(status === 0, "Cannot read " + key + ": AX " + status)
    return out[0]
}

function matches(value, text) {
    return value && $.CFGetTypeID(value) === $.CFStringGetTypeID() &&
        Number($.CFStringCompare(value, $(text), 0)) === 0
}

function enabled(el, key) {
    const value = read(el, key)
    return $.CFGetTypeID(value) === $.CFBooleanGetTypeID() && $.CFBooleanGetValue(value)
}

function inspect(app, message) {
    const dlg = read(app, "AXFocusedWindow")
    const title = read(dlg, "AXTitle")
    const titles = ["Commit Draft", "Commit Drafts", "Commit Scripts", "Commit Script Changes"]
    requireValue(titles.some(t => matches(title, t)) && enabled(dlg, "AXModal"),
        "Expected the verified Studio commit modal")
    const fields = [], buttons = []
    let count = 0
    function visit(el, depth) {
        requireValue(++count <= 256 && depth <= 12, "Unexpected dialog layout")
        const role = read(el, "AXRole")
        if (matches(role, "AXTextField") || matches(role, "AXTextArea")) {
            if (enabled(el, "AXEnabled")) fields.push(el)
        } else if (matches(role, "AXButton")) {
            const label = read(el, "AXTitle", true)
            if (matches(label, "Commit") || matches(label, "Submit")) buttons.push(el)
        }
        const children = read(el, "AXChildren", true)
        if (children) {
            for (let i = 0; i < $.CFArrayGetCount(children); i++) {
                visit($.CFArrayGetValueAtIndex(children, i), depth + 1)
            }
        }
    }
    visit(dlg, 0)
    requireValue(fields.length === 1 && buttons.length === 1, "Missing or ambiguous commit controls")
    requireValue(matches(read(fields[0], "AXValue"), message), "Unexpected message; review manually")
    return [dlg, fields[0], buttons[0]]
}

// Only Studio's local-copy command. Never use Save, Save As, or Publish menu items.
function children(el) {
    const list = read(el, "AXChildren", true), result = []
    if (list) for (let i = 0; i < $.CFArrayGetCount(list); i++)
        result.push($.CFArrayGetValueAtIndex(list, i))
    return result
}

function uniqueControl(list, key, text) {
    const found = list.filter(el => matches(read(el, key, true), text))
    requireValue(found.length === 1, "Missing or ambiguous " + text)
    return found[0]
}

function copyMenu(app, title) {
    const win = read(app, "AXFocusedWindow")
    requireValue(matches(read(win, "AXTitle"), title) && !enabled(win, "AXModal"), "Wrong place window")
    const file = uniqueControl(children(read(app, "AXMenuBar")), "AXTitle", "File")
    const menu = uniqueControl(children(file), "AXRole", "AXMenu")
    const item = uniqueControl(children(menu), "AXTitle", "Download a Copy")
    requireValue(enabled(item, "AXEnabled"), "Local copy unavailable")
    return [win, item]
}

function downloadCopy(app, original, title, filename, focused, tick) {
    const current = copyMenu(app, title)
    requireValue(original.every((el, i) => $.CFEqual(el, current[i])) && focused(), "Export target changed")
    requireValue($.AXUIElementPerformAction(current[1], $("AXPress")) === 0, "Inspect Studio; do not retry")
    for (let i = 0; i < 60 && $.CFEqual(original[0], read(app, "AXFocusedWindow")); i++) tick(0.05)
    function panel(value) {
        const dlg = read(app, "AXFocusedWindow")
        requireValue(enabled(dlg, "AXModal") && matches(read(dlg, "AXTitle"), "Download a Copy"),
            "Expected Download a Copy panel")
        const controls = children(uniqueControl(children(dlg), "AXRole", "AXSplitGroup"))
        const field = uniqueControl(controls, "AXIdentifier", "saveAsNameTextField")
        const button = uniqueControl(controls, "AXIdentifier", "OKButton")
        const folder = uniqueControl(controls, "AXIdentifier", "where popup")
        requireValue(matches(read(folder, "AXValue"), "Documents") && matches(read(button, "AXTitle"), "Save") &&
            enabled(field, "AXEnabled") && matches(read(field, "AXValue"), value) && focused(),
            "Check folder, name and focus; finish the local copy manually")
        return [dlg, field, button]
    }
    const first = panel("")
    requireValue($.AXUIElementSetAttributeValue(first[1], $("AXValue"), $(filename)) === 0, "Cannot set name")
    tick(0.25)
    const last = panel(filename)
    requireValue(first.every((el, i) => $.CFEqual(el, last[i])) && enabled(last[2], "AXEnabled") &&
        $.CFEqual(last[0], read(app, "AXFocusedWindow")) && focused(), "Export controls changed")
    requireValue($.AXUIElementPerformAction(last[2], $("AXPress")) === 0, "Export uncertain; do not retry")
    return "COPY REQUESTED: " + filename
}

function experienceMenu(name) {
    const studios = ObjC.unwrap($.NSRunningApplication.runningApplicationsWithBundleIdentifier("com.Roblox.RobloxStudio"))
    const active = studios.filter(studio => studio.active)
    requireValue(active.length === 1 && name && !/[\/\r\n]/.test(name), "Focus the local Studio place")
    const app = $.AXUIElementCreateApplication(active[0].processIdentifier)
    function target() {
        requireValue(enabled(app,"AXFrontmost"), "Studio lost focus")
        const windows = read(app,"AXWindows"), found = []
        for (let i=0; i<$.CFArrayGetCount(windows); i++) {
            const win = $.CFArrayGetValueAtIndex(windows,i)
            requireValue(!enabled(win,"AXModal"), "Resolve the open dialog first")
            const title = read(win,"AXTitle",true)
            if (title && ObjC.castRefToObject(title).js.split("/").pop() === name+" - Roblox Studio") found.push(win)
        }
        requireValue(found.length===1, "Wrong local place window")
        const file = uniqueControl(children(read(app,"AXMenuBar")),"AXTitle","File")
        const menu = children(uniqueControl(children(file),"AXRole","AXMenu"))
        uniqueControl(menu,"AXTitle","Save to File")
        const item = uniqueControl(menu,"AXTitle","Save to Roblox")
        requireValue(enabled(item,"AXEnabled"), "Save to Roblox unavailable")
        return [found[0],item]
    }
    const first = target(), last = target()
    requireValue(first.every((v,i)=>$.CFEqual(v,last[i])), "Studio changed")
    requireValue($.AXUIElementPerformAction(last[1],$("AXPress"))===0, "Inspect Studio; do not retry")
    return "DIALOG REQUESTED"
}

function run(args) {
    if (args[0]==="experience" && args.length===2) return experienceMenu(args[1])
    const mode = args[0], pid = Number(args[1]), message = args[2]
    requireValue(/^[1-9]\d{0,9}$/.test(args[1]) && pid <= 2147483647 &&
        ((mode === "backup" && args.length === 4 && /^.+ - Roblox Studio$/.test(message) &&
            /^DevFlow-[a-f0-9]{32}\.rbxl$/.test(args[3])) ||
        (["diagnose", "check"].includes(mode) && args.length === 2) ||
        (mode === "submit" && args.length === 3 && message.trim() && message.length <= 200 &&
            !/[\x00-\x1f\x7f]/.test(message))), "Usage: diagnose PID | check PID | submit PID MESSAGE")
    const studio = $.NSRunningApplication.runningApplicationWithProcessIdentifier(pid)
    requireValue(studio && studio.bundleIdentifier.js === "com.Roblox.RobloxStudio", "Wrong Studio PID")
    const app = $.AXUIElementCreateApplication(pid)
    // NSRunningApplication caches changing properties until the main run loop turns.
    // A plain delay can leave active/terminated stale even when AX has updated.
    function processEvents(seconds) {
        $.NSRunLoop.currentRunLoop.runUntilDate($.NSDate.dateWithTimeIntervalSinceNow(seconds))
    }
    function focusState() {
        requireValue(!studio.terminated, "Studio terminated")
        return {active: Boolean(studio.active), frontmost: enabled(app, "AXFrontmost")}
    }
    function foreground(state) {
        return state.active && state.frontmost
    }
    if (mode === "diagnose") {
        const win = read(app, "AXFocusedWindow")
        requireValue(matches(read(win, "AXRole"), "AXWindow"), "No accessible Studio window")
        return "READ ONLY: PID " + pid + " window readable, modal=" + enabled(win, "AXModal") +
            " focus=" + JSON.stringify(focusState())
    }
    const original = mode === "backup" ? copyMenu(app, message) : inspect(app, "")
    const initial = focusState()
    if (mode === "check") return "READY: PID " + pid + " empty commit modal, foreground=" +
        foreground(initial) + " focus=" + JSON.stringify(initial)
    // Only a fresh submit or local export may acquire focus, never a diagnostic.
    if (!initial.active && !initial.frontmost) {
        requireValue(studio.activateWithOptions($.NSApplicationActivateIgnoringOtherApps), "Activation failed")
        // AppKit and Accessibility can acknowledge activation at different times.
        // Wait only for our own request. Never reacquire a lost focus signal.
        let previous = initial
        for (let i = 0; i < 20; i++) {
            processEvents(0.05)
            const state = focusState()
            requireValue((!previous.active || state.active) && (!previous.frontmost || state.frontmost),
                "Studio lost focus during activation")
            if (foreground(state)) break
            previous = state
        }
    } else {
        requireValue(foreground(initial), "Studio focus disagreement before edit: " + JSON.stringify(initial))
    }
    if (mode === "backup") return downloadCopy(app, original, message, args[3],
        () => foreground(focusState()), processEvents)
    function verify(text) {
        const current = inspect(app, text)
        requireValue(original.every((el, i) => $.CFEqual(el, current[i])), "Commit controls changed")
        const stage = text ? "before press" : "before edit"
        const state = focusState()
        requireValue(foreground(state), "Studio lost focus " + stage + ": " + JSON.stringify(state))
        requireValue($.CFEqual(original[0], read(app, "AXFocusedWindow")), "Focused window changed " + stage)
    }
    verify("")
    requireValue($.AXUIElementSetAttributeValue(original[1], $("AXValue"), $(message)) === 0,
        "Cannot set message")
    processEvents(0.2)
    requireValue(enabled(original[2], "AXEnabled"), "Commit unavailable")
    verify(message)
    requireValue($.AXUIElementPerformAction(original[2], $("AXPress")) === 0,
        "Submission uncertain; inspect Studio, do not retry")
    return "SUBMIT REQUESTED: verify draft removal and shared source in Studio."
}
