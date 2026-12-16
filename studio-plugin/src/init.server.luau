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
    DockWidgetPluginGuiInfo.new(Enum.InitialDockState.Float,false,true,456,604,310,300))
widget.Title = "Skill Roblox DevFlow"
local colors = {
    canvas=Color3.fromHex("101822"), surface=Color3.fromHex("1B2939"), button=Color3.fromHex("26394E"),
    text=Color3.fromHex("F2F6FC"), muted=Color3.fromHex("B6C6D9"), mint=Color3.fromHex("68E1C3"),
    ink=Color3.fromHex("0B2825"), focus=Color3.fromHex("FFE1A0"), warning=Color3.fromHex("FFD18B"),
}
local function round(item, radius)
    local corner = Instance.new("UICorner")
    corner.CornerRadius = UDim.new(0,radius)
    corner.Parent = item
end

local function inset(item, x, y)
    local pad = Instance.new("UIPadding")
    pad.PaddingLeft, pad.PaddingRight = UDim.new(0,x), UDim.new(0,x)
    pad.PaddingTop, pad.PaddingBottom = UDim.new(0,y), UDim.new(0,y)
    pad.Parent = item
end

-- Keep the project name and navigation help visible when a short dock scrolls.
local function chrome(name, text, position, height)
    local bar = Instance.new("TextLabel")
    bar.Name, bar.Text = name, text
    bar.Position, bar.Size = position, UDim2.new(1,0,0,height)
    bar.BorderSizePixel, bar.BackgroundColor3 = 0, colors.surface
    bar.TextColor3, bar.Font, bar.TextSize = colors.muted, Enum.Font.GothamMedium, 13
    bar.Parent = widget
    return bar
end
local header = chrome("Project","",UDim2.new(),44)
inset(header,18,0)
local mark = Instance.new("Frame")
mark.Name, mark.BackgroundTransparency = "FlowMark",1
mark.Size, mark.Position = UDim2.new(0,24,0,20), UDim2.new(0,0,0.5,-10)
mark.Parent = header
for i,width in {12,20,12} do
    local line = Instance.new("Frame")
    line.Size, line.Position = UDim2.new(0,width,0,4), UDim2.new(0,if i==3 then 8 else 0,0,(i-1)*7)
    line.BackgroundColor3, line.BorderSizePixel = colors.mint,0
    round(line,2)
    line.Parent = mark
end
local projectName = Instance.new("TextLabel")
projectName.Name, projectName.BackgroundTransparency = "PlaceName",1
projectName.Position, projectName.Size = UDim2.new(0,32,0,0),UDim2.new(1,-32,1,0)
projectName.TextColor3, projectName.Font, projectName.TextSize = colors.text,Enum.Font.GothamMedium,15
projectName.TextXAlignment, projectName.TextTruncate = Enum.TextXAlignment.Left,Enum.TextTruncate.AtEnd
projectName.Parent = header
chrome("KeyboardHelp","↑ ↓   Navigate      Enter   Choose      ←   Back",UDim2.new(0,0,1,-32),32)
local panel = Instance.new("ScrollingFrame")
panel.Name = "Page"
panel.Position, panel.Size = UDim2.new(0,0,0,44),UDim2.new(1,0,1,-76)
panel.CanvasSize = UDim2.new()
panel.AutomaticCanvasSize = Enum.AutomaticSize.Y
panel.ScrollBarThickness = 5
panel.BackgroundColor3 = colors.canvas
panel.ScrollBarImageColor3 = colors.muted
panel.ScrollingDirection = Enum.ScrollingDirection.Y
panel.BorderSizePixel = 0
panel.Parent = widget
local layout = Instance.new("UIListLayout")
layout.HorizontalAlignment = Enum.HorizontalAlignment.Center
layout.SortOrder = Enum.SortOrder.LayoutOrder
layout.Padding = UDim.new(0,9)
layout.Parent = panel

local order = 0
local choices, current = {}, 0
local promptBox, goBack
local restoreLabel
local function setFocused(choice, active)
    choice.outline.Enabled = active
    choice.item.BackgroundColor3 = if active then colors.mint else choice.background
    choice.item.TextColor3 = if active then colors.ink else choice.foreground
end

