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
	else if (modeName is "diagnose" or modeName is "check") and (count argv) ≤ 2 then
		set approvedPID to 0
		if (count argv) is 2 then
			set approvedPID to (item 2 of argv) as integer
			if approvedPID < 1 then error "Invalid Studio PID."
		end if
	else
		error "Usage: diagnose [PID] | check [PID] | submit <verified Studio PID> <approved message>"
	end if
	tell application "System Events"
		-- A process resolved by name can alias another Studio instance. Keep an ID reference.
		set studioIDs to id of every application process whose bundle identifier is "com.Roblox.RobloxStudio"
		if (count studioIDs) is 0 then error "No Roblox Studio process found."
		if approvedPID is 0 and (count studioIDs) > 1 then
			set candidates to ""
			set pidList to unix id of every application process whose bundle identifier is "com.Roblox.RobloxStudio"
			repeat with candidate in pidList
				set candidates to candidates & " " & ((contents of candidate) as string)
			end repeat
			error "Multiple Studio processes. Supply a verified PID. Candidates:" & candidates
		end if
		set selectedID to missing value
		repeat with itemID in studioIDs
			set procID to contents of itemID
			if approvedPID is 0 or (unix id of application process id procID) is approvedPID then
				if selectedID is not missing value then error "Ambiguous Studio PID."
				set selectedID to procID
			end if
		end repeat
		if selectedID is missing value then error "Verified Studio PID is no longer running."
		set studio to a reference to application process id selectedID
		set studioPID to unix id of studio
		if approvedPID is not 0 and studioPID is not approvedPID then error "Studio PID changed."
		if modeName is "diagnose" then
			if role of studio is not "AXApplication" then error "Accessibility application role unavailable."
			set windowCount to count of windows of studio
			if windowCount is 0 then error "System Events and Accessibility application role readable, but no Studio windows exposed for PID " & studioPID & ". Window access unverified."
			set roleName to role of window 1 of studio
			return "READ ONLY: PID " & studioPID & " System Events window readable: " & roleName & ". Commit controls untested."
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
