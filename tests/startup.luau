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
function game:GetService() return self end
function game:GetPropertyChangedSignal(key) return ids[key] end
local widget, click = {Enabled=false}, signal()
local plugin = {Unloading=signal()}
function plugin:CreateToolbar() return self end
function plugin:CreateButton() return {Click=click} end
function plugin:CreateDockWidgetPluginGuiAsync() return widget end
local function noop() end
local script = {}
local function require()
    return {isLocal=function(u,p) return u==0 and p==0 end, inspect=noop}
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
plugin.Unloading.fire()
assert(not ids.GameId.fire and not ids.PlaceId.fire and not click.fire)
