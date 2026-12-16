local RunService = game:GetService("RunService")
local Storage = game:GetService("ServerStorage")
local History = game:GetService("ChangeHistoryService")
local Studio = game:GetService("StudioService")
local Project = require(script.Project)
if not RunService:IsEdit() then return end

local toolbar = plugin:CreateToolbar("Skill Roblox DevFlow")
local toggle = toolbar:CreateButton("SkillRobloxDevFlowSetup", "Open project and device setup", "", "Skill Roblox DevFlow")
toggle.ClickableWhenViewportHidden = true
local widget = plugin:CreateDockWidgetPluginGuiAsync("SkillRobloxDevFlowSetupV2",
    DockWidgetPluginGuiInfo.new(Enum.InitialDockState.Float,false,true,420,480,310,300))
widget.Title = "Skill Roblox DevFlow  /  Setup"
local panel = Instance.new("ScrollingFrame")
panel.Size = UDim2.fromScale(1,1)
panel.CanvasSize = UDim2.new()
panel.AutomaticCanvasSize = Enum.AutomaticSize.Y
panel.ScrollBarThickness = 5
panel.BackgroundColor3 = Color3.fromHex("101823")
panel.BorderSizePixel = 0
panel.Parent = widget
local layout = Instance.new("UIListLayout")
layout.HorizontalAlignment = Enum.HorizontalAlignment.Center
layout.SortOrder = Enum.SortOrder.LayoutOrder
layout.Padding = UDim.new(0,10)
layout.Parent = panel

local order = 0
local choices, current = {}, 0
local promptBox
local function focus(index, reveal)
    if choices[current] then choices[current].outline.Enabled = false end
    current = index
    local choice = choices[index]
    choice.outline.Enabled = true
    if reveal then
        local top = choice.item.AbsolutePosition.Y - panel.AbsolutePosition.Y
        local bottom = top + choice.item.AbsoluteSize.Y
        local height = panel.AbsoluteWindowSize.Y
        local delta = if index == 1 then -panel.CanvasPosition.Y
            elseif top < 6 then top - 6 elseif bottom > height - 6 then bottom - height + 6 else 0
        panel.CanvasPosition = Vector2.new(0,math.max(0,panel.CanvasPosition.Y + delta))
    end
end

