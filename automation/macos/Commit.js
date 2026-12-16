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

function run(args) {
    const mode = args[0], pid = Number(args[1]), message = args[2]
    requireValue(/^[1-9]\d{0,9}$/.test(args[1]) && pid <= 2147483647 &&
        ((["diagnose", "check"].includes(mode) && args.length === 2) ||
        (mode === "submit" && args.length === 3 && message.trim() && message.length <= 200 &&
            !/[\x00-\x1f\x7f]/.test(message))), "Usage: diagnose PID | check PID | submit PID MESSAGE")
    const studio = $.NSRunningApplication.runningApplicationWithProcessIdentifier(pid)
    requireValue(studio && studio.bundleIdentifier.js === "com.Roblox.RobloxStudio", "Wrong Studio PID")
    const app = $.AXUIElementCreateApplication(pid)
    if (mode === "diagnose") {
        const win = read(app, "AXFocusedWindow")
        requireValue(matches(read(win, "AXRole"), "AXWindow"), "No accessible Studio window")
        return "READ ONLY: PID " + pid + " window readable, modal=" + enabled(win, "AXModal")
    }
    const original = inspect(app, "")
    if (mode === "check") return "READY: PID " + pid + " empty commit modal, foreground=" + Boolean(studio.active)
    // Only a fresh approved submit may acquire focus, never a diagnostic.
    if (!studio.active) {
        requireValue(studio.activateWithOptions($.NSApplicationActivateIgnoringOtherApps), "Activation failed")
        for (let i = 0; i < 20 && !studio.active; i++) delay(0.05)
    }
    function verify(text) {
        const current = inspect(app, text)
        requireValue(original.every((el, i) => $.CFEqual(el, current[i])), "Commit controls changed")
        requireValue(!studio.terminated && studio.active && enabled(app, "AXFrontmost") &&
            $.CFEqual(original[0], read(app, "AXFocusedWindow")), "Studio lost focus")
    }
    verify("")
    requireValue($.AXUIElementSetAttributeValue(original[1], $("AXValue"), $(message)) === 0,
        "Cannot set message")
    delay(0.2)
    requireValue(enabled(original[2], "AXEnabled"), "Commit unavailable")
    verify(message)
    requireValue($.AXUIElementPerformAction(original[2], $("AXPress")) === 0,
        "Submission uncertain; inspect Studio, do not retry")
    return "SUBMIT REQUESTED: verify draft removal and shared source in Studio."
}
