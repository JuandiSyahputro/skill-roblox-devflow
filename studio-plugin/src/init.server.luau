local RunService = game:GetService("RunService")
local Storage = game:GetService("ServerStorage")
local History = game:GetService("ChangeHistoryService")
local Studio = game:GetService("StudioService")
local Project = require(script.Project)
if not RunService:IsEdit() then return end

local toolbar = plugin:CreateToolbar("DevFlow")
local toggle = toolbar:CreateButton("DevFlowSetup", "Open project and device setup", "", "DevFlow")
toggle.ClickableWhenViewportHidden = true
local widget = plugin:CreateDockWidgetPluginGuiAsync("DevFlowSetupV1",
    DockWidgetPluginGuiInfo.new(Enum.InitialDockState.Float,false,true,420,480,310,300))
widget.Title = "DevFlow  /  Setup"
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
local function row(label, action, primary)
    order += 1
    local item = Instance.new(if action then "TextButton" else "TextLabel")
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
        item.Activated:Connect(action)
    else
        item.BackgroundTransparency = 1
        item.TextXAlignment = Enum.TextXAlignment.Left
    end
    item.Parent = panel
end

local function page(heading)
    for _,item in panel:GetChildren() do
        if item ~= layout then item:Destroy() end
    end
    order = 0
    panel.CanvasPosition = Vector2.zero
    row("\nDEVFLOW   /   "..heading)
    row(string.format("%s\nExperience %.0f   •   Place %.0f",game.Name,game.GameId,game.PlaceId))
end

local function close() widget.Enabled = false end
local function key()
    return string.format("DevFlowV1_%.0f_%.0f_%.0f",game.GameId,game.PlaceId,Studio:GetUserId())
end
local function device(root)
    page("DEVICE SETUP")
    row(root:GetAttribute("Environment").."   /   v"..root:GetAttribute("CurrentVersion"))
    row("Ask your agent: Load roblox-devflow and initialize this device. Verify the IDs above before continuing.")
    row("macOS: Python 3.9+, Accessibility and System Events.\nWindows: Python 3.9+ and Windows PowerShell 5.1.\nBoth: Studio MCP in Edit mode. Use manual commit if native controls are unavailable.")
    row("I finished local setup",function()
        plugin:SetSetting(key(),true)
        close()
    end,true)
    row("Remind me next time",close)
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
        row("Adopt v"..legacy:GetAttribute("CurrentVersion")..". Keep previous history linked and intact. Retire the old writer before using DevFlow.")
    end
    row("Create ServerStorage.DevFlow in this place. Setup does not save or publish. Commit approval is always required.")
    row(if environment == "PRODUCTION" then "Manual commits and saves only."
        elseif legacy then "Reuse existing automation flags, defaulting to manual."
        else "Assisted commits and automatic saves with notes enabled.")
    row("Confirm setup",function()
        if not RunService:IsEdit() or game.GameId ~= uid or game.PlaceId ~= pid then
            return problem("Studio target changed. Reopen setup.")
        end
        local recording = History:TryBeginRecording("DevFlowSetup","Configure DevFlow")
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
    row("Create a cloud experience",function()
        page("CREATE ON ROBLOX")
        row("Use File → Publish in Studio. Create a new game, choose its owner and keep access private. DevFlow will not publish for you.")
        row("After creation, check the new IDs below. If you worked locally, ask your agent to migrate that workspace before device setup.")
        row("Check cloud IDs",refresh,true)
        row("Cancel",close)
    end,true)
    row("Continue developing locally",function()
        page("LOCAL DEVELOPMENT")
        row("Save your place to a file. Ask your agent: Start a local DevFlow workspace for this place. Keep the workspace path to resume later.")
        row("Local notes stay on this device. After creating a cloud experience, confirm migration with your agent.")
        row("Check cloud IDs",refresh)
        row("Close",close)
    end)
    row("Open an existing experience",function()
        page("OPEN EXISTING")
        row("Save local work first. Open your chosen experience from Studio Home, then open DevFlow in that window.")
        row("Close",close)
    end)
    row("Cancel",close)
end

local function show(startup)
    if not RunService:IsEdit() then return end
    if Project.isLocal(game.GameId,game.PlaceId) then
        widget.Enabled = true
        return newExperience(function() show(false) end)
    end
    local ok, root, legacy = pcall(Project.inspect, Storage,game.GameId,game.PlaceId)
    if startup and ok and root and plugin:GetSetting(key()) == true then return close() end
    widget.Enabled = true
    if not ok then return problem(root) end
    if root then return device(root) end
    page("CHOOSE EXPERIENCE")
    row("Already working locally? Tell your agent which workspace to migrate before device setup.")
    row("Configure this experience and place? For a different target, switch Studio windows and open DevFlow there.")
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
        row("Open the desired place in Studio. Or ask the DevFlow agent to list your available experiences and open your selection.")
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
        warn("[DevFlow] Setup failed: "..tostring(message))
        widget.Enabled = true
        problem(message)
        return
    end
    print("[DevFlow] Setup ready:", if universe == 0 then "local" else "cloud", "visible:", widget.Enabled)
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