-- Plugin widgets receive keyboard events through their own GuiObjects.
local function move(step)
    if promptBox and promptBox:IsFocused() then promptBox:ReleaseFocus() end
    focus((current - 1 + step) % #choices + 1,true)
end

local handled = {}
local function navigate(input)
    if not widget.Enabled or handled[input] or #choices == 0 then return end
    local keyCode = input.KeyCode
    local step = if keyCode == Enum.KeyCode.Up then -1 elseif keyCode == Enum.KeyCode.Down then 1 else 0
    if step == 0 and keyCode ~= Enum.KeyCode.Return and keyCode ~= Enum.KeyCode.KeypadEnter then return end
    handled[input] = true
    task.defer(function() handled[input] = nil end)
    if step ~= 0 then
        move(step)
    else
        choices[current].action()
    end
end
panel.InputBegan:Connect(navigate)

local function row(label, action, primary, isPrompt)
    order += 1
    local item = Instance.new(if action then "TextButton" elseif isPrompt then "TextBox" else "TextLabel")
    item.LayoutOrder = order
    item.Name = "Step" .. order
    item.Size = UDim2.new(1,-36,0,if action then 44 else 28)
    item.AutomaticSize = Enum.AutomaticSize.Y
    item.TextWrapped = true
    item.Text = label
    item.Font = if action then Enum.Font.GothamMedium else Enum.Font.Gotham
    item.TextSize = 15
    item.TextColor3 = Color3.fromHex(if primary then "082024" else "E6EDF7")
    item.BackgroundColor3 = Color3.fromHex(if primary then "64E1CD" else "29374B")
    if action then
        Instance.new("UICorner",item)
        local outline = Instance.new("UIStroke")
        outline.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
        outline.Color = Color3.fromHex("FFF1A8")
        outline.Thickness = 2
        outline.Enabled = false
        outline.Parent = item
        local index = #choices + 1
        choices[index] = {item=item,action=action,outline=outline}
        if index == 1 then focus(index,false) end
        item.Activated:Connect(function()
            focus(index,false)
            action()
        end)
    else
        item.BackgroundTransparency = 1
        item.TextXAlignment = Enum.TextXAlignment.Left
    end
    item.InputBegan:Connect(navigate)
    item.Parent = panel
    return item
end

local function agentPrompt(text)
    local box = row(text,nil,nil,true)
    promptBox = box
    box.ClearTextOnFocus = false
    box.TextEditable = false
    box.MultiLine = false
    box.TextColor3 = Color3.fromHex("BDEFE7")
    local index = #choices + 1
    local function selectAll()
        if promptBox ~= box or not widget.Enabled then return end
        focus(index,false)
        box.CursorPosition = 1
        box.SelectionStart = #text + 1
    end
    box.Focused:Connect(function() task.defer(selectAll) end)
    -- A focused TextBox consumes arrow keys before GuiObject.InputBegan.
    -- With the caret at the start, Up collapses to 1; Down moves to the next line.
    box:GetPropertyChangedSignal("SelectionStart"):Connect(function()
        if box.SelectionStart ~= -1 or not box:IsFocused() then return end
        task.defer(function()
            if widget.Enabled and promptBox == box and box:IsFocused()
                and current == index and box.SelectionStart == -1 and box.CursorPosition > 0 then
                move(if box.CursorPosition == 1 then -1 else 1)
            end
        end)
    end)
    row("Select prompt  ·  ⌘C / Ctrl+C to copy",function()
        box:CaptureFocus()
        task.defer(selectAll)
    end)
end

local function page(heading)
    choices, current, promptBox = {}, 0, nil
    for _,item in panel:GetChildren() do
        if item ~= layout then item:Destroy() end
    end
    order = 0
    panel.CanvasPosition = Vector2.zero
    row("\nSKILL ROBLOX DEVFLOW   /   "..heading)
    row("↑ ↓  Navigate     Enter  Choose").TextSize = 13
    row(string.format("%s\nExperience %.0f   •   Place %.0f",game.Name,game.GameId,game.PlaceId))
end

local function close() widget.Enabled = false end
local function key()
    return string.format("SkillRobloxDevFlowV2_%.0f_%.0f_%.0f",game.GameId,game.PlaceId,Studio:GetUserId())
end
local function releaseManager(root, stillCurrent, back)
    if not stillCurrent() then return end
    local environment = root:GetAttribute("Environment")
    local version = root:GetAttribute("CurrentVersion")
    local target = ({ALPHA="BETA", BETA="PRODUCTION"})[environment]
    local function refresh() releaseManager(root,stillCurrent,back) end
    page("RELEASE MANAGER")
    row(environment.."   /   v"..version)
    row("Back to device setup",back)
    if target then
        row("Compare "..environment.." → "..target,function()
            if not stillCurrent() then return end
            page("PROMOTION PREVIEW")
            row(environment.." v"..version.." → "..target)
            row("Select the destination with your agent. Review the diff and notes before approving any transfer.")
            if target=="PRODUCTION" then row("Production commits and saves are manual.") end
            agentPrompt(string.format("Load skill-roblox-devflow. Preview %s to %s promotion from universe %.0f, place %.0f, v%s. Verify both Edit sessions and compare checkpoints, pending changes and contributors. Show the title, description and backup plan. Do not write, save or publish.",environment,target,game.GameId,game.PlaceId,version))
            row("Back",refresh)
        end,true)
    end
    row("Rollback guidance",function()
        page("ROLLBACK REVIEW")
        row("Pause edits. Verify the destination IDs and backup checksum. In Window → Version History, open a local copy of the last good save and compare it with the current place.")
        row("Review outstanding drafts and newer team changes. Get separate approval before restoring. Recheck DevFlow history and workspace snapshots after restoration.")
        row("Back",refresh)
    end)
    local versions = root.Versions:GetChildren()
    table.sort(versions,function(a,b)
        local function keyFor(name)
            return (name:gsub("%d+",function(n) return string.rep("0",math.max(0,8-#n))..n end))
        end
        return keyFor(a.Name)>keyFor(b.Name)
    end)
    if #versions==0 then row("No recorded releases yet.") end
    for _,entry in versions do
        if entry:IsA("StringValue") then
            row(entry:GetAttribute("Title") or entry.Name,function()
                if not stillCurrent() or entry.Parent~=root.Versions then return end
                page("RELEASE DETAILS")
                row(entry:GetAttribute("Title") or entry.Name)
                local notes = entry:FindFirstChild("ReleaseNotes")
                row(if notes and notes:IsA("StringValue") then notes.Value else entry.Value)
                if entry:GetAttribute("SourceDigest") then
                    row(string.format("Source: %.0f / %.0f\nVerify the save in Version History.",entry:GetAttribute("SourceUniverseId"),entry:GetAttribute("SourcePlaceId")))
                end
                row("Back",refresh)
            end)
        end
    end
end

local function device(root, status)
    local sessionKey = key()
    local function stillCurrent()
        if RunService:IsEdit() and key() == sessionKey and root.Parent == Storage then return true end
        page("TARGET CHANGED")
        row("Reopen setup and verify the place and Studio account again.")
        row("Close",close)
        return false
    end
    page("DEVICE SETUP")
    row(root:GetAttribute("Environment").."   /   v"..root:GetAttribute("CurrentVersion"))
    row("Drafts Mode: "..(status or "Unverified"))
    row("Check Drafts Mode",function()
        if not stillCurrent() then return end
        page("CHECK DRAFTS MODE")
        row("Your agent can inspect both switches via Studio MCP. For a manual check, open File → Experience Settings → Basic Info.")
        row("If just enabled, all collaborators must leave the session. Rejoin and check again before editing scripts.")
        agentPrompt(string.format("Load skill-roblox-devflow. Check Enable Drafts Mode for universe %.0f, place %.0f in Studio. Report the visible setting and whether the session needs a restart. Do not change anything.",game.GameId,game.PlaceId))
        row("What did you see in Studio?")
        local function report(value)
            if stillCurrent() then device(root,value) end
        end
        row("Not sure / Back",function() report(nil) end)
        row("Off",function() report("Off (manual check)") end)
        row("Just enabled — restart pending",function() report("Restart pending") end)
        row("On in this session",function() report("On (manual check)") end)
    end)
    if status == "Restart pending" then
        row("Rejoin a fresh session after everyone leaves. Check Drafts Mode again.")
    elseif status ~= "On (manual check)" then
        row("Script edits may be shared immediately. Verify Drafts Mode before using AutoCommit.")
    end
    agentPrompt(string.format("Load skill-roblox-devflow. Verify universe %.0f and place %.0f in Edit mode. Compare workspace and installed tool versions. Inspect Team Create and Enable Drafts Mode visually via MCP and report session readiness. Initialize this device using the existing configuration.",game.GameId,game.PlaceId))
    row("macOS: Python 3.9+, Accessibility and System Events.\nWindows: Python 3.9+ and Windows PowerShell 5.1.\nBoth: Studio MCP in Edit mode. Use manual commit if native controls are unavailable.")
    row(if status == "On (manual check)" then "I finished local setup" else "Finish device setup only",function()
        if not stillCurrent() then return end
        plugin:SetSetting(sessionKey,true)
        close()
    end,true)
    row("Release Manager",function()
        releaseManager(root,stillCurrent,function() if stillCurrent() then device(root,status) end end)
    end)
    row("Remind me next time",close)
    row("Preview release notes",function()
        if not stillCurrent() then return end
        page("RELEASE NOTES")
        row("Copy this prompt to your agent for a read-only preview.")
        agentPrompt(string.format("Load skill-roblox-devflow. Generate a version title and description from all recorded %s changes for universe %.0f, place %.0f. Flag gaps. Preview only; do not save.",root:GetAttribute("Environment"),game.GameId,game.PlaceId))
        row("Back",function() if stillCurrent() then device(root,status) end end)
    end)
end
local function problem(message)
    page("REVIEW REQUIRED")
    row(tostring(message))
    row("Close",close)
end

local function review(environment, legacy)
    local uid,pid = game.GameId,game.PlaceId
    page("CONFIRM   /   "..environment)
    if legacy then
        row("Adopt v"..legacy:GetAttribute("CurrentVersion")..". Keep previous history linked and intact. Retire the old writer before using Skill Roblox DevFlow.")
    end
    row("Create ServerStorage.SkillRobloxDevFlow in this place. Setup does not save or publish. Commit approval is always required.")
    row(if environment == "PRODUCTION" then "Manual commits and saves only."
        elseif legacy then "Reuse existing automation flags, defaulting to manual."
        else "Automatic saves with notes enabled. Assisted commits require verified Drafts Mode and approval.")
    row("Confirm setup",function()
        if not RunService:IsEdit() or game.GameId ~= uid or game.PlaceId ~= pid then
            return problem("Studio target changed. Reopen setup.")
        end
        local recording = History:TryBeginRecording("SkillRobloxDevFlowSetup","Configure Skill Roblox DevFlow")
        if not recording then return problem("Studio is busy. Reopen setup later.") end
        local ok, result = pcall(function()
            local _,current = Project.inspect(Storage,uid,pid)
            assert(current == legacy,"Legacy profile changed")
            return Project.create(Storage,uid,pid,environment,legacy ~= nil)
        end)
        History:FinishRecording(recording,if ok then Enum.FinishRecordingOperation.Commit else Enum.FinishRecordingOperation.Cancel)
        if ok then device(result) else problem(result) end
    end,true)
    row("Cancel",close)
end

local function newExperience(refresh)
    page("NEW EXPERIENCE")
    row("This place is local. You can start work without publishing.")
    row("Drafts Mode: not applicable to local files.")
    row("Create a cloud experience",function()
        page("CREATE ON ROBLOX")
        row("Use File → Publish in Studio. Create a new game, choose its owner and keep access private. Skill Roblox DevFlow will not publish for you.")
        row("After creation, check the new IDs. If you worked locally, use this prompt:")
        agentPrompt("Load skill-roblox-devflow. Verify the new cloud IDs and preview migration of my local workspace. Ask for confirmation before moving anything.")
        row("Check cloud IDs",refresh,true)
        row("Cancel",close)
    end,true)
    row("Continue developing locally",function()
        page("LOCAL DEVELOPMENT")
        row("Save your place to a file. Keep the workspace path to resume later.")
        agentPrompt("Load skill-roblox-devflow. Start a local workspace for this unpublished place and show me its path. After cloud registration, ask before migrating it.")
        row("Check cloud IDs",refresh)
        row("Close",close)
    end)
    row("Open an existing experience",function()
        page("OPEN EXISTING")
        row("Save local work first. Open your chosen experience from Studio Home, then open Skill Roblox DevFlow in that window.")
        row("Close",close)
    end)
    row("Cancel",close)
end

local function reviewUpgrade(previous)
    local uid, pid = game.GameId, game.PlaceId
    local version = previous:GetAttribute("CurrentVersion")
    local environment = previous:GetAttribute("Environment")
    page("MIGRATE V1")
    row(environment.."   /   v"..version)
    row("Back up this place and check scripts for references to ServerStorage.DevFlow before continuing.")
    row("Rename DevFlow to SkillRobloxDevFlow in ServerStorage. Keep the same folder, history, rules and settings. No save or publish.")
    row("Cancel",close)
    row("Confirm folder migration",function()
        if not RunService:IsEdit() or game.GameId ~= uid or game.PlaceId ~= pid then
            return problem("Target changed. Reopen setup.")
        end
        local recording = History:TryBeginRecording("SkillRobloxDevFlowUpgrade","Rename v1 configuration")
        if not recording then return problem("Studio is busy. Reopen setup later.") end
        local ok, result = pcall(Project.upgrade,Storage,uid,pid,previous,version,environment)
        History:FinishRecording(recording,if ok then Enum.FinishRecordingOperation.Commit else Enum.FinishRecordingOperation.Cancel)
        if ok then device(result) else problem(result) end
    end,true)
end

local function show(startup)
    if not RunService:IsEdit() then return end
    if Project.isLocal(game.GameId,game.PlaceId) then
        widget.Enabled = true
        return newExperience(function() show(false) end)
    end
    local ok, root, legacy, previous = pcall(Project.inspect, Storage,game.GameId,game.PlaceId,true)
    if startup and ok and root and plugin:GetSetting(key()) == true then return close() end
    widget.Enabled = true
    if not ok then return problem(root) end
    if previous then return reviewUpgrade(previous) end
    if root then return device(root) end
    page("CHOOSE EXPERIENCE")
    row("Already working locally? Use this prompt before device setup:")
    agentPrompt(string.format("Load skill-roblox-devflow. Preview migration from my local workspace to universe %.0f, place %.0f. Ask which workspace and confirm before moving it.",game.GameId,game.PlaceId))
    row("Configure this experience and place? For a different target, switch Studio windows and open Skill Roblox DevFlow there.")
    row("Use this place",function()
        if legacy then return review(legacy.Name,legacy) end
        page("CHOOSE ENVIRONMENT")
        row("Choose one profile for this place. Use Single for a standalone development experience.")
        for _,env in {"SINGLE","ALPHA","BETA","PRODUCTION"} do
            row(env,function() review(env,nil) end,env=="SINGLE")
        end
        row("Cancel",close)
    end,true)
    row("Choose another experience",function()
        page("SWITCH STUDIO WINDOWS")
        row("Open the desired place in Studio, or use this prompt:")
        agentPrompt("Load skill-roblox-devflow. List available Studio experiences and places, then ask which one to open.")
        row("Close",close)
    end)
    row("Cancel",close)
end

-- Edit sessions can remain unloaded indefinitely. Observe identity instead.
local lastUniverse, lastPlace
local queued, unloaded = false, false
local function refresh(manual)
    if unloaded or not RunService:IsEdit() then return end
    local universe, place = game.GameId, game.PlaceId
    if not manual and lastUniverse ~= nil then
        if universe == lastUniverse and place == lastPlace then return end
        if not widget.Enabled then return end -- Respect dismissal.
    end
    lastUniverse, lastPlace = universe, place
    if (universe == 0) ~= (place == 0) then
        widget.Enabled = true
        page("WAITING FOR STUDIO")
        row("Waiting for both experience and place IDs. Setup will refresh automatically.")
        row("Cancel",close)
        return
    end
    local ok, message = pcall(show,not manual)
    if not ok then
        warn("[Skill Roblox DevFlow] Setup failed: "..tostring(message))
        widget.Enabled = true
        problem(message)
        return
    end
    print("[Skill Roblox DevFlow] Setup ready:", if universe == 0 then "local" else "cloud", "visible:", widget.Enabled)
end

local function schedule()
    if queued or unloaded then return end
    queued = true
    task.defer(function()
        queued = false
        refresh(false)
    end)
end
local click = toggle.Click:Connect(function()
    if widget.Enabled then close() else refresh(true) end
end)
local universeChanged = game:GetPropertyChangedSignal("GameId"):Connect(schedule)
local placeChanged = game:GetPropertyChangedSignal("PlaceId"):Connect(schedule)
plugin.Unloading:Once(function()
    unloaded = true
    click:Disconnect()
    universeChanged:Disconnect()
    placeChanged:Disconnect()
end)
schedule()
