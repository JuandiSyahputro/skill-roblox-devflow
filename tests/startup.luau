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
local heartbeat
function task.delay(seconds,fn,step)
    if seconds==20 then heartbeat=fn return end
    task.defer(function() fn(step) end)
end
local function flush()
    while #pending > 0 do table.remove(pending,1)() end
end
local ids = {GameId=signal(), PlaceId=signal()}
local game = {Name="Place1", GameId=0, PlaceId=0}
function game:GetProductInfoAsync(place)
    if place==202 then return {Name="Harbor Circuit"} end
    error("Place metadata unavailable")
end
local requests = {}
local clipboardWrites,copyOffline={},false
local checks,updatesSent = 0,0
local downloads=0
local futureVersion = "99.10.0"
local remoteVersion = futureVersion
local pickerCalls = {}
local connections = 0
local dialogRequests, installs = 0,0
local saveMarker
local syncCalls,teamOn,draftsOn={},true,true
function game:GenerateGUID() return string.rep("c",32) end
function game:JSONDecode(body)
    if type(body)=="table" then return body end
    return {tag_name="v"..remoteVersion,body="Faster setup\nNew tools",
        assets={{name="skill-roblox-devflow-"..remoteVersion..".zip",digest="sha256:"..string.rep("c",64)}}}
end
function game:RequestAsync(request)
    if request.Url:find("/v1/copy") then
        assert(managed and request.Headers["X-DevFlow-Key"]==string.rep("a",32))
        if copyOffline then error("Offline") end
        local ticket=string.rep("d",32)
        if request.Body=="prepare" then
            return {Success=true,StatusCode=200,Body={ticket=ticket,proof=string.rep("b",32)}}
        end
        assert(request.Body:sub(1,33)==ticket.." ")
        table.insert(clipboardWrites,request.Body:sub(34))
        return {Success=true,StatusCode=200,Body={copied=true,proof=string.rep("b",32)}}
    end
    if request.Url:find("/v1/collaboration") then
        local op,bits=request.Body:match("^303 101 202 "..string.rep("c",32).." (%w+) (.+)$")
        assert(op and (op=="read" and bits=="-" or bits==(teamOn and "1" or "0")..(draftsOn and "1" or "0")))
        table.insert(syncCalls,op)
        if op:find("team") then teamOn=op=="team1" end
        if op:find("drafts") then draftsOn=op=="drafts1" end
        return {Success=true,StatusCode=200,Body={proof=string.rep("b",32),team=teamOn,drafts=draftsOn}}
    end
    if request.Url:find("/v1/places") then
        if request.Body=="303 connect -" then
            connections+=1
            if request.Url:find(":48763/") then error("Manual helper offline") end
            assert(request.Url:find(":48764/"))
            return {Success=true,StatusCode=200,Body={proof=string.rep(if connections==2 then "x" else "b",32),places=true,session=true}}
        end
        assert(request.Url:find(":48764/"))
        if request.Body=="303 save "..string.rep("c",32) then
            assert(saveMarker and saveMarker.Enabled)
            dialogRequests+=1
            return {Success=true,StatusCode=200,Body={proof=string.rep("b",32),requested=true}}
        end
        table.insert(pickerCalls,request.Body)
        local ticket=request.Body:match("^303 (%w+) ")
        local nextChoice=({owners={"Personal","group"},group={"Example","experience"},experience={"Lobby","destination"}})[ticket]
        local answer={proof=string.rep("b",32)}
        if nextChoice then
            answer.items={{label=nextChoice[1],ticket=nextChoice[2]}}
            answer.more=""
        else
            answer.error="Studio cancelled"
        end
        return {Success=true,StatusCode=200,Body=answer}
    end
    if request.Method=="GET" then
        checks+=1
        return {Success=true,Body="release"}
    elseif request.Url:find("/v1/update") then
        if request.Body==futureVersion.." "..string.rep("c",64).." download" then
            downloads+=1
            return {Success=true,StatusCode=200,Body="downloaded:"..futureVersion..":"..string.rep(if downloads==1 then "x" else "b",32)}
        end
        updatesSent+=1
        assert(request.Body==futureVersion.." "..string.rep("c",64).." install-global")
        return {Success=true,StatusCode=200,Body="updated:"..futureVersion..":0:"..string.rep("b",32)}
    end
    table.insert(requests,request)
    error("Unexpected plugin request")
