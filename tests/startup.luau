-- Execute the actual plugin entry point with an Edit session that never loads.
local function signal()
    local s = {}
    function s:Connect(fn)
        self.fire = fn
        return {Disconnect = function() self.fire = nil end}
    end
    s.Once = s.Connect
    return s
end
local pending = {}
local task = {defer = function(fn) table.insert(pending, fn) end}
local function flush()
    while #pending > 0 do table.remove(pending,1)() end
end
local ids = {GameId=signal(), PlaceId=signal()}
local game = {Name="Place1", GameId=0, PlaceId=0}
local requests = {}
local checks,updatesSent = 0,0
local futureVersion = "99.10.0"
local remoteVersion = futureVersion
function game:JSONDecode()
    return {tag_name="v"..remoteVersion,body="Faster setup\nNew tools",
        assets={{name="skill-roblox-devflow-"..remoteVersion..".zip",digest="sha256:"..string.rep("c",64)}}}
end
function game:RequestAsync(request)
    if request.Method=="GET" then
        checks+=1
        return {Success=true,Body="release"}
    elseif request.Url:find("/v1/update") then
        updatesSent+=1
        assert(request.Body==futureVersion.." "..string.rep("c",64).." global")
        return {Success=true,StatusCode=200,Body="updated:"..futureVersion..":0:"..string.rep("b",32)}
    end
    table.insert(requests,request)
    if #requests==1 then error("Companion unavailable") end
    return {Success=true,StatusCode=200,Body="copied:"..string.rep("b",32)}
end
function game:IsLoaded() return false end
function game:IsEdit() return true end
function game:GetUserId() return self.userId or 303 end
function game:GetService() return self end
function game:GetPropertyChangedSignal(key) return ids[key] end
local widget, click = {Enabled=false}, signal()
local plugin = {Unloading=signal()}
function plugin:CreateToolbar() return self end
function plugin:CreateButton() return {Click=click} end
function plugin:CreateDockWidgetPluginGuiAsync() return widget end
local settings = {}
function plugin:GetSetting(name) return settings[name] end
function plugin:SetSetting(name,value)
    settings[name]=value
    if name:find("SkillRobloxDevFlowV2_") then self.acknowledged=true end
end
local function noop() end
local script = {}
local configured,inspectError
local function require()
    return {isLocal=function(u,p) return u==0 and p==0 end, inspect=function()
        if inspectError then error(inspectError) end
        return configured
    end}
end
local Enum = setmetatable({KeyCode={Up=1,Down=2,Return=3,KeypadEnter=4,Left=5}}, {__index=function() return {} end})
local stubs = {new=function(x,y) return {X=x,Y=y} end,zero={X=0,Y=0},fromScale=noop,fromHex=function(hex) return hex end}
local DockWidgetPluginGuiInfo, UDim2, UDim, Color3, Vector2 = stubs, stubs, stubs, stubs, stubs
local objects = {}
local Instance = {}
function Instance.new(kind)
    local obj = {kind=kind,Activated=signal(),InputBegan=signal(),Focused=signal(),SelectionChanged=signal(),
        AbsolutePosition={Y=0}, AbsoluteSize={Y=44}, AbsoluteWindowSize={Y=300}}
    function obj:CaptureFocus() self.active=true self.Focused.fire() end
    function obj:ReleaseFocus() self.active=false end
    function obj:IsFocused() return self.active end
    function obj:GetPropertyChangedSignal() return self.SelectionChanged end
    function obj:Destroy() self.Parent=nil end
    function obj:GetChildren()
        local children = {}
        for _,item in objects do
            if item.Parent == self then table.insert(children,item) end
        end
        return children
    end
    table.insert(objects,obj)
    return obj
end
local function buttons()
    local result = {}
    for _,item in objects do
        if item.Parent and item.kind=="TextButton" then table.insert(result,item) end
    end
    return result
end
local function boot()
    -- INSERT_PLUGIN
