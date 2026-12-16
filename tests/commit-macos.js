
// Append to Commit.js in osascript. Replace all desktop access with synthetic controls.
const executeCommit = run
run = function () {
    const controls = [{}, {}, {}]
    let value = "", presses = 0, activations = 0, scenario
    const studio = {
        bundleIdentifier: {js: "com.Roblox.RobloxStudio"},
        activateWithOptions() {
            activations++
            this.active = true
            return true
        }
    }
    const mock = {
        NSRunningApplication: {runningApplicationWithProcessIdentifier: () => studio},
        AXUIElementCreateApplication: () => ({}),
        CFEqual: (a,b) => a === b,
        AXUIElementSetAttributeValue(field, key, text) {
            value = text.js
            if (scenario === "lost") studio.active = false
            return 0
        },
        AXUIElementPerformAction(button) {
            requireValue(button === controls[2] && value === "Test" && studio.active, "Unsafe press")
            presses++
            return 0
        }
    }
    const simulate = Function("$", "inspect", "enabled", "read", "requireValue", "delay",
        "return (" + executeCommit.toString() + ")")(Object.assign(x => ({js:x}), mock),
        (_, expected) => {
            requireValue(value === expected, "Text mismatch")
            return scenario === "changed" && studio.active ? [{}, {}, {}] : controls
        }, () => true, () => controls[0], requireValue, () => {})
    studio.active = false
    requireValue(simulate(["check","123"]).startsWith("READY") && !activations, "Check changed focus")
    for (scenario of ["changed", "lost", "ok"]) {
        studio.active = false
        value = ""
        let failure = ""
        try { simulate(["submit","123","Test"]) } catch (err) { failure = err.message }
        if (scenario === "changed") requireValue(failure === "Commit controls changed" && !value, failure)
        if (scenario === "lost") requireValue(failure === "Studio lost focus", failure)
        if (scenario === "ok") requireValue(!failure, failure)
        requireValue(presses === (scenario === "ok" ? 1 : 0), "Unexpected submission count")
    }
    return "PASS: read-only check, changed controls, lost focus, single submission"
}