end
function game:IsLoaded() return false end
function game:IsEdit() return true end
function game:GetUserId() return self.userId or 303 end
function game:GetGroupsAsync(user)
    assert(user==303)
    return {{Name="Island Team",Id=404}}
end
function game:GetService() return self end
function game:GetPropertyChangedSignal(key) return ids[key] end
local widget, click = {Enabled=false}, signal()
local plugin = {Unloading=signal()}
function plugin:CreateToolbar() return self end
function plugin:CreateButton() return {Click=click} end
function plugin:CreateDockWidgetPluginGuiAsync(id)
    if id=="SkillRobloxDevFlowSetupV2" then return widget end
    assert(id=="DevFlowOpen"..string.rep("c",32) or id=="DevFlowSave"..string.rep("c",32))
    local marker={Destroy=function(self) self.Enabled=false end}
    if id:find("DevFlowSave") then saveMarker=marker end
    return marker
end
local settings = {}
function plugin:GetSetting(name) return settings[name] end
function plugin:SetSetting(name,value)
    settings[name]=value
    if name:find("SkillRobloxDevFlowV2_") then self.acknowledged=true end
end
local function noop() end
local script = {}
local configured,inspectError
function game:TryBeginRecording() return "setup" end
function game:FinishRecording(recording) assert(recording=="setup") end
local function require()
    return {isLocal=function(u,p) return u==0 and p==0 end, create=function(storage,u,p,env,adopt)
        assert(not configured and u==game.GameId and p==game.PlaceId and u>0 and p>0 and not adopt)
        installs+=1
        configured={Parent=game,GetAttribute=function(_,k) return if k=="Environment" then env else "0.0.0" end}
        configured.Versions={GetChildren=function() return {} end}
        return configured
    end, inspect=function()
        if inspectError then error(inspectError) end
        return configured
    end}