end
boot()
flush()
assert(widget.Enabled and #buttons()==5 and checks==1)
local localButton = buttons()[2]
ids.GameId.fire()
flush()
assert(buttons()[2]==localButton)
game.GameId=101
ids.GameId.fire()
flush()
assert(#buttons()==1 and buttons()[1].Text=="Cancel")
game.PlaceId=202
ids.PlaceId.fire()
flush()
local function press(code)
    local input = {KeyCode=code}
    local first = buttons()[1]
    local container = first.Parent
    first.InputBegan.fire(input)
    flush()
    container.InputBegan.fire(input)
    flush()
end
assert(buttons()[1].Text=="Use this place")
local selected, normal = buttons()[1].BackgroundColor3, buttons()[2].BackgroundColor3
assert(selected ~= normal)
press(Enum.KeyCode.Down)
assert(buttons()[1].BackgroundColor3==normal and buttons()[2].BackgroundColor3==selected)
press(Enum.KeyCode.Down)
assert(buttons()[2].BackgroundColor3==normal and buttons()[3].BackgroundColor3==selected)
press(Enum.KeyCode.Return)
assert(buttons()[1].Text=="Select prompt")
local managed = buttons()[2].Text=="Copy with companion"
assert(#requests==0)
press(Enum.KeyCode.Return)
local box
for _,item in objects do if item.kind=="TextBox" and item.Parent then box=item end end
assert(box:IsFocused() and box.SelectionStart==#box.Text+1 and box.CursorPosition==1)
assert(box.Text:find("101") and box.Text:find("202"))
assert(#requests==0)
if managed then
    buttons()[2].Activated.fire()
    flush()
    assert(#requests==1 and buttons()[2].Text=="Retry copy")
    assert(box:IsFocused() and box.SelectionStart==#box.Text+1)
    assert(requests[1].Body==box.Text and requests[1].Headers["X-DevFlow-Key"]==string.rep("a",32))
    buttons()[2].Activated.fire()
    assert(#requests==2 and buttons()[2].Text=="Copied!")
    buttons()[1].Activated.fire()
    flush()
end
box.SelectionStart,box.CursorPosition=-1,45
box.SelectionChanged.fire()
flush()
assert(not box:IsFocused())
if managed then press(Enum.KeyCode.Down) end
press(Enum.KeyCode.Return) -- Back from the migration prompt
assert(buttons()[3].Text=="Preview local migration")
assert(buttons()[3].BackgroundColor3==selected and buttons()[1].BackgroundColor3==normal)
press(Enum.KeyCode.Up)
press(Enum.KeyCode.Up)
press(Enum.KeyCode.Return)
assert(buttons()[1].Text:find("SINGLE"))
press(Enum.KeyCode.Down)
press(Enum.KeyCode.Return)
assert(buttons()[1].Text=="Back" and buttons()[2].Text=="Confirm setup")
press(Enum.KeyCode.Left)
press(Enum.KeyCode.Return) -- Focus returned to ALPHA
local reviewAlpha=false
for _,item in objects do
    if item.Parent and item.Text=="ALPHA  •  Place1" then reviewAlpha=true end
end
assert(reviewAlpha)
press(Enum.KeyCode.Left)
press(Enum.KeyCode.Up)
press(Enum.KeyCode.Up)
press(Enum.KeyCode.KeypadEnter)
game.GameId,game.PlaceId=0,0
ids.GameId.fire()
ids.PlaceId.fire()
flush()
assert(not widget.Enabled)
click.fire()
assert(widget.Enabled and #buttons()==5)
configured = {Parent=game,GetAttribute=function(_,key) return if key=="Environment" then "ALPHA" else "0.0.0" end}
configured.Versions = {GetChildren=function() return {} end}
game.GameId,game.PlaceId=101,202
ids.PlaceId.fire()
flush()
local function choose(label)
    for _,button in buttons() do
        if button.Text == label then button.Activated.fire() return end
    end
    error("Missing action: "..label)
end
local function visible(text)
    for _,item in objects do
        if item.Parent and item.Text == text then return true end
    end
    return false
end
choose("Update available  ·  v"..futureVersion)
choose("View changelog")
assert(visible("Faster setup\nNew tools"))
choose("Back")
choose("Skip this version")
assert(settings.DevFlowSkip==futureVersion)
choose("DevFlow updates")
choose("Daily checks: On")
assert(settings.DevFlowManualUpdates)
remoteVersion="2.4.0"
choose("Check now")
assert(visible("You’re up to date") and updatesSent==0)
remoteVersion=futureVersion
choose("Check now")
if managed then
    local copies = #requests
    choose("Ask my agent to update")
    choose("Select prompt")
    flush()
    assert(visible("Update with your agent") and updatesSent==0 and #requests==copies)
    choose("Back")
    choose("Install with companion")
    assert(buttons()[1].Text=="Back" and updatesSent==0)
    choose("Exclude workspaces")
    choose("Download and install")
    assert(visible("Update verified") and updatesSent==1)
    choose("Done")
else
    choose("Update now")
    assert(visible("Update the standalone plugin") and updatesSent==0)
    choose("Back")
    choose("Back")
end
assert(visible("Project overview") and buttons()[1].Text=="Check this device")
for _,case in {{"Off","Off (manual check)"},{"Just enabled — restart pending","Restart pending"},
    {"On in this session","On (manual check)"},{"Not sure / Back","Not checked"}} do
    choose("Check Drafts Mode")
    choose(case[1])
    assert(visible("Drafts Mode: "..case[2]))
    assert(not plugin.acknowledged)
end
choose("Check Drafts Mode")
choose("Ask my agent to check")
choose("Back")
choose("On in this session")
choose("Check this device")
choose("Device requirements")
choose("Back")
assert(visible("Done on this device") and not plugin.acknowledged)
choose("Back")
choose("Review script drafts")
assert(visible("Finish script changes"))
local reviewed = false
for _,item in objects do
    if item.Parent and item.kind=="TextBox" and item.Text:find("ALPHA, universe 101, place 202")
        and item.Text:find("AutoCommit and AutoVersioning") then reviewed=true end
end
assert(reviewed and not plugin.acknowledged)
choose("Back")
assert(not visible("Preview release notes"))
choose("Release Manager")
assert(visible("No recorded releases yet."))
choose("Compare ALPHA → BETA")
assert(visible("ALPHA v0.0.0 → BETA"))
choose("Back")
choose("Rollback guidance")
choose("Back")
choose("Preview release notes")
local found = false
for _,item in objects do
    if item.Parent and item.kind=="TextBox" and item.Text:find("ALPHA changes for universe 101, place 202") then found=true end
end
assert(found and not plugin.acknowledged)
choose("Back")
assert(visible("Preview release notes") and visible("Rollback guidance"))
choose("Back to overview")
assert(visible("Drafts Mode: On (manual check)"))
click.fire()
click.fire()
assert(visible("Drafts Mode: Not checked"))
choose("Check this device")
game.userId=404
choose("Done on this device")
assert(not plugin.acknowledged and visible("Close"))
choose("Close")
game.userId=303
click.fire()
local copies = #requests
choose("Check this device")
choose("Select prompt")
flush()
local function selectedPrompt()
    for _,item in objects do
        if item.Parent and item.kind=="TextBox" and item:IsFocused() and item.SelectionStart==#item.Text+1 then return item.Text end
    end
    error("Expected full prompt selection")
end
local prompt = selectedPrompt()
assert(prompt:find("universe 101, place 202") and prompt:find("Team Create") and prompt:find("workspace") and prompt:find("ask before"))
assert(not plugin.acknowledged and #requests==copies)
choose("Done on this device")
assert(settings.SkillRobloxDevFlowV2_101_202_303 and visible("Project overview"))
assert(buttons()[1].Text=="Review script drafts" and visible("Drafts Mode: Not checked"))
choose("Check an interrupted operation")
choose("Select prompt")
flush()
assert(selectedPrompt():find("Do not retry") and #requests==copies)
choose("Back")
choose("Bahasa Indonesia")
assert(visible("Ringkasan proyek") and visible("Drafts Mode: Belum diperiksa"))
choose("Periksa perangkat ini")
choose("Pilih prompt")
flush()
assert(selectedPrompt():find("universe 101, place 202") and selectedPrompt():find("bahasa Indonesia"))
choose("Kembali")
choose("Tutup")
plugin.Unloading.fire()
objects = {}
boot()
flush()
assert(not widget.Enabled, "Acknowledged account should start quietly")
click.fire()
assert(visible("Ringkasan proyek") and not visible("Selesai di perangkat ini"))
choose("English")
assert(visible("Project overview") and not visible("Already checked — dismiss reminder"))
game.PlaceId=505
ids.PlaceId.fire()
flush()
assert(visible("Already checked — dismiss reminder"))
choose("Remind me next time")
assert(not settings.SkillRobloxDevFlowV2_101_505_303)
click.fire()
choose("Already checked — dismiss reminder")
assert(settings.SkillRobloxDevFlowV2_101_505_303 and visible("Drafts Mode: Not checked"))
choose("Close")
game.userId=404
click.fire()
assert(visible("Already checked — dismiss reminder"))
choose("Remind me next time")
inspectError="Ambiguous object: Configuration"
click.fire()
assert(visible("Setup needs attention") and visible("Check duplicate objects before continuing. Keep both copies until the project owner confirms which one to use."))
plugin.Unloading.fire()
assert(not ids.GameId.fire and not ids.PlaceId.fire and not click.fire)
