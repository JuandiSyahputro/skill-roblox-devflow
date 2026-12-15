-- One-shot native dialog helper. The caller verifies the Studio place and draft selection.
on collectControls(dlg)
	tell application "System Events"
		-- Resolve the list first: iterating the live specifier raises -1700 in Studio.
		set dialogItems to entire contents of dlg
		set messageFields to {}
		set commitButtons to {}
		repeat with itemRef in dialogItems
			set el to contents of itemRef
			set elementRole to role of el
			if elementRole is in {"AXTextField", "AXTextArea"} then
				if enabled of el then set end of messageFields to el
			else if elementRole is "AXButton" then
				if (name of el) is in {"Commit", "Submit"} then set end of commitButtons to el
			end if
		end repeat
		return {messageFields, commitButtons}
	end tell
end collectControls

on run argv
	if (count argv) is 0 then set argv to {"check"}
	set modeName to item 1 of argv
	if modeName is "submit" and (count argv) is 3 then
		set approvedPID to (item 2 of argv) as integer
		set msg to item 3 of argv
		if approvedPID < 1 or msg is "" or (length of msg) > 200 or msg contains return or msg contains linefeed or msg contains tab then error "Invalid PID or message."
	else if modeName is not "check" or (count argv) is not 1 then
		error "Usage: check | submit <verified Studio PID> <approved message>"
	end if
	tell application "System Events"
		set studios to every application process whose bundle identifier is "com.Roblox.RobloxStudio"
		if (count studios) is not 1 then error "Expected exactly one Roblox Studio process."
		set studio to item 1 of studios
		set studioPID to unix id of studio
		if modeName is "submit" then
			if studioPID is not approvedPID then error "Studio PID changed."
		end if
		if not (frontmost of studio) then error "Bring the verified Roblox Studio dialog to the front."
		set dlg to value of attribute "AXFocusedWindow" of studio
		if exists sheet 1 of dlg then set dlg to sheet 1 of dlg
		set dialogTitle to name of dlg
		if dialogTitle is not in {"Commit Draft", "Commit Drafts", "Commit Scripts", "Commit Script Changes"} then error "Unrecognized commit window."
		if not ((value of attribute "AXModal" of dlg) as boolean) then error "Expected a modal dialog."
		set {messageFields, commitButtons} to my collectControls(dlg)
		if (count messageFields) is not 1 or (count commitButtons) is not 1 then error "Missing or ambiguous commit controls."
		set fieldRef to item 1 of messageFields
		set buttonRef to item 1 of commitButtons
		if (value of fieldRef) is not "" then error "Message already populated; review manually."
		if modeName is "check" then return "READY: " & dialogTitle & " PID " & studioPID
		set value of fieldRef to msg
		delay 0.2
		if not (frontmost of studio) or (unix id of studio) is not approvedPID then error "Studio focus changed."
		set activeDialog to value of attribute "AXFocusedWindow" of studio
		if exists sheet 1 of activeDialog then set activeDialog to sheet 1 of activeDialog
		if activeDialog is not dlg or (name of activeDialog) is not dialogTitle then error "Dialog changed."
		considering case
			if (value of fieldRef) is not msg then error "Message verification failed."
		end considering
		if not (enabled of buttonRef) or (name of buttonRef) is not in {"Commit", "Submit"} then error "Commit unavailable."
		perform action "AXPress" of buttonRef
		return "SUBMIT REQUESTED: verify draft removal and shared source in Studio."
	end tell
end run