end
local Enum = setmetatable({CreatorType={Group="Group",User="User"},KeyCode={Up=1,Down=2,Return=3,KeypadEnter=4,Left=5}}, {__index=function() return {} end})
local stubs = {new=function(x,y) return {X=x,Y=y} end,zero={X=0,Y=0},fromScale=noop,fromRGB=noop,fromHex=function(hex) return hex end}
local DockWidgetPluginGuiInfo, UDim2, UDim, Color3, Vector2 = stubs, stubs, stubs, stubs, stubs
local objects = {}
local Instance = {}
function Instance.new(kind)
    local obj = {kind=kind,Activated=signal(),InputBegan=signal(),Focused=signal(),SelectionChanged=signal(),
        AbsolutePosition={Y=0}, AbsoluteSize={Y=44}, AbsoluteWindowSize={Y=300}}
    function obj:CaptureFocus()
        self.active=true
        if self.Focused.fire then self.Focused.fire() end
    end
    function obj:ReleaseFocus() self.active=false end
    function obj:IsFocused() return self.active end
    function obj:GetPropertyChangedSignal() return self.SelectionChanged end
    function obj:Destroy()
        for _,child in self:GetChildren() do child:Destroy() end
        self.Parent=nil
    end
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
assert(widget.Enabled and #buttons()==5 and checks==1 and connections==0)
local localButton = buttons()[2]
ids.GameId.fire()
flush()
assert(buttons()[2]==localButton)
do
    local function selectRow(label)
        for _,button in buttons() do
            if button.Text==label then button.Activated.fire() flush() return end
        end
        error("Missing picker action "..label)
    end
    local function textBox()
        for _,item in objects do
            if item.Parent and item.kind=="TextBox" then return item end
        end
        error("Missing local workspace field")
    end
    selectRow("How it works & file locations")
    selectRow("Back")
    selectRow("Enable companion")
    if managed then
        selectRow("Retry connection")
        assert(heartbeat and connections==4)
        heartbeat()
        assert(connections==5 and dialogRequests==0)
        selectRow("Companion settings")
    else
        selectRow("Back")
        assert(connections==0)
    end
    selectRow("Bahasa Indonesia")
    selectRow("Lanjut tanpa pendamping")
    selectRow("Lanjut secara lokal")
    selectRow("Buat workspace baru")
    assert(dialogRequests==0)
    selectRow("Kembali")
    selectRow("Kembali")
    if managed then
        heartbeat()
        assert(connections==5)
        selectRow("Pengaturan pendamping")
        selectRow("Aktifkan pendamping")
    end
    selectRow("Lanjut secara lokal")
    assert(#buttons()==3 and buttons()[1].Text=="Buat workspace baru")
    selectRow("Lanjutkan workspace")
    selectRow("Kembali")
    selectRow("Kembali")
    selectRow("Buat experience di Roblox")
    selectRow("SINGLE")
    selectRow("Bantuan")
    selectRow("Kembali")
    selectRow("Kembali")
    selectRow("Kembali")
    selectRow("Buka experience yang ada")
    selectRow("Kembali")
    selectRow("English")
    selectRow("Continue developing locally")
    assert(#buttons()==3 and buttons()[1].Text=="Start a new workspace")
    selectRow("Start a new workspace")
    assert(dialogRequests==(if managed then 1 else 0))
    assert(not saveMarker or not saveMarker.Enabled)
    selectRow("Check cloud IDs")
    assert(installs==0)
    selectRow("Back")
    selectRow("Resume a workspace")
    local input=textBox()
    assert(input:IsFocused() and input.TextEditable)
    for _,bad in {"", "Place1", string.rep("a",31),string.rep("z",32),"../"..string.rep("a",29)} do
        input.Text=bad
        selectRow("Continue")
        assert(textBox()==input and input:IsFocused())
    end
    local id=string.rep("a9",16)
    input.Text="  "..id:upper().." "
    selectRow("Continue")
    assert(textBox().Text:find(id,1,true) and textBox().Text:find("Do not create or migrate",1,true))
    selectRow("Back")
    assert(textBox().Text==id and textBox():IsFocused())
    selectRow("Back")
    selectRow("Back")
    assert(#requests==0 and #pickerCalls==0)
    selectRow("Open an existing experience")
    assert(#buttons()==2 and buttons()[2].Text=="Back")
    local highlight=buttons()[1].BackgroundColor3
    selectRow("Select…")
    if managed then
        selectRow("Personal")
        assert(buttons()[2].BackgroundColor3==highlight)
        selectRow("Select…")
        selectRow("Example")
        assert(buttons()[3].BackgroundColor3==highlight)
        selectRow("Select…")
        selectRow("Lobby")
        assert(#pickerCalls==3 and buttons()[5].Text=="Open")
        selectRow("Personal")
        selectRow("Personal")
        assert(#buttons()==5)
        game.userId=404
        selectRow("Open")
        assert(#pickerCalls==4)
        game.userId=303
        selectRow("Open")
        assert(#pickerCalls==5 and pickerCalls[5]=="303 destination "..string.rep("c",32))
        buttons()[1].InputBegan.fire({KeyCode=Enum.KeyCode.Left})
        flush()
    else
        assert(#pickerCalls==0)
        selectRow("Back")
        selectRow("Back")
    end
    assert(#buttons()==7)
end
local function field(name)
    for _,item in objects do
        if item.Parent and item.Name==name then return item end
    end
    error("Missing field: "..name)
end
assert(buttons()[2].Text=="Create a cloud experience")
buttons()[2].Activated.fire()
flush()
local input=field("ExperienceName")
assert(input:IsFocused() and input.TextEditable and not input.ClearTextOnFocus)
input.Text="   "
assert(buttons()[4].Text=="Create")
buttons()[4].Activated.fire()
assert(field("ExperienceName")==input and input:IsFocused())
input.Text="  Pulau 🌴  "
input.InputBegan.fire({KeyCode=Enum.KeyCode.Left})
assert(field("ExperienceName")==input)
buttons()[1].Activated.fire()
assert(buttons()[2].Text=="Island Team · 404")
buttons()[2].Activated.fire()
assert(field("ExperienceName").Text==input.Text and buttons()[2].Text=="SINGLE")
buttons()[2].Activated.fire()
assert(buttons()[4].Text:find("PRODUCTION") and buttons()[3].Text:find("BETA"))
buttons()[3].Activated.fire()
assert(buttons()[1].Text=="Island Team · 404" and buttons()[2].Text=="BETA")
buttons()[4].Activated.fire()
local name=field("CloudName")
assert(name.Text=="Pulau 🌴" and not name.TextEditable)
name:CaptureFocus()
flush()
assert(name.CursorPosition==1 and name.SelectionStart==#name.Text+1)
buttons()[1].Activated.fire()
assert(field("CloudName")==name and #requests==0)
buttons()[2].Activated.fire()
flush()
assert(field("ExperienceName").Text=="Pulau 🌴")
assert(buttons()[1].Text=="Island Team · 404" and buttons()[2].Text=="BETA")
buttons()[4].Activated.fire()
game.CreatorId,game.CreatorType=404,if managed then "Group" else "User"
game.GameId=101
ids.GameId.fire()
flush()
assert(#buttons()==1 and buttons()[1].Text=="Cancel")
game.PlaceId=202
ids.PlaceId.fire()
flush()
local placeHeader,foundDetails
for _,item in objects do
    if item.Name=="PlaceName" then placeHeader=item end
    if item.Parent and item.kind=="TextLabel" and item.Name~="PlaceName" and item.Text=="Harbor Circuit" then foundDetails=true end
end
assert(placeHeader.Text=="Harbor Circuit" and foundDetails)
local function press(code)
    local input = {KeyCode=code}
    local first = buttons()[1]
    local container = first.Parent
    if container.kind=="Frame" then container=container.Parent end
    first.InputBegan.fire(input)
    flush()
    container.InputBegan.fire(input)
    flush()
end
assert(buttons()[1].Text=="Use this place")
assert(#buttons()==3 and buttons()[2].Text=="Update available  ·  v"..futureVersion)
assert(buttons()[3].Text=="Cancel")
local selected, normal = buttons()[1].BackgroundColor3, buttons()[2].BackgroundColor3
assert(selected ~= normal)
buttons()[1].Activated.fire()
assert(buttons()[if managed then 3 else 1].BackgroundColor3==selected)
assert(buttons()[5].Text=="Help")
buttons()[6].Activated.fire()
flush()
press(Enum.KeyCode.Down)
assert(buttons()[1].BackgroundColor3==normal and buttons()[2].BackgroundColor3==selected)
press(Enum.KeyCode.Down)
assert(buttons()[2].BackgroundColor3==normal and buttons()[3].BackgroundColor3==selected)
assert(#requests==0)
press(Enum.KeyCode.Up)
press(Enum.KeyCode.Up)
press(Enum.KeyCode.Return)
assert(buttons()[1].Text:find("SINGLE"))
assert(buttons()[if managed then 3 else 1].BackgroundColor3==selected)
press(if managed then Enum.KeyCode.Up else Enum.KeyCode.Down)
press(Enum.KeyCode.Return)
assert(buttons()[1].Text=="Back" and buttons()[2].Text=="Confirm setup")
press(Enum.KeyCode.Left)
press(Enum.KeyCode.Return) -- Focus returned to ALPHA
local reviewAlpha=false
for _,item in objects do
    if item.Parent and item.Text=="ALPHA  •  Harbor Circuit" then reviewAlpha=true end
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
local profile="ALPHA"
assert(placeHeader.Text=="Place1")
configured = {Parent=game,GetAttribute=function(_,key) return if key=="Environment" then profile else "0.0.0" end}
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
assert(not visible("Skip this version") and not visible("Remind me tomorrow"))
choose("Daily checks: On")
assert(settings.DevFlowManualUpdates)
remoteVersion="2.4.0"
choose("Check now")
assert(visible("You’re up to date") and not visible("Download Now") and updatesSent==0)
remoteVersion=futureVersion
choose("Check now")
if managed then
    local copies = #requests
    assert(buttons()[1].Text=="Download Now" and downloads==0)
    choose("Download Now")
    assert(visible("Download not verified") and downloads==1 and updatesSent==0 and not visible("Install Now"))
    choose("Select download link")
    flush()
    assert(visible("https://github.com/JuandiSyahputro/skill-roblox-devflow/releases/download/v"..futureVersion.."/skill-roblox-devflow-"..futureVersion..".zip"))
    choose("Back")
    choose("Ask my agent to update")
    choose("Copy")
    assert(visible("Copied!"))
    flush()
    assert(visible("Update with your agent") and updatesSent==0 and #requests==copies)
    choose("Back")
    assert(not visible("Install with companion") and not visible("Install Now") and updatesSent==0)
    choose("Download Now")
    assert(visible("Download verified") and downloads==2 and updatesSent==0)
    choose("Later")
    assert(visible("Review downloaded ZIP") and not visible("Skip this version") and updatesSent==0)
    choose("Check now")
    choose("Review downloaded ZIP")
    choose("Exclude workspaces")
    choose("Install Now")
    assert(visible("Update verified") and updatesSent==1 and downloads==2 and not settings.DevFlowDownloaded)
    choose("Done")
else
    choose("Download from GitHub")
    assert(visible("Select download link") and downloads==0 and updatesSent==0)
    choose("Back")
    choose("Update now")
    assert(visible("Update the standalone plugin") and updatesSent==0)
    choose("Back")
    choose("Back")
end
assert(visible("Project overview") and buttons()[1].Text=="Check this device")
do
    local writes,placeChecks=#clipboardWrites,connections
    choose("Companion settings")
    choose("How it works & file locations")
    choose("Back")
    if managed then
        choose("Use manual copy only")
        assert(visible("Manual copy · Ctrl+C or ⌘C"))
        choose("Back")
        choose("Check this device")
        choose("Copy")
        assert(visible("Press Ctrl+C or ⌘C"))
        flush()
        choose("Back")
        choose("Companion settings")
        copyOffline=true
        choose("Enable companion")
        assert(visible("Retry connection") and settings.DevFlowManualCopy_303)
        copyOffline=false
        choose("Retry connection")
        assert(visible("Connection verified · localhost:48764") and not settings.DevFlowManualCopy_303)
    else
        choose("Enable companion")
        assert(visible("This standalone plugin needs a paired installation. Follow INSTALL.md, then restart Studio."))
        choose("Back")
    end
    assert(#clipboardWrites==writes and connections==placeChecks)
    choose("Bahasa Indonesia")
    assert(visible("Pengaturan pendamping"))
    choose("Kembali")
    assert(visible("Ringkasan proyek"))
    choose("English")
end
local function selectedPrompt()
    for _,item in objects do
        if item.Parent and item.kind=="TextBox" and item:IsFocused() and item.SelectionStart==#item.Text+1 then return item.Text end
    end
    error("Expected full prompt selection")
end
choose("Team Create")
assert(not visible("Check status") and not visible("Report checked status") and not visible("Copy"))
if managed then
    assert(visible("Team Create  ·  On") and visible("Drafts Mode  ·  On"))
    buttons()[2].Activated.fire()
    assert(visible("Drafts Mode  ·  Off"))
    buttons()[1].Activated.fire()
    assert(visible("Team Create  ·  Off") and #buttons()==2)
    buttons()[1].Activated.fire()
    buttons()[2].Activated.fire()
    assert(visible("Drafts Mode  ·  On"))
    assert(table.concat(syncCalls,",")=="read,drafts0,team0,team1,drafts1")
    flush()
    for _,item in objects do
        assert(item.Name~="SyncIndicator" or not item.Parent)
    end
else
    assert(#buttons()==1 and #syncCalls==0)
end
choose("Back")
choose("Check this device")
assert(visible("Device requirements") and visible("Prompt for your AI agent"))
assert(#buttons()==3 and buttons()[1].Text=="Copy")
local beforeManual=#clipboardWrites
copyOffline=true
choose("Copy")
assert(visible("Press Ctrl+C or ⌘C"))
flush()
assert(selectedPrompt():find("workspace") and #clipboardWrites==beforeManual)
copyOffline=false
assert(visible("Done on this device") and not plugin.acknowledged)
choose("Back")
assert(not visible("Review script drafts"))
choose("AutoCommit & AutoSave")
local beforeAutomation=#requests
assert(visible("AutoCommit") and visible("AutoSave") and #buttons()==4)
assert(buttons()[1].Text=="Copy")
for _,action in {"combined","AutoCommit","AutoSave","combined"} do
    local button=buttons()[({combined=1,AutoCommit=2,AutoSave=3})[action]]
    assert(button.Text=="Copy")
    button.Activated.fire()
    assert(button.Text==(if managed then "Copied!" else "Press Ctrl+C or ⌘C"))
    flush()
    local text=selectedPrompt()
    if managed then assert(clipboardWrites[#clipboardWrites]==text) else assert(#clipboardWrites==0) end
    assert(text:find("ALPHA, universe 101, place 202 and Studio user 303"))
    assert(text:find("explicit approval") and text:find("Never retry") and #requests==beforeAutomation)
    if action=="combined" then
        assert(text:find("one explicit approval") and text:find("commit just those drafts"))
        assert(text:find("record the version, save once with notes and verify Version History"))
    elseif action=="AutoCommit" then
        assert(text:find("select the drafts") and text:find("generated commit message") and not text:find("Version History"))
    else
        assert(text:find("Version History") and text:find("record the version if needed") and not text:find("Drafts Mode"))
    end
    assert(visible("AutoCommit & AutoSave") and buttons()[3].Text=="Copy")
end
profile="PRODUCTION"
buttons()[2].Activated.fire()
assert(visible("Project overview") and not visible("Copy"))
choose("AutoCommit & AutoSave")
assert(visible("Production requires manual commits and saves.") and #buttons()==1)
profile="ALPHA"
assert(not plugin.acknowledged)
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
assert(visible("Project overview"))
click.fire()
click.fire()
assert(not visible("Drafts Mode: Not checked"))
choose("Check this device")
game.userId=404
choose("Done on this device")
assert(not plugin.acknowledged and visible("Close"))
choose("Close")
game.userId=303
click.fire()
local copies = #requests
choose("Check this device")
choose("Copy")
flush()
local prompt = selectedPrompt()
assert(prompt:find("universe 101, place 202") and not prompt:find("Team Create") and prompt:find("workspace") and prompt:find("ask before"))
assert(not plugin.acknowledged and #requests==copies)
local box
for _,item in objects do if item.kind=="TextBox" and item.Parent then box=item end end
assert(box:IsFocused() and box.SelectionStart==#box.Text+1 and box.CursorPosition==1)
box.SelectionStart,box.CursorPosition=-1,45
box.SelectionChanged.fire()
flush()
assert(not box:IsFocused())
choose("Done on this device")
assert(settings.SkillRobloxDevFlowV2_101_202_303 and visible("Project overview"))
assert(buttons()[1].Text=="AutoCommit & AutoSave")
choose("Check an interrupted operation")
choose("Copy")
flush()
assert(selectedPrompt():find("Do not retry") and #requests==copies)
choose("Back")
choose("Bahasa Indonesia")
assert(visible("Ringkasan proyek"))
choose("AutoCommit & AutoSave")
for index,action in {"gabungan","AutoCommit","AutoSave"} do
    assert(buttons()[index].Text=="Salin")
    buttons()[index].Activated.fire()
    flush()
    local text=selectedPrompt()
    assert(text:find("bahasa Indonesia") and text:find("Jangan ulangi"))
    if action=="gabungan" then
        assert(text:find("satu persetujuan eksplisit") and text:find("catat versi, simpan sekali"))
    else
        assert(text:find(action..":"))
    end
end
choose("Kembali")
draftsOn=false
choose("Team Create")
if managed then assert(visible("Drafts Mode  ·  Nonaktif")) end
assert(not visible("Periksa status"))
choose("Kembali")
choose("Periksa perangkat ini")
assert(visible("Persyaratan perangkat") and visible("Prompt untuk agen AI"))
choose("Salin")
flush()
assert(selectedPrompt():find("universe 101, place 202") and selectedPrompt():find("bahasa Indonesia"))
if managed then assert(clipboardWrites[#clipboardWrites]==selectedPrompt()) end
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
assert(visible("Place 505") and not visible("Harbor Circuit"))
assert(visible("Already checked — dismiss reminder"))
choose("Remind me next time")
assert(not settings.SkillRobloxDevFlowV2_101_505_303)
click.fire()
choose("Already checked — dismiss reminder")
assert(settings.SkillRobloxDevFlowV2_101_505_303 and visible("Project overview"))
choose("Close")
game.userId=404
click.fire()
assert(visible("Already checked — dismiss reminder"))
choose("Remind me next time")
inspectError="Ambiguous object: Configuration"
click.fire()
assert(visible("Setup needs attention") and visible("Check duplicate objects before continuing. Keep both copies until the project owner confirms which one to use."))
inspectError,configured,game.userId=nil,nil,303
game.GameId,game.PlaceId=0,0
ids.GameId.fire()
flush()
choose("Continue without companion")
choose("Continue developing locally")
choose("Start a new workspace")
game.PlaceId=808
ids.PlaceId.fire()
flush()
assert(installs==0 and visible("Waiting for Studio"))
game.GameId=707
ids.GameId.fire()
flush()
assert(installs==0 and visible("Choose an environment") and not visible("Start a new workspace"))
choose("Help")
assert(visible("Choosing an environment") and installs==0)
for _,env in {"SINGLE","ALPHA","BETA","PRODUCTION"} do assert(visible(env)) end
choose("Back")
choose("BETA  ·  Review changes before release")
assert(installs==0 and visible("Review your choices"))
choose("Back")
choose("ALPHA  ·  Build and test new features")
assert(installs==0)
choose("Confirm setup")
assert(installs==1 and configured:GetAttribute("Environment")=="ALPHA" and visible("Project overview"))
click.fire()
click.fire()
assert(installs==1 and visible("Project overview"))
configured=nil
game.PlaceId=809
ids.PlaceId.fire()
flush()
assert(installs==1 and visible("Use this place"))
assert(not visible("Start a new workspace"))
local priorRequests=dialogRequests
assert(not visible("Continue developing locally"))
choose("Use this place")
assert(installs==1 and visible("Choose an environment") and not visible("Start a new workspace"))
choose("PRODUCTION  ·  Live game · manual commits and saves")
assert(visible("Production: commit and save manually.") and installs==1)
choose("Cancel")
assert(dialogRequests==priorRequests)
game.GameId,game.PlaceId=0,0
click.fire()
choose("Continue without companion")
choose("Continue developing locally")
choose("Start a new workspace")
plugin.Unloading.fire()
objects={}
game.GameId,game.PlaceId=901,902
settings={}
boot()
flush()
assert(visible("Choose an environment") and not visible("Use this place") and installs==1)
choose("Back")
assert(visible("Use this place") and #buttons()==3 and installs==1)
choose("Use this place")
choose("Cancel")
click.fire()
assert(visible("Use this place") and installs==1)
choose("Use this place")
choose("SINGLE  ·  One place for development")
choose("Confirm setup")
assert(installs==2 and configured:GetAttribute("Environment")=="SINGLE")
plugin.Unloading.fire()
assert(not ids.GameId.fire and not ids.PlaceId.fire and not click.fire)