local function focus(index, reveal)
    if choices[current] then setFocused(choices[current],false) end
    current = index
    local choice = choices[index]
    setFocused(choice,true)
    if reveal then
        local top = choice.item.AbsolutePosition.Y - panel.AbsolutePosition.Y
        local bottom = top + choice.item.AbsoluteSize.Y
        local height = panel.AbsoluteWindowSize.Y
        local delta = if top < 6 then top - 6 elseif bottom > height - 6 then bottom - height + 6 else 0
        panel.CanvasPosition = Vector2.new(0,math.max(0,panel.CanvasPosition.Y + delta))
    end
end

-- Plugin widgets receive keyboard events through their own GuiObjects.
local function move(step)
    if promptBox and promptBox:IsFocused() then promptBox:ReleaseFocus() end
    focus((current - 1 + step) % #choices + 1,true)
end

-- Studio dispatches a key to both the hovered row and its panel, sometimes
-- across deferred callbacks. It also reuses the InputObject on later presses.
local handled = setmetatable({}, {__mode="k"})
local function navigate(input)
    local now = os.clock()
    if not widget.Enabled or #choices == 0 or (handled[input] and now-handled[input]<0.06) then return end
    local keyCode = input.KeyCode
    local step = if keyCode == Enum.KeyCode.Up then -1 elseif keyCode == Enum.KeyCode.Down then 1 else 0
    if step == 0 and keyCode ~= Enum.KeyCode.Return and keyCode ~= Enum.KeyCode.KeypadEnter and keyCode ~= Enum.KeyCode.Left then return end
    handled[input] = now
    if keyCode == Enum.KeyCode.Left then
        goBack()
    elseif step ~= 0 then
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
    item.Name = if action then "Action"..order elseif isPrompt then "AgentPrompt" else "Body"..order
    item.Size = UDim2.new(1,-40,0,if action then 44 else 18)
    item.AutomaticSize = Enum.AutomaticSize.Y
    item.TextWrapped = true
    item.Text = label
    item.Font = if primary then Enum.Font.GothamBold elseif action then Enum.Font.GothamMedium else Enum.Font.Gotham
    item.TextSize = 15
    item.TextColor3 = if action then colors.text else colors.muted
    item.BackgroundColor3 = colors.button
    if action then
        local quiet = label=="Close" or label=="Cancel" or label:sub(1,4)=="Back" or label=="Remind me next time"
        if quiet then item.BackgroundColor3, item.TextColor3 = colors.canvas,colors.muted end
        inset(item,12,8)
        round(item,8)
        local outline = Instance.new("UIStroke")
        outline.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
        outline.Color = colors.focus
        outline.Thickness = 2
        outline.Enabled = false
        outline.Parent = item
        local index = #choices + 1
        choices[index] = {item=item,action=action,outline=outline,
            background=item.BackgroundColor3,foreground=item.TextColor3}
        if index == 1 then focus(index,false) end
        if restoreLabel == label then
            restoreLabel = nil
            focus(index,false)
            task.defer(function()
                if item.Parent == panel and current == index then focus(index,true) end
            end)
        end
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

local function section(text)
    local label = row(text)
    label.Name = "Section"..order
    label.TextColor3, label.Font, label.TextSize = colors.text,Enum.Font.GothamBold,16
    inset(label,0,4)
end

local function note(text, tint)
    local item = row(text)
    item.Name = "Notice"..order
    item.BackgroundTransparency, item.BackgroundColor3 = 0, colors.surface
    item.TextColor3, item.TextSize = tint or colors.text,14
    round(item,8)
    inset(item,12,10)
    return item
end

local function identity()
    note(string.format("Experience   %.0f\nPlace             %.0f",game.GameId,game.PlaceId))
end

-- Populated only in the local managed plugin. Standalone models use selection.
local clipboardKey = ""
local function agentPrompt(text)
    section("Prompt for your AI agent")
    local box = row(text,nil,nil,true)
    promptBox = box
    box.ClearTextOnFocus = false
    box.TextEditable = false
    box.MultiLine = false
    box.TextColor3, box.TextSize = colors.text,14
    box.BackgroundColor3, box.BackgroundTransparency = colors.surface,0
    round(box,8)
    inset(box,12,10)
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
    local function selectPrompt()
        if promptBox ~= box or not widget.Enabled then return end
        box:CaptureFocus()
        task.defer(selectAll)
    end
    row("Select prompt",selectPrompt,true)
    local hint = row("Press ⌘C or Ctrl+C to copy, then paste into your agent.")
    hint.TextSize = 13
    if #clipboardKey ~= 64 then return end
    local button
    local busy = false
    local function copy()
        if busy or promptBox ~= box or not widget.Enabled then return end
        busy = true
        button.Text = "Copying…"
        local ok, response = pcall(function()
            return game:GetService("HttpService"):RequestAsync({
                Url="http://127.0.0.1:48763/v1/copy", Method="POST", Body=text,
                Headers={
                    ["Content-Type"]="text/plain",
                    ["X-DevFlow-Key"]=clipboardKey:sub(1,32),
                    ["X-DevFlow-Time"]=tostring(os.time()),
                },
            })
        end)
        busy = false
        if promptBox ~= box or not widget.Enabled then return end
        if ok and response.Success and response.StatusCode==200 and response.Body=="copied:"..clipboardKey:sub(33) then
            button.Text = "Copied!"
            hint.Text = "Paste into your agent with ⌘V or Ctrl+V."
            hint.TextColor3 = colors.mint
            return
        end
        button.Text = "Retry copy"
        hint.Text = "Automatic copy unavailable. Select the prompt and press ⌘C or Ctrl+C."
        hint.TextColor3 = colors.muted
        if current == index + 1 then selectPrompt() end
    end
    button = row("Copy with companion",copy)
end

local function close() widget.Enabled = false end

local function page(heading, back, group, step)
    goBack = back or close
    choices, current, promptBox = {}, 0, nil
    for _,item in panel:GetChildren() do
        if item ~= layout then item:Destroy() end
    end
    order = 0
    panel.CanvasPosition = Vector2.zero
    projectName.Text = game.Name
    local context = row((group or "DEVFLOW") .. (if step then "    /    STEP "..step.." OF 3" else ""))
    context.Name, context.TextColor3, context.Font, context.TextSize = "Context",colors.mint,Enum.Font.GothamBold,12
    inset(context,0,6)
    if step then
        local track = Instance.new("Frame")
        track.Name, track.LayoutOrder = "Progress",2
        track.Size,track.BackgroundTransparency = UDim2.new(1,-40,0,4),1
        for i=1,3 do
            local segment = Instance.new("Frame")
            segment.Position,segment.Size = UDim2.new((i-1)/3,0,0,0),UDim2.new(1/3,-4,1,0)
            segment.BackgroundColor3,segment.BorderSizePixel = if i<=step then colors.mint else colors.button,0
            round(segment,2)
            segment.Parent = track
        end
        track.Parent = panel
        order += 1
    end
    local title = row(heading)
    title.Name,title.Font,title.TextSize,title.TextColor3 = "Heading",Enum.Font.GothamBold,23,colors.text
    local endSpace = Instance.new("Frame")
    endSpace.Name,endSpace.LayoutOrder = "BottomSpace",1000000
    endSpace.BackgroundTransparency,endSpace.Size = 1,UDim2.new(1,-40,0,10)
    endSpace.Parent = panel
end

local function returning(label,render)
    return function()
        restoreLabel = label
        render()
        restoreLabel = nil
    end
end
local function key()
    return string.format("SkillRobloxDevFlowV2_%.0f_%.0f_%.0f",game.GameId,game.PlaceId,Studio:GetUserId())
end

-- Tool releases are independent of this place's version and release history.
local toolVersion = "2.8.1"
local http = game:GetService("HttpService")
local latest, updateButton, installedVersion, waitingForCheck
local checking, installing = false, false
local function newer(version)
    local function parts(value)
        local major,minor,patch = value:match("^(%d+)%.(%d+)%.(%d+)$")
        assert(major and #major<=8 and #minor<=8 and #patch<=8)
        local numbers = {tonumber(major),tonumber(minor),tonumber(patch)}
        assert(table.concat(numbers,".")==value)
        return numbers
    end
    local a,b = parts(version),parts(toolVersion)
    for i=1,3 do
        if a[i]~=b[i] then return a[i]>b[i] end
    end
    return false
end

local function checkStable(cached)
    local release = cached
    if not release then
        local response = http:RequestAsync({
            Url="https://api.github.com/repos/JuandiSyahputro/skill-roblox-devflow/releases/latest",
            Method="GET", Headers={["Cache-Control"]="no-cache"},
        })
        assert(response.Success)
        release = http:JSONDecode(response.Body)
    end
    assert(not release.draft and not release.prerelease)
    local version = release.tag_name:match("^v(.+)$")
    local available = newer(version)
    local digest
    for _,asset in release.assets do
        if asset.name=="skill-roblox-devflow-"..version..".zip" then
            assert(not digest)
            digest = asset.digest:match("^sha256:([0-9a-f]+)$")
            assert(digest and #digest==64)
        end
    end
    assert(digest)
    local notes = (release.body or ""):gsub("\r",""):gsub("^%s+","")
    local limit = utf8.offset(notes,2001)
    if limit then notes = notes:sub(1,limit-1).."…" end
    if not cached then
        plugin:SetSetting("DevFlowStable",{tag_name=release.tag_name,body=notes,
            assets={{name="skill-roblox-devflow-"..version..".zip",digest="sha256:"..digest}}})
        plugin:SetSetting("DevFlowChecked",os.time())
    end
    return {version=version,available=available,digest=digest,notes=notes}
end

local function autoEnabled()
    return plugin:GetSetting("DevFlowManualUpdates")~=true
end
local function notify()
    return latest and latest.available and not installedVersion
        and plugin:GetSetting("DevFlowSkip")~=latest.version
        and (tonumber(plugin:GetSetting("DevFlowLater")) or 0)<=os.time()
end
local function updateLabel()
    if installedVersion then return "Restart to use v"..installedVersion end
    return if notify() then "Update available  ·  v"..latest.version else "DevFlow updates"
end

local function updates(back,failed)
    local function home() updates(back) end
    local function screen(title,previous)
        page(title,previous,"DEVFLOW UPDATES")
    end
    local release = latest
    local function check()
        if checking then return end
        checking = true
        screen("Checking Updated…",back)
        row("Looking for the latest stable release. You can keep working.")
        local marker = row("Back",back)
        local ok,result = pcall(checkStable)
        checking = false
        if ok then latest = result end
        if marker.Parent and widget.Enabled then updates(back,not ok)
        elseif waitingForCheck then waitingForCheck(ok) end
    end
    local function updatePrompt()
        agentPrompt("Load skill-roblox-devflow. Check my installed version and verify the latest stable release at https://github.com/JuandiSyahputro/skill-roblox-devflow. Preview the managed update and ask before installing. Preserve local edits and game history.")
        row("Back",home)
    end
    local function help()
        if #clipboardKey==64 then
            screen("Couldn’t verify the update",home)
            row("Ask your agent to verify the installation before trying again. If the companion is running, check its terminal for the result.")
        else
            screen("Update the standalone plugin",home)
            row("Replace your standalone plugin with the verified .rbxmx from GitHub. Keep only one copy active.")
        end
        updatePrompt()
    end
    local include = true
    local function install()
        if installing then return end
        installing = true
        screen("Updating DevFlow…",back)
        local marker = note("Downloading v"..release.version.." and checking its SHA-256.")
        row("The companion backs up changed files and verifies the installation. Keep its terminal open.")
        row("Continue working",back)
        local ok,count = pcall(function()
            local response = http:RequestAsync({
                Url="http://127.0.0.1:48763/v1/update",Method="POST",
                Body=release.version.." "..release.digest..(if include then " all" else " global"),
                Headers={["Content-Type"]="text/plain",["X-DevFlow-Key"]=clipboardKey:sub(1,32),
                    ["X-DevFlow-Time"]=tostring(os.time())},
            })
            assert(response.Success and response.StatusCode==200)
            local version,total,proof = response.Body:match("^updated:([%d%.]+):(%d+):(%x+)$")
            assert(version==release.version and proof==clipboardKey:sub(33))
            return total
        end)
        installing = false
        if ok then installedVersion = release.version end
        if updateButton and updateButton.Parent then updateButton.Text = updateLabel() end
        if not marker.Parent or not widget.Enabled then return end
        if not ok then return help() end
        screen("Update verified",back)
        note("Installed v"..installedVersion.."   ·   Workspaces checked: "..count,colors.mint)
        row("Save your work and restart Studio and your agent. Restart the companion only if you use it.")
        row("Done",back,true)
    end
    local function confirm()
        screen("Install v"..release.version.."?",home)
        row("Start the companion from your installed skill folder for this update. It backs up changed files before installing.")
        note("Mac    python3 automation/clipboard.py\nWindows    py -3 automation\\clipboard.py")
        note(if include then "Includes managed workspaces in the default folder." else "Tools only. Project workspaces stay as they are.")
        row("Your game, drafts and release history stay as they are. Restart Studio when you’re ready.")
        row("Back",home)
        row("Download and install",install,true)
        row(if include then "Exclude workspaces" else "Include workspaces",function() include = not include confirm() end)
    end
    if installing or checking then
        screen(if installing then "Update in progress" else "Checking GitHub…",back)
        local marker = row("You can keep working while you wait.")
        if checking then
            waitingForCheck = function(ok)
                waitingForCheck = nil
                if marker.Parent and widget.Enabled then updates(back,not ok) end
            end
        end
    elseif installedVersion then
        screen("Update installed",back)
        row("Restart Studio and your agent to use v"..installedVersion..". Restart the companion only if you use it.")
    elseif failed then
        screen("Couldn’t check for updates",back)
        row("Check your connection and allow api.github.com in Studio’s Plugin Management. You can keep using v"..toolVersion..".")
        row("Try again",check,true)
    elseif release and release.available then
        screen("Update available",back)
        note("Installed   v"..toolVersion.."     →     Latest   v"..release.version,colors.mint)
        section("What’s new")
        local summary = release.notes:match("^[^\n]+") or "No release notes provided."
        local limit = utf8.offset(summary,141)
        row(if limit then summary:sub(1,limit-1).."…" else summary)
        if #clipboardKey==64 then
            row("Ask my agent to update",function()
                screen("Update with your agent",home)
                row("Copy this prompt into your agent to review the update before installing.")
                updatePrompt()
            end,true)
            row("Install with companion",confirm)
        else
            row("Update now",help,true)
        end
        row("View changelog",function()
            screen("What’s new in v"..release.version,home)
            row(if release.notes=="" then "No release notes provided." else release.notes)
            row("Back",home)
        end)
        row("Remind me tomorrow",function() plugin:SetSetting("DevFlowLater",os.time()+86400) back() end)
        row("Skip this version",function() plugin:SetSetting("DevFlowSkip",release.version) back() end)
    else
        screen(if release then "You’re up to date" else "DevFlow updates",back)
        note("Installed   v"..toolVersion.."     ·     Stable releases")
        row("Check GitHub for a new version of the plugin and AI skill. Downloads start only after you confirm.")
    end
    if not installing and not checking and not installedVersion then
        if not failed then row("Check now",check,true) end
        row(if autoEnabled() then "Daily checks: On" else "Daily checks: Off",function()
            plugin:SetSetting("DevFlowManualUpdates",autoEnabled())
            home()
        end)
    end
    row("Back",back)
end

local function updateEntry(home)
    local label = updateLabel()
    updateButton = row(label,function() updates(function() returning(updateLabel(),home)() end) end)
end

local function releaseManager(root, stillCurrent, back)
    if not stillCurrent() then return end
    local environment = root:GetAttribute("Environment")
    local version = root:GetAttribute("CurrentVersion")
    local target = ({ALPHA="BETA", BETA="PRODUCTION"})[environment]
    local function refresh() releaseManager(root,stillCurrent,back) end
    page("Release Manager",back,"PROJECT TOOLS")
    note(environment.."    /    v"..version,colors.mint)
    if target then
        local compare = "Compare "..environment.." → "..target
        row("Review changes before moving them to "..target..".")
        row(compare,function()
            if not stillCurrent() then return end
            local previous = returning(compare,refresh)
            page("Preview promotion",previous,"RELEASE MANAGER")
            note(environment.." v"..version.." → "..target,colors.mint)
            row("Open both places. Send this prompt to compare changes, release notes and the backup plan. This preview is read-only.")
            if target=="PRODUCTION" then note("Production commits and saves are manual.",colors.warning) end
            agentPrompt(string.format("Load skill-roblox-devflow. Preview %s to %s promotion from universe %.0f, place %.0f, v%s. Verify both Edit sessions and compare checkpoints, pending changes and contributors. Show the title, description and backup plan. Do not write, save or publish.",environment,target,game.GameId,game.PlaceId,version))
            row("Back",previous)
        end,true)
    end
    row("Preview release notes",function()
        if not stillCurrent() then return end
        local previous = returning("Preview release notes",refresh)
        page("Preview release notes",previous,"RELEASE MANAGER")
        row("Ask your agent for a title and description. This preview won’t save or publish anything.")
        agentPrompt(string.format("Load skill-roblox-devflow. Generate a version title and description from all recorded %s changes for universe %.0f, place %.0f. Flag gaps. Preview only; do not save.",environment,game.GameId,game.PlaceId))
        row("Back",previous)
    end)
    row("Rollback guidance",function()
        local previous = returning("Rollback guidance",refresh)
        page("Before restoring a save",previous,"RELEASE MANAGER")
        section("1. Pause team edits")
        row("Check pending drafts, the destination IDs and the backup checksum.")
        section("2. Compare a local copy")
        row("In Window → Version History, open a local copy of the last good save. Check for newer work you need to keep.")
        section("3. Get approval to restore")
        row("After restoring, check DevFlow history and workspace snapshots again.")
        row("Back",previous)
    end)
    row("Back to device setup",back)
    section("Recorded releases")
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
                local previous = returning(entry:GetAttribute("Title") or entry.Name,refresh)
                page(entry:GetAttribute("Title") or entry.Name,previous,"RELEASE DETAILS")
                local notes = entry:FindFirstChild("ReleaseNotes")
                row(if notes and notes:IsA("StringValue") then notes.Value else entry.Value)
                if entry:GetAttribute("SourceDigest") then
                    row(string.format("Source: %.0f / %.0f\nVerify the save in Version History.",entry:GetAttribute("SourceUniverseId"),entry:GetAttribute("SourcePlaceId")))
                end
                row("Back",previous)
            end)
        end
    end
end

local function device(root, status)
    local sessionKey = key()
    local function stillCurrent()
        if RunService:IsEdit() and key() == sessionKey and root.Parent == Storage then return true end
        page("Place or account changed")
        row("Reopen setup and verify the place and Studio account again.")
        row("Close",close)
        return false
    end
    local function home()
        if stillCurrent() then device(root,status) end
    end
    local ready = status == "On (manual check)"
    local function drafts()
        if not stillCurrent() then return end
        local previous = returning("Check Drafts Mode",home)
        page("Check Drafts Mode",previous,"DEVICE SETUP",1)
        row("In File → Experience Settings → Basic Info, check Team Create and Enable Drafts Mode.")
        note("Just enabled drafts? Everyone must leave the session before you rejoin.",colors.warning)
        section("Are drafts active in this session?")
        local function report(value)
            if stillCurrent() then device(root,value) end
        end
        row("Ask my agent to check",function()
            local back = returning("Ask my agent to check",drafts)
            page("Ask your agent",back,"DRAFTS MODE")
            row("Send this prompt, then return and choose the result.")
            agentPrompt(string.format("Load skill-roblox-devflow. Check Team Create and Enable Drafts Mode for universe %.0f, place %.0f in Studio. Report the visible setting and whether the session needs a restart. Do not change anything.",game.GameId,game.PlaceId))
            row("Back",back)
        end)
        row("On in this session",function() report("On (manual check)") end)
        row("Just enabled — restart pending",function() report("Restart pending") end)
        row("Off",function() report("Off (manual check)") end)
        row("Not sure / Back",function() report(nil) end)
    end
    local function connect()
        if not stillCurrent() then return end
        local previous = returning("Connect your agent",home)
        page("Connect your agent",previous,"DEVICE SETUP",2)
        row("Keep Studio in Edit mode. Send the prompt below and wait for your agent to verify this workspace.")
        agentPrompt(string.format("Load skill-roblox-devflow. Verify universe %.0f and place %.0f in Edit mode. Compare workspace and installed tool versions. Inspect Team Create and Enable Drafts Mode visually via MCP and report session readiness. Initialize this device using the existing configuration.",game.GameId,game.PlaceId))
        row("Review setup",function()
            if not stillCurrent() then return end
            local back = returning("Review setup",connect)
            page("Finish device setup",back,"DEVICE SETUP",3)
            identity()
            note("Drafts Mode: "..(status or "Unverified"),if ready then colors.mint else colors.warning)
            row("Finish only after your agent verifies the workspace. This hides the startup reminder for your account on this device.")
            if not ready then row("You can finish now, but AutoCommit needs an active Drafts session.") end
            row("Back",back)
            row(if ready then "I finished local setup" else "Finish device setup only",function()
                if not stillCurrent() then return end
                plugin:SetSetting(sessionKey,true)
                close()
            end,true)
        end)
        row("Device requirements",function()
            local back = returning("Device requirements",connect)
            page("Device requirements",back,"DEVICE SETUP")
            row("Use Python 3.9 or later and Studio MCP in Edit mode.")
            section("macOS")
            row("Check Accessibility and System Events access for the app running your agent.")
            section("Windows")
            row("Use Windows PowerShell 5.1. Run Studio and your agent on the same desktop with matching privileges.")
            note("If native controls are unavailable, complete the commit manually.")
            row("Back",back)
        end)
        row("Back",previous)
    end
    local acknowledged = plugin:GetSetting(sessionKey)==true
    page(if acknowledged then "Project overview" else "Device setup",close,root:GetAttribute("Environment").."    /    v"..root:GetAttribute("CurrentVersion"))
    note("Drafts Mode: "..(status or "Unverified"),if ready then colors.mint else colors.warning)
    if status == "Restart pending" then
        row("Once everyone leaves, rejoin and check Drafts Mode again.")
    elseif not ready then
        row("Check before editing. Without active drafts, script edits may be shared immediately.")
    else
        row("Your agent will verify drafts again before editing.")
    end
    if status and not restoreLabel then restoreLabel = "Connect your agent" end
    row("Check Drafts Mode",drafts,not status)
    row("Connect your agent",connect,status~=nil)
    section("Release tools")
    row("Review script drafts",function()
        if not stillCurrent() then return end
        local previous = returning("Review script drafts",home)
        page("Finish script changes",previous,"SCRIPT DRAFTS")
        row("Send this prompt to your agent. Choose the scripts to review, then approve the exact changes in chat.")
        if root:GetAttribute("Environment")=="PRODUCTION" then
            note("Production requires manual commits and saves.",colors.warning)
        else
            note("AutoCommit shares the selected scripts. AutoVersioning records the release after the commit is verified.")
        end
        agentPrompt(string.format("Load skill-roblox-devflow. Review pending script drafts for %s, universe %.0f, place %.0f. Let me select existing drafts, show the exact diff, tests, message and version, then offer AutoCommit and AutoVersioning. Execute my approved choice and verify each step. Do not publish.",root:GetAttribute("Environment"),game.GameId,game.PlaceId))
        row("Back",previous)
    end)
    row("Release Manager",function()
        releaseManager(root,stillCurrent,returning("Release Manager",home))
    end)
    updateEntry(home)
    row(if acknowledged then "Close" else "Remind me next time",close)
end
local function problem(message)
    page("Setup needs attention")
    note(tostring(message),colors.warning)
    row("Check the place and account, then reopen DevFlow to try again.")
    row("Close",close)
end

local function review(environment, legacy, back)
    local uid,pid = game.GameId,game.PlaceId
    page("Review your choices",back,"PROJECT SETUP",3)
    section(environment.."  •  "..game.Name)
    identity()
    if legacy then
        row("Adopt v"..legacy:GetAttribute("CurrentVersion")..". Keep previous history linked and intact. Retire the old writer before using Skill Roblox DevFlow.")
    end
    row("Setup creates ServerStorage.SkillRobloxDevFlow for your team. It won’t save or publish this place.")
    note(if environment == "PRODUCTION" then "Production: commit and save manually."
        elseif legacy then "Reuse existing automation flags, defaulting to manual."
        else "Save with notes is on. Assisted commits require active drafts and your approval.")
    row("Back",back)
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
    local function home() newExperience(refresh) end
    page("Where do you want to work?",close,"LOCAL PLACE")
    row("Start on this computer or connect to a Roblox experience. You can move your local work later.")
    row("Continue developing locally",function()
        local previous = returning("Continue developing locally",home)
        page("Work on this computer",previous,"LOCAL PLACE")
        row("1. Save the place to a file in Studio.")
        row("2. Send this prompt and keep the workspace path your agent returns.")
        agentPrompt("Load skill-roblox-devflow. Start a local workspace for this unpublished place and show me its path. After cloud registration, ask before migrating it.")
        row("Check cloud IDs",refresh)
        row("Back",previous)
    end,true)
    row("Create a cloud experience",function()
        local previous = returning("Create a cloud experience",home)
        page("Create an experience",previous,"ROBLOX CLOUD")
        section("1. Create the place in Studio")
        row("Choose File → Publish to Roblox. Select the owner and keep access private. Only you can start publishing here.")
        section("2. Return to DevFlow")
        row("Once Studio has created the place, check its IDs to continue setup.")
        row("Check cloud IDs",refresh,true)
        row("Back",previous)
    end)
    row("Open an existing experience",function()
        local previous = returning("Open an existing experience",home)
        page("Open an existing place",previous,"ROBLOX CLOUD")
        row("1. Save any local work you want to keep.")
        row("2. Open the experience from Studio Home.")
        row("3. Open Skill Roblox DevFlow in that window.")
        row("Back",previous)
        row("Close",close)
    end)
    note("Unpublished places don’t use Team Create drafts.")
    updateEntry(home)
    row("Cancel",close)
end

local function reviewUpgrade(previous)
    local uid, pid = game.GameId, game.PlaceId
    local version = previous:GetAttribute("CurrentVersion")
    local environment = previous:GetAttribute("Environment")
    page("Upgrade your project",close,"VERSION 1 FOUND")
    note(environment.."   /   v"..version,colors.mint)
    identity()
    section("Before you continue")
    row("Back up this place and check scripts that reference ServerStorage.DevFlow.")
    section("What changes")
    row("DevFlow becomes SkillRobloxDevFlow in ServerStorage. History, rules and settings stay in the same folder. This won’t save or publish.")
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
    local function home() show(false) end
    local function environment()
        local previous = returning("Use this place",home)
        if legacy then return review(legacy.Name,legacy,previous) end
        page("How is this place used?",previous,"PROJECT SETUP",2)
        row("Choose one role for this place. You can review it before setup.")
        for _,option in {
            {"SINGLE","One place for development"},
            {"ALPHA","Build and test new features"},
            {"BETA","Review changes before release"},
            {"PRODUCTION","Live game · manual commits and saves"},
        } do
            local env = option[1]
            local label = env.."  ·  "..option[2]
            row(label,function() review(env,nil,returning(label,environment)) end,env=="SINGLE")
        end
        row("Back",previous)
        row("Cancel",close)
    end
    page("Is this the right place?",close,"PROJECT SETUP",1)
    section(game.Name)
    identity()
    row("Next, choose how your team uses this place. Nothing changes until you confirm.")
    row("Use this place",environment,true)
    row("Choose another experience",function()
        local previous = returning("Choose another experience",home)
        page("Switch Studio windows",previous,"PROJECT SETUP")
        row("Open the desired place in Studio, or ask your agent to list available places.")
        agentPrompt("Load skill-roblox-devflow. List available Studio experiences and places, then ask which one to open.")
        row("Back",previous)
    end)
    row("Preview local migration",function()
        local previous = returning("Preview local migration",home)
        page("Bring your local work",previous,"PROJECT SETUP")
        row("Already have a local workspace? Send this prompt before device setup. You’ll review the move first.")
        agentPrompt(string.format("Load skill-roblox-devflow. Preview migration from my local workspace to universe %.0f, place %.0f. Ask which workspace and confirm before moving it.",game.GameId,game.PlaceId))
        row("Back",previous)
    end)
    updateEntry(home)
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
        page("Waiting for Studio")
        row("Setup continues automatically when both the experience ID and place ID are available.")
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
task.defer(function()
    if unloaded or not autoEnabled() then return end
    local last = tonumber(plugin:GetSetting("DevFlowChecked")) or 0
    local recent = last<=os.time() and os.time()-last<86400
    local cached = if recent then plugin:GetSetting("DevFlowStable") else nil
    if recent and not cached then return end
    local initial,visible = choices,widget.Enabled
    checking = true
    local ok,result = pcall(checkStable,cached)
    checking = false
    if unloaded then return end
    if not ok and not recent then
        plugin:SetSetting("DevFlowChecked",os.time())
        plugin:SetSetting("DevFlowStable",false)
    end
    if ok then latest = result end
    if waitingForCheck then waitingForCheck(ok) end
    if not ok then return end
    if not notify() then return end
    if updateButton and updateButton.Parent then
        updateButton.Text = updateLabel()
    elseif not visible and not widget.Enabled and choices==initial then
        widget.Enabled = true
        updates(close)
    end
end)
