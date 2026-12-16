
// Append to Commit.js in osascript. Replace all desktop access with synthetic controls.
const executeCommit = run
run = function () {
    const controls = [{}, {}, {}]
    let value = "", presses = 0, activations = 0, scenario, ticks = 0
    const studio = {
        bundleIdentifier: {js: "com.Roblox.RobloxStudio"},
        activateWithOptions() {
            activations++
            this.active = scenario !== "cached"
            return true
        }
    }
    const mock = {
        NSDate: {dateWithTimeIntervalSinceNow: seconds => seconds},
        NSRunLoop: {currentRunLoop: {runUntilDate(seconds) {
            ticks++
            if (scenario === "cached" && seconds === 0.05) studio.active = true
            if (scenario === "lost" && value) studio.active = false
            if (scenario === "regression" && ticks === 2) studio.active = false
        }}},
        NSRunningApplication: {runningApplicationWithProcessIdentifier: () => studio},
        AXUIElementCreateApplication: () => ({}),
        CFEqual: (a,b) => a === b,
        AXUIElementSetAttributeValue(field, key, text) {
            value = text.js
            if (scenario === "terminated") studio.terminated = true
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
        }, (_, key) => {
            if (key !== "AXFrontmost") return true
            if (scenario === "disagree") return true
            if (scenario === "cached") return activations > 0
            if (scenario === "timeout" || scenario === "regression") return false
            if (scenario === "delayed") return ticks >= 4
            if (scenario === "lostAX" && value) return false
            return studio.active
        }, () => scenario === "window" && value ? {} : controls[0], requireValue, () => {})
    studio.active = false
    requireValue(simulate(["check","123"]).startsWith("READY") && !activations, "Check changed focus")
    for (scenario of ["changed", "lost", "lostAX", "window", "terminated", "disagree",
                      "timeout", "regression", "delayed", "cached", "ok"]) {
        studio.active = false
        studio.terminated = false
        ticks = presses = activations = 0
        value = ""
        let failure = ""
        try { simulate(["submit","123","Test"]) } catch (err) { failure = err.message }
        if (scenario === "changed") requireValue(failure === "Commit controls changed" && !value, failure)
        if (scenario === "lost" || scenario === "lostAX") requireValue(failure.startsWith("Studio lost focus before press"), failure)
        if (scenario === "window") requireValue(failure === "Focused window changed before press", failure)
        if (scenario === "terminated") requireValue(failure === "Studio terminated", failure)
        if (scenario === "disagree") requireValue(failure.includes("disagreement") && !value, failure)
        if (scenario === "timeout") requireValue(failure.startsWith("Studio lost focus before edit") && !value, failure)
        if (scenario === "regression") requireValue(failure.includes("during activation") && !value, failure)
        const success = scenario === "ok" || scenario === "delayed" || scenario === "cached"
        if (success) requireValue(!failure, failure)
        requireValue(activations === (scenario === "disagree" ? 0 : 1), "Unexpected activation count")
        requireValue(presses === (success ? 1 : 0), "Unexpected submission count")
    }
    return "PASS: read-only check, cached AppKit state, delayed AX, changed controls, lost focus, single submission"
}
