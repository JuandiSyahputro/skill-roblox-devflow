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
function plugin:GetSetting() return false end
function plugin:SetSetting() self.acknowledged = true end
local function noop() end
local script = {}
local configured
local function require()
    return {isLocal=function(u,p) return u==0 and p==0 end, inspect=function() return configured end}
end
local Enum = setmetatable({KeyCode={Up=1,Down=2,Return=3,KeypadEnter=4}}, {__index=function() return {} end})
local stubs = {new=function(x,y) return {X=x,Y=y} end,zero={X=0,Y=0},fromScale=noop,fromHex=noop}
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
do
    -- INSERT_PLUGIN
end
flush()
assert(widget.Enabled and #buttons()==4)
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
    first.InputBegan.fire(input)
    first.InputBegan.fire(input)
    flush()
end
assert(buttons()[2].Text=="Use this place")
press(Enum.KeyCode.Return)
local box
for _,item in objects do if item.kind=="TextBox" and item.Parent then box=item end end
assert(box:IsFocused() and box.SelectionStart==#box.Text+1 and box.CursorPosition==1)
assert(box.Text:find("101") and box.Text:find("202"))
box.SelectionStart,box.CursorPosition=-1,45
box.SelectionChanged.fire()
flush()
assert(not box:IsFocused())
press(Enum.KeyCode.Return)
assert(buttons()[1].Text=="SINGLE")
press(Enum.KeyCode.Up)
press(Enum.KeyCode.KeypadEnter)
game.GameId,game.PlaceId=0,0
ids.GameId.fire()
ids.PlaceId.fire()
flush()
assert(not widget.Enabled)
click.fire()
assert(widget.Enabled and #buttons()==4)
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
for _,case in {{"Off","Off (manual check)"},{"Just enabled — restart pending","Restart pending"},
    {"On in this session","On (manual check)"},{"Not sure / Back","Unverified"}} do
    choose("Check Drafts Mode")
    choose(case[1])
    assert(visible("Drafts Mode: "..case[2]))
    assert(not plugin.acknowledged)
end
choose("Check Drafts Mode")
choose("On in this session")
assert(visible("I finished local setup"))
choose("Release Manager")
assert(visible("No recorded releases yet."))
choose("Compare ALPHA → BETA")
assert(visible("ALPHA v0.0.0 → BETA"))
choose("Back")
choose("Rollback guidance")
choose("Back")
choose("Back to device setup")
choose("Preview release notes")
local found = false
for _,item in objects do
    if item.Parent and item.kind=="TextBox" and item.Text:find("ALPHA changes for universe 101, place 202") then found=true end
end
assert(found and not plugin.acknowledged)
choose("Back")
assert(visible("I finished local setup"))
click.fire()
click.fire()
assert(visible("Drafts Mode: Unverified"))
game.userId=404
choose("Finish device setup only")
assert(not plugin.acknowledged and visible("Close"))
plugin.Unloading.fire()
assert(not ids.GameId.fire and not ids.PlaceId.fire and not click.fire)
