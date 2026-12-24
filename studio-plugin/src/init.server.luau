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
    DockWidgetPluginGuiInfo.new(Enum.InitialDockState.Float,false,true,480,650,310,300))
widget.Title = "Skill Roblox DevFlow"
local light = {
    canvas=Color3.fromHex("F1F4F8"), surface=Color3.fromHex("FFFFFF"),
    text=Color3.fromHex("233146"), muted=Color3.fromHex("536379"), mint=Color3.fromHex("256851"),
    ink=Color3.fromHex("FCFDFF"), focus=Color3.fromHex("A95311"), warning=Color3.fromHex("855B22"),
    accent=Color3.fromHex("43679A"), rule=Color3.fromHex("D7DFE9"), caution=Color3.fromHex("FAEFDB"),
    hover=Color3.fromHex("E4EBF5"), highlight=Color3.fromHex("305687"), primary=Color3.fromHex("39629C"),
    checking=Color3.fromHex("80551E"), error=Color3.fromHex("A2414C"), field=Color3.fromHex("E9EEF5"),
}
local dark = {
    canvas=Color3.fromHex("1E2126"), surface=Color3.fromHex("272B32"),
    text=Color3.fromHex("DDE1E7"), muted=Color3.fromHex("AEB5C0"), mint=Color3.fromHex("8EC9B1"),
    ink=Color3.fromHex("E7F0FF"), focus=Color3.fromHex("C8AE80"), warning=Color3.fromHex("D0B998"),
    accent=Color3.fromHex("93B7EF"), rule=Color3.fromHex("383F49"), caution=Color3.fromHex("39332C"),
    hover=Color3.fromHex("303947"), highlight=Color3.fromHex("406496"), primary=Color3.fromHex("365784"),
    checking=Color3.fromHex("D4B683"), error=Color3.fromHex("DE9994"), field=Color3.fromHex("242930"),
}
local palettes={light=light,dark=dark}
local studioSettings=settings().Studio
local function studioMode()
    local bg=studioSettings.Theme:GetColor(Enum.StudioStyleGuideColor.MainBackground)
    return if bg.R+bg.G+bg.B<1.5 then "dark" else "light"
end
local preference=plugin:GetSetting("DevFlowAppearance")
local initialAppearance = ""
local lastSystem=plugin:GetSetting("DevFlowSystemAppearance") or initialAppearance
local colors=palettes[preference] or palettes[lastSystem] or palettes[studioMode()]
local function round(item, radius)
    local corner = Instance.new("UICorner")
    corner.CornerRadius = UDim.new(0,radius)
    corner.Parent = item
end

local function border(item,color)
    local stroke=Instance.new("UIStroke")
    stroke.ApplyStrokeMode,stroke.Color,stroke.Thickness=Enum.ApplyStrokeMode.Border,color,1
    stroke.Parent=item
    return stroke
end

local function inset(item, x, y)
    local pad = Instance.new("UIPadding")
    pad.PaddingLeft, pad.PaddingRight = UDim.new(0,x), UDim.new(0,x)
    pad.PaddingTop, pad.PaddingBottom = UDim.new(0,y), UDim.new(0,y)
    pad.Parent = item
    return pad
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
local header = chrome("Project","",UDim2.new(),60)
header.BackgroundColor3=colors.surface
inset(header,18,0)
local mark = Instance.new("TextLabel")
mark.Name,mark.Text,mark.Font,mark.TextSize="FlowMark","DF",Enum.Font.GothamBold,15
mark.BackgroundColor3,mark.TextColor3,mark.BorderSizePixel=colors.primary,colors.ink,0
mark.Size, mark.Position = UDim2.new(0,34,0,34), UDim2.new(0,0,0.5,-17)
round(mark,9)
mark.Parent = header
local brand=Instance.new("TextLabel")
brand.Name,brand.Text,brand.BackgroundTransparency="Brand","DEVFLOW",1
brand.TextColor3,brand.Font,brand.TextSize=colors.accent,Enum.Font.GothamBold,11
brand.TextXAlignment=Enum.TextXAlignment.Left
brand.Position,brand.Size=UDim2.new(0,44,0,11),UDim2.new(1,-196,0,15)
brand.Parent=header
local projectName = Instance.new("TextLabel")
projectName.Name, projectName.BackgroundTransparency = "PlaceName",1
projectName.Position, projectName.Size = UDim2.new(0,44,0,26),UDim2.new(1,-196,0,22)
projectName.TextColor3, projectName.Font, projectName.TextSize = colors.text,Enum.Font.GothamMedium,15
projectName.TextXAlignment, projectName.TextTruncate = Enum.TextXAlignment.Left,Enum.TextTruncate.AtEnd
projectName.Parent = header
local companionStatus = Instance.new("TextLabel")
companionStatus.Name, companionStatus.BackgroundTransparency = "CompanionStatus",1
companionStatus.Position, companionStatus.Size = UDim2.new(1,-148,0.5,-19),UDim2.new(0,148,0,38)
companionStatus.Font, companionStatus.TextSize = Enum.Font.GothamMedium,13
companionStatus.TextXAlignment = Enum.TextXAlignment.Right
companionStatus.TextWrapped = true
companionStatus.Parent = header
local footer=chrome("Footer","",UDim2.new(0,0,1,-50),50)
footer.BackgroundColor3=colors.canvas
local footerRule=Instance.new("Frame")
footerRule.Size,footerRule.BorderSizePixel,footerRule.BackgroundColor3=UDim2.new(1,0,0,1),0,colors.rule
footerRule.ZIndex,footerRule.Parent=2,footer
local keyboardHelp = chrome("KeyboardHelp","",UDim2.new(),50)
keyboardHelp.Size=UDim2.new(1,-152,1,0)
keyboardHelp.Parent=footer
keyboardHelp.BackgroundColor3=colors.canvas
local indonesian = plugin:GetSetting("DevFlowLanguage") == "id"
local function tr(en, id)
    return if indonesian then id else en
end
local canGoBack=false
local function shortcuts(canReturn)
    canGoBack=canReturn
    for _,item in keyboardHelp:GetChildren() do item:Destroy() end
    local count=if canReturn then 3 else 2
    local compact=keyboardHelp.AbsoluteSize.X<count*100
    for i,pair in {{"↑↓",tr("Navigate","Navigasi")},{"Enter",tr("Choose","Pilih")},{"←",tr("Back","Kembali")}} do
        if i>count then break end
        local cell=Instance.new("TextLabel")
        cell.BackgroundTransparency,cell.Text,cell.TextColor3=1,if compact then "" else pair[2],colors.muted
        cell.TextSize,cell.Font,cell.TextXAlignment=12,Enum.Font.GothamMedium,Enum.TextXAlignment.Left
        local width=if i==2 then 40 else 26
        cell.Position,cell.Size=UDim2.new((i-0.5)/count,if compact then 0 else width-42,0,0),UDim2.new(0,64,1,0)
        local cap=Instance.new("TextLabel")
        cap.Position,cap.Size=UDim2.new(0,if compact then -width/2 else -width-5,0.5,-11),UDim2.new(0,width,0,22)
        cap.Text,cap.Font,cap.TextSize=pair[1],Enum.Font.GothamMedium,if i==2 then 12 else 14
        cap.TextColor3,cap.BackgroundColor3,cap.BorderSizePixel=colors.text,colors.surface,0
        round(cap,4)
        border(cap,colors.rule)
        cap.Parent,cell.Parent=cell,keyboardHelp
    end
end
local panel = Instance.new("ScrollingFrame")
panel.Name = "Page"
panel.Position, panel.Size = UDim2.new(0,0,0,60),UDim2.new(1,0,1,-110)
panel.CanvasSize = UDim2.new()
panel.AutomaticCanvasSize = Enum.AutomaticSize.Y
panel.ScrollBarThickness = 4
panel.BackgroundColor3 = colors.canvas
panel.ScrollBarImageColor3 = colors.rule
panel.ScrollingDirection = Enum.ScrollingDirection.Y
panel.BorderSizePixel = 0
panel.Parent = widget
local layout = Instance.new("UIListLayout")
layout.HorizontalAlignment = Enum.HorizontalAlignment.Center
layout.SortOrder = Enum.SortOrder.LayoutOrder
layout.Padding = UDim.new(0,7)
layout.Parent = panel

local order = 0
local choices, current = {}, 0
local promptBox, nameInput, goBack
local restoreLabel

-- Repaint the existing controls, never re-run a page's network or Studio action.
local selector=Instance.new("Frame")
selector.Name,selector.BorderSizePixel="Appearance",0
selector.Position,selector.Size=UDim2.new(1,-148,0.5,-19),UDim2.new(0,138,0,38)
round(selector,10)
local modeBorder=border(selector,colors.rule)
selector.Parent=footer
local modes={}
local function paintModes()
    selector.BackgroundColor3=colors.surface
    modeBorder.Color=colors.rule
    for mode,button in modes do
        local selected=colors==palettes[mode]
        button.Text=if mode=="dark" then tr("Dark","Gelap") else tr("Light","Terang")
        button.BackgroundTransparency=if selected then 0 else 1
        button.BackgroundColor3=colors.primary
        button.TextColor3=if selected then colors.ink else colors.text
        button.Font=if selected then Enum.Font.GothamBold else Enum.Font.GothamMedium
    end
end
local function applyMode(nextColors)
    if colors==nextColors then return end
    local function translate(value)
        for role,old in colors do
            if value==old then return nextColors[role] end
        end
        return value
    end
    local function repaint(item)
        local class=item.ClassName
        if class=="UIStroke" then
            item.Color=translate(item.Color)
        elseif class=="Frame" or class=="TextLabel" or class=="TextButton" or class=="TextBox" then
            item.BackgroundColor3=translate(item.BackgroundColor3)
            if class~="Frame" then item.TextColor3=translate(item.TextColor3) end
            if class=="TextBox" then item.PlaceholderColor3=translate(item.PlaceholderColor3) end
        end
        for _,child in item:GetChildren() do repaint(child) end
    end
    repaint(header)
    repaint(panel)
    for _,choice in choices do
        choice.background=translate(choice.background)
        choice.foreground=translate(choice.foreground)
    end
    colors=nextColors
    panel.BackgroundColor3,panel.ScrollBarImageColor3=colors.canvas,colors.rule
    footer.BackgroundColor3,keyboardHelp.BackgroundColor3=colors.canvas,colors.canvas
    footerRule.BackgroundColor3=colors.rule
    paintModes()
    shortcuts(canGoBack)
end
for i,mode in {"light","dark"} do
    local button=Instance.new("TextButton")
    button.Name,button.BorderSizePixel,button.TextSize="Appearance_"..mode,0,13
    button.Position,button.Size=UDim2.new(0,(i-1)*66+3,0,3),UDim2.new(0,66,0,32)
    round(button,8)
    button.Activated:Connect(function()
        preference=mode
        plugin:SetSetting("DevFlowAppearance",mode)
        applyMode(palettes[mode])
    end)
    modes[mode]=button
    button.Parent=selector
end
paintModes()
local function systemMode(mode)
    -- An unavailable OS preference must not freeze a previously detected theme.
    if not palettes[mode] then mode="" end
    if lastSystem~=mode then
        lastSystem=mode
        plugin:SetSetting("DevFlowSystemAppearance",mode)
    end
    if not palettes[preference] then applyMode(palettes[mode] or palettes[studioMode()]) end
end
local themeChanged=studioSettings.ThemeChanged:Connect(function()
    if not palettes[preference] and not palettes[lastSystem] then applyMode(palettes[studioMode()]) end
end)
local footerResized=keyboardHelp:GetPropertyChangedSignal("AbsoluteSize"):Connect(function()
    shortcuts(canGoBack)
end)
local function setFocused(choice, active, keyboard)
    local focused=active and (keyboard or choice.option~=nil or choice.quiet)
    choice.outline.Enabled=focused
    choice.outline.Color=if focused then colors.focus else colors.rule
    choice.outline.Thickness=if focused then 2 else 1
    choice.keyboard=keyboard
    if choice.option then return end
    local filled=active and not choice.quiet
    choice.item.BackgroundColor3 = if filled then (if choice.hovered then colors.highlight else colors.primary)
        elseif choice.hovered then colors.hover else choice.background
    choice.item.TextColor3 = if filled then colors.ink else choice.foreground
    if choice.arrow then choice.arrow.TextColor3=if filled then colors.ink else colors.muted end
end

local function focus(index, reveal)
    if choices[current] then setFocused(choices[current],false) end
    current = index
    local choice = choices[index]
    setFocused(choice,true,reveal)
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
    if nameInput and nameInput:IsFocused() then
        handled[input] = now
        return
    end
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

-- Consecutive navigation links share one surface. Wrapped labels expand the list.
local navigation
local function navigationParent()
    if not navigation then
        navigation=Instance.new("Frame")
        navigation.Name,navigation.LayoutOrder="Navigation",order
        navigation.BackgroundColor3,navigation.BorderSizePixel=colors.surface,0
        navigation.Size,navigation.AutomaticSize=UDim2.new(1,-40,0,0),Enum.AutomaticSize.Y
        round(navigation,12)
        local list=Instance.new("UIListLayout")
        list.HorizontalAlignment,list.SortOrder=Enum.HorizontalAlignment.Center,Enum.SortOrder.LayoutOrder
        list.Parent=navigation
        navigation.Parent=panel
    else
        local divider=Instance.new("Frame")
        divider.Name,divider.LayoutOrder="Divider",order
        divider.BackgroundColor3,divider.BorderSizePixel=colors.rule,0
        divider.Size,divider.Parent=UDim2.new(1,-28,0,1),navigation
        order+=1
    end
    return navigation
end

local function row(label, action, primary, isPrompt, option, utility)
    order += 1
    if not utility then navigation=nil end
    local parent=if utility then navigationParent() else panel
    local item = Instance.new(if action then "TextButton" elseif isPrompt then "TextBox" else "TextLabel")
    item.LayoutOrder = order
    item.Name = if action then "Action"..order elseif isPrompt then "AgentPrompt" else "Body"..order
    item.Size = UDim2.new(1,-40,0,if primary and action then 48 elseif action then 42 else 19)
    item.BorderSizePixel = 0
    item.AutomaticSize = Enum.AutomaticSize.Y
    item.TextWrapped = true
    item.Text = label
    item.Font = if primary then Enum.Font.GothamBold elseif action then Enum.Font.GothamMedium else Enum.Font.Gotham
    item.TextSize = if action then 15 else 14
    item.TextColor3 = if action then colors.text else colors.muted
    item.BackgroundColor3 = colors.surface
    if action then
        local quiet = label=="Close" or label=="Cancel" or label:sub(1,4)=="Back" or label=="Remind me next time"
            or label=="Tutup" or label=="Batal" or label:sub(1,7)=="Kembali" or label=="Ingatkan nanti"
        if quiet then item.BackgroundColor3, item.TextColor3 = colors.canvas,colors.muted end
        local padding=inset(item,14,9)
        if not primary and not option and not quiet then item.TextXAlignment=Enum.TextXAlignment.Left end
        local arrow
        if utility then
            item.Size=UDim2.new(1,0,0,47)
            item.BackgroundColor3,item.TextXAlignment,item.TextSize=colors.surface,Enum.TextXAlignment.Left,14
            padding.PaddingRight=UDim.new(0,32)
            arrow=Instance.new("TextLabel")
            arrow.Name,arrow.Text,arrow.BackgroundTransparency="Disclosure","›",1
            arrow.TextColor3,arrow.Font,arrow.TextSize=colors.muted,Enum.Font.GothamMedium,22
            arrow.Size,arrow.Position=UDim2.new(0,14,0,24),UDim2.new(1,4,0.5,-12)
            arrow.Parent=item
        end
        round(item,9)
        local outline=border(item,colors.rule)
        outline.Enabled=false
        local index = #choices + 1
        local choice = {item=item,action=action,outline=outline,arrow=arrow,quiet=quiet,
            background=item.BackgroundColor3,foreground=item.TextColor3,option=option}
        choices[index] = choice
        if not option then
            item.AutoButtonColor=false
            local function hover(over)
                if choices[index]~=choice then return end
                choice.hovered=over
                setFocused(choice,current==index,choice.keyboard)
            end
            item.MouseEnter:Connect(function() hover(true) end)
            item.MouseLeave:Connect(function() hover(false) end)
        end
        if index == 1 then focus(index,false) end
        if restoreLabel == (option or label) then
            restoreLabel = nil
            focus(index,false)
            task.defer(function()
                if choices[index] and choices[index].item == item and current == index then focus(index,true) end
            end)
        end
        item.Activated:Connect(function()
            if choices[index]~=choice or not widget.Enabled then return end
            focus(index,false)
            action()
        end)
    else
        item.BackgroundTransparency = 1
        item.TextXAlignment = Enum.TextXAlignment.Left
    end
    item.InputBegan:Connect(navigate)
    item.Parent = parent
    return item
end

local function section(text)
    local label = row(text)
    label.Name = "Section"..order
    label.TextColor3, label.Font, label.TextSize = colors.muted,Enum.Font.GothamBold,15
    inset(label,0,2).PaddingTop=UDim.new(0,12)
    return label
end

local placeLabel, placePrefix
local function placeSection(prefix)
    placePrefix = prefix
    placeLabel = section(prefix .. projectName.Text)
end

local function note(text, tint)
    local item = row(text)
    item.Name = "Notice"..order
    item.BackgroundTransparency, item.BackgroundColor3 = 0, if tint==colors.warning then colors.caution elseif tint==colors.mint then colors.hover else colors.field
    item.TextColor3, item.TextSize = tint or colors.text,14
    round(item,9)
    inset(item,14,12)
    return item
end

local function readings(name,first,second)
    local ids=note("")
    ids.Name,ids.Size=name,UDim2.new(1,-40,0,72)
    ids.AutomaticSize=Enum.AutomaticSize.None
    for i,entry in {first,second} do
        local key=Instance.new("TextLabel")
        key.Name,key.Text,key.BackgroundTransparency=entry[1],entry[1],1
        key.TextXAlignment,key.TextColor3=Enum.TextXAlignment.Left,colors.muted
        key.Font,key.TextSize=Enum.Font.GothamMedium,13
        key.Position,key.Size=UDim2.new(0,0,0.5*(i-1),0),UDim2.new(0,96,0.5,0)
        key.Parent=ids
        local value=Instance.new("TextLabel")
        value.Name,value.Text,value.BackgroundTransparency="Value",entry[2],1
        value.TextXAlignment,value.TextColor3=Enum.TextXAlignment.Right,colors.text
        value.Font,value.TextSize=Enum.Font.Code,15
        value.Position,value.Size=UDim2.new(0,96,0.5*(i-1),0),UDim2.new(1,-96,0.5,0)
        value.TextWrapped=true
        value.Parent=ids
    end
end

local function identity()
    readings("PlaceIdentity",{"Experience",string.format("%.0f",game.GameId)},{"Place",string.format("%.0f",game.PlaceId)})
end

-- Device pairing for managed updates, place selection and collaboration.
local clipboardKey = ""
local http = game:GetService("HttpService")
local companionPort, companionLease = 48763, nil
local function sessionMatches(user)
    return companionLease and companionLease.user==user and companionLease.universe==game.GameId
        and companionLease.place==game.PlaceId
end

local function connected(user)
    return user>0 and #clipboardKey==64 and sessionMatches(user)
end

local function activationRequired()
    return #clipboardKey==64 and RunService:IsEdit() and not connected(Studio:GetUserId())
end

local function updateStatus(checking)
    local active=connected(Studio:GetUserId())
    companionStatus.Text=if checking then tr("Companion: Checking…","Pendamping: Memeriksa…")
        elseif active then tr("Companion: Active","Pendamping: Aktif")
        else tr("Companion: Inactive","Pendamping: Nonaktif")
    companionStatus.TextColor3=if checking then colors.checking elseif active then colors.mint else colors.error
end
local copySequence = 0
local function clipboardRequest(port,body)
    local response = http:RequestAsync({
        Url="http://localhost:"..tostring(port).."/v1/copy",Method="POST",
        Headers={["Content-Type"]="text/plain",["X-DevFlow-Key"]=clipboardKey:sub(1,32),
            ["X-DevFlow-Time"]=tostring(os.time())},
        Body=body,
    })
    assert(response.Success and response.StatusCode==200)
    local result=http:JSONDecode(response.Body)
    assert(type(result)=="table" and result.proof==clipboardKey:sub(33))
    return result
end

local function smartCopyEnabled(user)
    return connected(user) and not companionLease.manualCopy
end

local function prepareCopy(port,valid)
    local ok,result = pcall(clipboardRequest,port,"prepare")
    if not ok or type(result.ticket)~="string" or #result.ticket~=32
        or not result.ticket:match("^[a-f0-9]+$") or not valid() then return nil end
    return port,result.ticket
end

local function copyPrompt(text,user,valid)
    if not smartCopyEnabled(user) then return false end
    local port,ticket=prepareCopy(companionPort,valid)
    if not port then return false end
    -- Never retry a clipboard write.
    return clipboardRequest(port,ticket.." "..text).copied==true
end

local function selectableText(text,label,validate,compact,autoCopy)
    local box = row(text,nil,nil,true)
    box.ClearTextOnFocus = false
    box.TextEditable = false
    box.MultiLine = false
    box.TextColor3, box.TextSize,box.Font = colors.text,15,Enum.Font.Code
    box.BackgroundColor3, box.BackgroundTransparency = colors.surface,0
    border(box,colors.rule)
    round(box,8)
    inset(box,12,if compact then 6 else 10)
    local index = #choices + 1
    local function selectAll()
        if promptBox ~= box or not widget.Enabled then return end
        focus(index,false)
        box.CursorPosition = 1
        box.SelectionStart = #text + 1
    end
    box.Focused:Connect(function()
        if box.Parent~=panel or not widget.Enabled then return end
        if validate and not validate() then return end
        if promptBox and promptBox~=box and promptBox:IsFocused() then promptBox:ReleaseFocus() end
        promptBox=box
        task.defer(selectAll)
    end)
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
    local button,hint,lastRequest
    local function showMode()
        if smartCopyEnabled(Studio:GetUserId()) then
            hint.Text=tr("Smart Clipboard is on. Click Copy to copy this prompt.",
                "Smart Clipboard aktif. Klik Salin untuk menyalin prompt ini.")
            hint.TextColor3=colors.muted
        else
            hint.Text=tr("Manual copy: select the prompt and press Ctrl+C or ⌘C.",
                "Salin manual: pilih prompt lalu tekan Ctrl+C atau ⌘C.")
            hint.TextColor3=colors.warning
        end
    end
    local function selectPrompt()
        if box.Parent~=panel or not widget.Enabled then return end
        if validate and not validate() then return end
        box:CaptureFocus()
        task.defer(selectAll)
        if not autoCopy then return end
        copySequence+=1
        local request=copySequence
        lastRequest=request
        local user,universe,place=Studio:GetUserId(),game.GameId,game.PlaceId
        local function valid()
            return request==copySequence and widget.Enabled and box.Parent==panel
                and RunService:IsEdit() and Studio:GetUserId()==user
                and game.GameId==universe and game.PlaceId==place and (not validate or validate())
        end
        button.Text=tr("Copying…","Menyalin…")
        hint.Text,hint.TextColor3=tr("Copying to clipboard…","Menyalin ke papan klip…"),colors.muted
        local ok,copied=pcall(copyPrompt,text,user,valid)
        if button.Parent~=panel or request~=lastRequest then return end
        if request~=copySequence then
            button.Text=label
            return showMode()
        end
        if ok and copied then
            button.Text=tr("Copied!","Tersalin!")
            hint.Text=tr("Prompt copied to the clipboard.","Prompt tersalin ke papan klip.")
            hint.TextColor3=colors.mint
        else
            button.Text=tr("Press Ctrl+C or ⌘C","Tekan Ctrl+C atau ⌘C")
            hint.Text=if smartCopyEnabled(user) then tr("Automatic copy failed. Press Ctrl+C or ⌘C.",
                "Salin otomatis gagal. Tekan Ctrl+C atau ⌘C.")
                else tr("Manual copy is on. Press Ctrl+C or ⌘C.","Salin manual aktif. Tekan Ctrl+C atau ⌘C.")
            hint.TextColor3=colors.warning
        end
        task.delay(3,function()
            if button.Parent==panel and request==lastRequest then
                button.Text=label
                showMode()
            end
        end)
    end
    if autoCopy then
        hint=row("")
        hint.Name,hint.TextSize,hint.TextXAlignment="CopyStatus",13,Enum.TextXAlignment.Center
        showMode()
    end
    button=row(label,selectPrompt,true)
end

local function agentPrompt(text,name,validate)
    section(name or tr("Prompt for your AI agent","Prompt untuk agen AI"))
    if indonesian then text ..= " Jawab dalam bahasa Indonesia." end
    selectableText(text,tr("Copy","Salin"),validate,name~=nil,true)
end

local pendingCreation, localSetupUser, refresh
local function close()
    pendingCreation,localSetupUser = nil,nil
    widget.Enabled = false
end

local function dismissButton(label)
    if not activationRequired() then
        row(label,close)
    elseif (game.GameId==0)==(game.PlaceId==0) then
        row(tr("Return to companion setup","Kembali ke penyiapan pendamping"),function()
            refresh(true)
        end)
    end
end

-- A broken cable between the two local endpoints, sized to the dock.
local function connectionStrip()
    local strip=Instance.new("Frame")
    order+=1
    strip.Name,strip.LayoutOrder="ConnectionStrip",order
    strip.BackgroundTransparency,strip.Size=1,UDim2.new(1,-40,0,62)
    strip.Parent=panel
    local function piece(name,x,dx,y,w,dw,h,color)
        local part=Instance.new("Frame")
        part.Name,part.BorderSizePixel,part.BackgroundColor3=name,0,color
        part.Position,part.Size=UDim2.new(x,dx,0,y),UDim2.new(w,dw,0,h)
        round(part,2)
        part.Parent=strip
    end
    for i,name in {"Studio","DevFlow"} do
        local left=i==1
        local label=Instance.new("TextLabel")
        label.Name,label.Text,label.BackgroundTransparency=name,name,1
        label.Font,label.TextSize,label.TextColor3=Enum.Font.GothamMedium,14,colors.muted
        label.TextXAlignment=if left then Enum.TextXAlignment.Left else Enum.TextXAlignment.Right
        label.Size=UDim2.new(0,68,0,22)
        label.Position=if left then UDim2.new(0,0,0,24) else UDim2.new(1,-68,0,24)
        label.Parent=strip
    end
    piece("Lead",0,58,34,0.5,-81,2,colors.rule)
    piece("Plug",0.5,-23,28,0,12,14,colors.accent)
    piece("Pin",0.5,-12,30,0,6,2,colors.accent)
    piece("Pin",0.5,-12,38,0,6,2,colors.accent)
    piece("Socket",0.5,9,28,0,14,14,colors.muted)
    piece("Lead",0.5,23,34,0.5,-96,2,colors.rule)
end

local function activationHint()
    return tr("The companion runs outside Studio. Start it manually or set up the optional launcher, then enable it here.",
        "Pendamping berjalan di luar Studio. Jalankan secara manual atau siapkan peluncur opsional, lalu aktifkan di sini.")
end

local function helperCommands(options)
    note("macOS\npython3 automation/clipboard.py"..options.."\nWindows\npy -3 automation\\clipboard.py"..options)
    row(tr("If py -3 fails, use Python 3.9+ instead:",
        "Jika py -3 gagal, gunakan Python 3.9+ sebagai gantinya:"))
    note("python automation\\clipboard.py"..options)
end

local function page(heading, back, group, step, onboarding)
    paintModes()
    updateStatus()
    goBack = back or close
    choices, current, promptBox, nameInput = {}, 0, nil, nil
    for _,item in panel:GetChildren() do
        if item ~= layout then item:Destroy() end
    end
    order = 0
    panel.CanvasPosition = Vector2.zero
    placeLabel = nil
    shortcuts(not onboarding and goBack~=close)
    if group=="LOCAL PLACE" then group=tr(group,"PLACE LOKAL") end
    if group=="PROJECT SETUP" then group=tr(group,"PENYIAPAN PROYEK") end
    if onboarding then
        connectionStrip()
    else
        local context = row(group or "DEVFLOW")
        context.Name, context.TextColor3, context.Font, context.TextSize = "Context",colors.accent,Enum.Font.Code,14
        inset(context,0,1).PaddingTop=UDim.new(0,17)
    end
    if step then
        local track = Instance.new("Frame")
        track.Name, track.LayoutOrder = "Progress",2
        track.Size,track.BackgroundTransparency = UDim2.new(1,-40,0,36),1
        for i,label in {"Place",tr("Role","Peran"),tr("Review","Tinjau")} do
            local segment = Instance.new("TextLabel")
            segment.Position,segment.Size = UDim2.new((i-1)/3,0,0,0),UDim2.new(1/3,-3,0,30)
            segment.Text,segment.Font,segment.TextSize=i.."  "..label,Enum.Font.GothamMedium,13
            segment.BackgroundColor3=if i==step then colors.primary elseif i<step then colors.hover else colors.field
            segment.TextColor3,segment.BorderSizePixel=if i==step then colors.ink else colors.muted,0
            round(segment,6)
            segment.Parent = track
        end
        track.Parent = panel
        order += 1
    end
    local title = row(heading)
    title.Name,title.Font,title.TextSize,title.TextColor3 = "Heading",Enum.Font.GothamBold,26,colors.text
    inset(title,0,0).PaddingBottom=UDim.new(0,7)
    if not onboarding and activationRequired() then
        note(activationHint(),colors.warning)
    end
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
local function utilityRow(label,action)
    return row(label,action,false,false,nil,true)
end
local function languageEntry(home,valid)
    utilityRow(tr("Bahasa Indonesia","English"),function()
        if not valid() then return end
        indonesian = not indonesian
        plugin:SetSetting("DevFlowLanguage",if indonesian then "id" else "en")
        home()
    end)
end

local function key()
    return string.format("SkillRobloxDevFlowV2_%.0f_%.0f_%.0f",game.GameId,game.PlaceId,Studio:GetUserId())
end

-- Tool releases are independent of this place's version and release history.
local toolVersion = "2.18.1"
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
end
local function updateLabel()
    if installedVersion then return "Restart to use v"..installedVersion end
    return if notify() then "Update available  ·  v"..latest.version else "DevFlow updates"
end

local function updates(back,failed,startup)
    local function home() updates(back,false,startup) end
    local function screen(title,previous)
        page(title,previous,"DEVFLOW UPDATES")
    end
    local release = latest
    local manualPlaces=connected(Studio:GetUserId()) and companionPort==48763
    local downloadId = release and release.version..":"..release.digest
    local downloaded = #clipboardKey==64 and release and plugin:GetSetting("DevFlowDownloaded")==downloadId
    local function later()
        plugin:SetSetting("DevFlowReminder",{version=release.version,untilTime=os.time()+86400})
        back()
    end
    local function check()
        if checking then return end
        checking = true
        screen("Checking for updates…",back)
        row("Looking for the latest stable release. You can keep working.")
        local marker = row("Back",back)
        local ok,result = pcall(checkStable)
        checking = false
        if ok then latest = result end
        if marker.Parent and widget.Enabled then updates(back,not ok,startup)
        elseif waitingForCheck then waitingForCheck(ok) end
    end
    local function updatePrompt()
        agentPrompt(tr(
            "Load skill-roblox-devflow. Read references/update-and-validate.md first. Download and verify the latest stable release from https://github.com/JuandiSyahputro/skill-roblox-devflow. Preview the update and ask before installing. Offer Windows validation afterward. Do not change my game.",
            "Muat skill-roblox-devflow. Baca references/update-and-validate.md dahulu. Unduh dan verifikasi rilis stabil terbaru dari https://github.com/JuandiSyahputro/skill-roblox-devflow. Tampilkan pratinjau dan minta izin sebelum menginstal. Tawarkan validasi Windows setelahnya. Jangan ubah game saya."))
        row("Back",home)
    end
    local function help()
        if #clipboardKey==64 then
            screen("Couldn’t verify the update",home)
            row("Check the companion terminal and installed version before trying again. If the ZIP is missing or changed, check for updates and download it again.")
        else
            screen("Update the standalone plugin",home)
            row("Replace your standalone plugin with the verified .rbxmx from GitHub. Keep only one copy active.")
        end
        updatePrompt()
    end
    local function requestUpdate(scope)
        local response = http:RequestAsync({
            Url="http://localhost:48763/v1/update",Method="POST",
            Body=release.version.." "..release.digest.." "..scope,
            Headers={["Content-Type"]="text/plain",["X-DevFlow-Key"]=clipboardKey:sub(1,32),
                ["X-DevFlow-Time"]=tostring(os.time())},
        })
        assert(response.Success and response.StatusCode==200)
        return response.Body
    end
    local ready
    local function download()
        if installing or checking then return end
        local name="skill-roblox-devflow-"..release.version..".zip"
        if #clipboardKey==64 and not manualPlaces then
            installing=true
            screen(tr("Downloading…","Mengunduh…"),home)
            local marker=note(name)
            local ok,body=pcall(requestUpdate,"download")
            installing=false
            if ok and body=="downloaded:"..release.version..":"..clipboardKey:sub(33) then
                plugin:SetSetting("DevFlowDownloaded",downloadId)
                downloaded=true
                if marker.Parent and widget.Enabled then ready() end
                return
            end
            if not marker.Parent or not widget.Enabled then return end
            screen(tr("Download not verified","Unduhan belum terverifikasi"),home)
            row(tr("Check Downloads first. For one-click downloads, run the update companion from the installed skill folder.",
                "Periksa folder Downloads dahulu. Untuk unduhan sekali klik, jalankan companion pembaruan dari folder skill terpasang."))
            helperCommands("")
        else
            screen(tr("Download from GitHub","Unduh dari GitHub"),home)
            if manualPlaces then
                note(tr("The manual places companion uses the update port. Download in your browser or ask your agent to update.",
                    "Pendamping place manual memakai port pembaruan. Unduh di browser atau minta agen Anda memperbarui."),colors.warning)
            end
        end
        row(tr("Copy this link and paste it into your browser.","Salin tautan ini dan tempel di browser."))
        selectableText("https://github.com/JuandiSyahputro/skill-roblox-devflow/releases/download/v"..release.version.."/"..name,
            tr("Select download link","Pilih tautan unduhan"))
        row("SHA-256: "..release.digest)
        row(tr("Back","Kembali"),home)
    end
    local include = true
    local function install()
        if not downloaded or installing or installedVersion or checking then return end
        installing = true
        screen("Updating DevFlow…",back)
        local marker = note(tr("Verifying and extracting the downloaded ZIP…","Memeriksa dan mengekstrak ZIP yang sudah diunduh…"))
        row("The companion backs up changed files and verifies the installation. Keep its terminal open.")
        row("Continue working",back)
        local ok,count = pcall(function()
            local body=requestUpdate(if include then "install-all" else "install-global")
            local version,total,proof = body:match("^updated:([%d%.]+):(%d+):(%x+)$")
            assert(version==release.version and proof==clipboardKey:sub(33))
            return total
        end)
        installing = false
        downloaded=false
        plugin:SetSetting("DevFlowDownloaded",false)
        if ok then installedVersion = release.version end
        if updateButton and updateButton.Parent then updateButton.Text = updateLabel() end
        if not marker.Parent or not widget.Enabled then return end
        if not ok then return help() end
        screen(tr("Update verified","Pembaruan terverifikasi"),back)
        note("Installed v"..installedVersion.."   ·   Workspaces checked: "..count,colors.mint)
        row(tr("Save your work and restart Roblox Studio to use the new version. Restart the companion and your AI agent if running.",
            "Simpan pekerjaan Anda dan mulai ulang Roblox Studio untuk memakai versi baru. Mulai ulang companion dan agen AI jika sedang berjalan."))
        section(tr("Restart Studio","Mulai ulang Studio"))
        row(tr("Continue for now","Lanjutkan sementara"),back,true)
    end
    ready = function()
        screen(tr("Download verified","Unduhan terverifikasi"),if startup then later else home)
        note("Downloads/skill-roblox-devflow-"..release.version..".zip",colors.mint)
        row(tr("Install v"..release.version.." from this ZIP? The companion will verify it again and back up changed files.",
            "Instal v"..release.version.." dari ZIP ini? Companion akan memeriksa ulang ZIP dan mencadangkan berkas yang berubah."))
        note(if include then tr("Includes managed workspaces in the default folder.","Termasuk workspace terkelola di folder default.")
            else tr("Tools only. Workspaces stay unchanged.","Hanya alat. Workspace tidak diubah."))
        if manualPlaces then
            note(tr("The manual places companion uses the update port. Ask your agent to install the verified update.",
                "Pendamping place manual memakai port pembaruan. Minta agen memasang pembaruan terverifikasi."),colors.warning)
            row(tr("Ask my agent to update","Minta agen memperbarui"),function()
                screen(tr("Update with your agent","Perbarui dengan agen"),home)
                updatePrompt()
            end,true)
        else
            row(tr("Install Now","Instal Sekarang"),install,true)
        end
        row(tr("Later","Nanti"),if startup then later else home)
        row(if include then tr("Exclude workspaces","Kecualikan workspace") else tr("Include workspaces","Sertakan workspace"),
            function() include = not include ready() end)
    end
    if installing or checking then
        screen(if installing then "Update in progress" else "Checking GitHub…",back)
        local marker = row("You can keep working while you wait.")
        if checking then
            waitingForCheck = function(ok)
                waitingForCheck = nil
                if marker.Parent and widget.Enabled then updates(back,not ok,startup) end
            end
        end
    elseif installedVersion then
        screen(tr("Restart Studio","Mulai ulang Studio"),back)
        row("Restart Studio and your agent to use v"..installedVersion..". Restart the companion only if you use it.")
    elseif failed then
        screen("Couldn’t check for updates",back)
        row("Check your connection and allow api.github.com in Studio’s Plugin Management. You can keep using v"..toolVersion..".")
        row("Try again",check,true)
    elseif release and release.available then
        if downloaded and startup then return ready() end
        screen(tr("Update available","Pembaruan tersedia"),if startup then later else back)
        readings("VersionComparison",{tr("Installed","Terpasang"),"v"..toolVersion},{tr("Latest","Terbaru"),"v"..release.version})
        if downloaded then
            row(tr("Review downloaded ZIP","Tinjau ZIP yang diunduh"),ready,true)
        else
            row(if #clipboardKey==64 and not manualPlaces then tr("Download Now","Unduh Sekarang") else tr("Download from GitHub","Unduh dari GitHub"),download,true)
        end
        section(tr("What’s new","Yang baru"))
        local summary = release.notes:match("^[^\n]+") or "No release notes provided."
        local limit = utf8.offset(summary,141)
        row(if limit then summary:sub(1,limit-1).."…" else summary)
        if #clipboardKey==64 then
            utilityRow("Ask my agent to update",function()
                screen("Update with your agent",home)
                row("Copy this prompt into your agent to review the update before installing.")
                updatePrompt()
            end)
        else
            row("Update now",help,true)
        end
        utilityRow(tr("View changelog","Lihat riwayat perubahan"),function()
            screen("What’s new in v"..release.version,home)
            row(if release.notes=="" then "No release notes provided." else release.notes)
            row("Back",home)
        end)
        if startup then
            row(tr("Remind me later","Ingatkan nanti"),later)
            row(tr("Reminders pause for 24 hours for this version.","Pengingat versi ini ditunda 24 jam."))
            return
        end
    else
        screen(if release then "You’re up to date" else "DevFlow updates",back)
        readings("InstalledVersion",{tr("Installed","Terpasang"),"v"..toolVersion},{tr("Channel","Kanal"),tr("Stable","Stabil")})
        row("Check GitHub for a new version of the plugin and AI skill. Downloads start only after you confirm.")
    end
    if not installing and not checking and not installedVersion then
        section(tr("Update checks","Pemeriksaan pembaruan"))
        if not failed then row("Check now",check,true) end
        row(if autoEnabled() then "Daily checks: On" else "Daily checks: Off",function()
            plugin:SetSetting("DevFlowManualUpdates",autoEnabled())
            home()
        end)
    end
    row("Back",back)
end

local function startupUpdate(resume)
    local lease=companionLease
    if lease.checked or not autoEnabled() or installedVersion then return false end
    lease.checked=true
    local function current()
        return widget.Enabled and RunService:IsEdit() and lease==companionLease and sessionMatches(Studio:GetUserId())
    end
    local last=tonumber(plugin:GetSetting("DevFlowChecked")) or 0
    local recent=last<=os.time() and os.time()-last<86400
    local cached=if recent then plugin:GetSetting("DevFlowStable") else nil
    if recent and not cached then return false end
    local marker
    if not recent then
        if checking then return false end
        checking=true
        page(tr("Checking for updates…","Memeriksa pembaruan…"),resume,"DEVFLOW")
        marker=row(tr("Continue working","Lanjut bekerja"),resume)
    end
    local ok,result=pcall(checkStable,cached)
    if marker then
        checking=false
        if not ok then
            plugin:SetSetting("DevFlowChecked",os.time())
            plugin:SetSetting("DevFlowStable",false)
        end
    end
    if ok then latest=result end
    if waitingForCheck then waitingForCheck(ok) end
    if not current() or (marker and not marker.Parent) then
        if updateButton and updateButton.Parent then updateButton.Text=updateLabel() end
        return true
    end
    if not ok or not notify() then return false end
    local reminder=plugin:GetSetting("DevFlowReminder")
    if type(reminder)=="table" and reminder.version==latest.version and type(reminder.untilTime)=="number"
        and reminder.untilTime>os.time() and reminder.untilTime<=os.time()+86400 then return false end
    updates(function() if current() then resume() end end,false,true)
    return true
end

local function updateEntry(home)
    local label = updateLabel()
    updateButton = utilityRow(label,function() updates(function() returning(updateLabel(),home)() end) end)
end

local function releaseManager(root, stillCurrent, back)
    if not stillCurrent() then return end
    local environment = root:GetAttribute("Environment")
    local version = root:GetAttribute("CurrentVersion")
    local target = ({ALPHA="BETA", BETA="PRODUCTION"})[environment]
    local function refresh() releaseManager(root,stillCurrent,back) end
    local backLabel = tr("Back","Kembali")
    page("Release Manager",back,tr("PROJECT TOOLS","ALAT PROYEK"))
    readings("ReleaseSummary",{tr("Environment","Lingkungan"),environment},{tr("Version","Versi"),"v"..version})
    if target then
        local compare = tr("Compare ","Bandingkan ")..environment.." → "..target
        row(tr("Compare first. Nothing moves without approval.","Bandingkan dahulu. Transfer perlu persetujuan."))
        row(compare,function()
            if not stillCurrent() then return end
            local previous = returning(compare,refresh)
            page(tr("Preview promotion","Pratinjau promosi"),previous,"RELEASE MANAGER")
            readings("Promotion",{tr("From","Dari"),environment.." v"..version},{tr("To","Ke"),target})
            row(tr("Open both places for a read-only comparison. No backup is needed for this preview.",
                "Buka kedua place untuk perbandingan hanya baca. Pratinjau ini tidak memerlukan cadangan."))
            section(tr("If you proceed","Jika dilanjutkan"))
            row(tr("Verify a full destination backup → approve the transfer → review any script commits separately → verify one save.",
                "Verifikasi cadangan lengkap tujuan → setujui transfer → tinjau commit skrip secara terpisah → verifikasi satu penyimpanan."))
            if target=="PRODUCTION" then
                note(tr("Production commits and saves are manual.","Commit dan penyimpanan PRODUCTION dilakukan manual."),colors.warning)
            end
            agentPrompt(string.format(tr(
                "Load skill-roblox-devflow. Preview %s to %s promotion from universe %.0f, place %.0f, v%s. Verify both Edit sessions and compare checkpoints, pending changes and contributors. Show the title, description and backup plan. Do not write, save or publish.",
                "Muat skill-roblox-devflow. Tinjau promosi %s ke %s dari universe %.0f, place %.0f, v%s. Verifikasi kedua sesi Edit, bandingkan checkpoint, perubahan tertunda dan kontributor. Tampilkan judul, deskripsi dan rencana pencadangan. Jangan mengubah, menyimpan atau menerbitkan apa pun."),environment,target,game.GameId,game.PlaceId,version))
            row(backLabel,previous)
        end,true)
    end
    local previewLabel = tr("Preview release notes","Pratinjau catatan rilis")
    utilityRow(previewLabel,function()
        if not stillCurrent() then return end
        local previous = returning(previewLabel,refresh)
        page(previewLabel,previous,"RELEASE MANAGER")
        row(tr("Ask your agent for a title and description. This preview won’t save or publish anything.",
            "Minta judul dan deskripsi dari agen. Pratinjau tidak menyimpan atau menerbitkan perubahan."))
        agentPrompt(string.format(tr(
            "Load skill-roblox-devflow. Generate a version title and description from all recorded %s changes for universe %.0f, place %.0f. Flag gaps. Preview only; do not save.",
            "Muat skill-roblox-devflow. Buat judul dan deskripsi versi dari semua perubahan %s yang tercatat untuk universe %.0f, place %.0f. Tandai riwayat yang hilang. Hanya pratinjau, jangan simpan."),environment,game.GameId,game.PlaceId))
        row(backLabel,previous)
    end)
    local rollback = tr("Rollback guidance","Panduan pemulihan")
    utilityRow(rollback,function()
        local previous = returning(rollback,refresh)
        page(tr("Before restoring a save","Sebelum memulihkan versi"),previous,"RELEASE MANAGER")
        section(tr("1. Pause team edits","1. Hentikan penyuntingan sementara"))
        row(tr("Check pending drafts, the destination IDs and the backup checksum.","Periksa draf tertunda, ID tujuan dan checksum cadangan."))
        section(tr("2. Compare a local copy","2. Bandingkan salinan lokal"))
        row(tr("In Window → Version History, open a local copy of the last good save. Check for newer work you need to keep.",
            "Di Window → Version History, buka salinan lokal versi terakhir yang baik. Periksa perubahan baru yang harus dipertahankan."))
        section(tr("3. Get approval to restore","3. Minta persetujuan pemulihan"))
        row(tr("After restoring, check DevFlow history and workspace snapshots again.","Setelah pemulihan, periksa kembali riwayat DevFlow dan snapshot workspace."))
        row(backLabel,previous)
    end)
    section(tr("Recorded releases","Riwayat rilis"))
    local versions = root.Versions:GetChildren()
    table.sort(versions,function(a,b)
        local function keyFor(name)
            return (name:gsub("%d+",function(n) return string.rep("0",math.max(0,8-#n))..n end))
        end
        return keyFor(a.Name)>keyFor(b.Name)
    end)
    if #versions==0 then note(tr("No recorded releases yet.","Belum ada rilis tercatat.")) end
    for _,entry in versions do
        if entry:IsA("StringValue") then
            utilityRow(entry:GetAttribute("Title") or entry.Name,function()
                if not stillCurrent() or entry.Parent~=root.Versions then return end
                local previous = returning(entry:GetAttribute("Title") or entry.Name,refresh)
                page(entry:GetAttribute("Title") or entry.Name,previous,tr("RELEASE DETAILS","DETAIL RILIS"))
                local notes = entry:FindFirstChild("ReleaseNotes")
                row(if notes and notes:IsA("StringValue") then notes.Value else entry.Value)
                if entry:GetAttribute("SourceDigest") then
                    row(string.format(tr("Source: %.0f / %.0f\nVerify the save in Version History.","Sumber: %.0f / %.0f\nPeriksa hasil penyimpanan di Version History."),entry:GetAttribute("SourceUniverseId"),entry:GetAttribute("SourcePlaceId")))
                end
                row(backLabel,previous)
            end)
        end
    end
    row(tr("Back to overview","Kembali ke ringkasan"),back)
end

local function syncSettings(operation,expected,message)
    if #clipboardKey~=64 then return end
    local account,uid,pid=Studio:GetUserId(),game.GameId,game.PlaceId
    local marker = http:GenerateGUID(false):gsub("-",""):lower()
    -- The companion verifies this one-use strip in the existing widget.
    -- Keep it outside the scrolling layout and clear it on navigation.
    local strip = Instance.new("Frame")
    strip.Name,strip.BackgroundTransparency="SyncIndicator",1
    strip.Position,strip.Size=UDim2.new(0,20,0,40),UDim2.new(0,256,0,4)
    strip.ZIndex=5
    for i=1,#marker do
        local segment=Instance.new("Frame")
        segment.BorderSizePixel,segment.ZIndex=0,6
        segment.Position,segment.Size=UDim2.new(0,(i-1)*8,0,0),UDim2.new(0,7,0,4)
        segment.BackgroundColor3=Color3.fromRGB(56,120+7*tonumber(marker:sub(i,i),16),168)
        segment.Parent=strip
    end
    strip.Parent=widget
    local label=message.Text
    local function animate(step)
        if not strip.Parent then return end
        if message.Parent~=panel or not widget.Enabled then
            strip:Destroy()
            return
        end
        message.Text=label..string.rep(".",step)
        task.delay(0.3,animate,step%3+1)
    end
    animate(1)
    local ok,data = pcall(function()
        if not widget.Enabled or message.Parent~=panel or not RunService:IsEdit()
            or account~=Studio:GetUserId() or uid~=game.GameId or pid~=game.PlaceId then return end
        local response=http:RequestAsync({
            Url="http://localhost:48763/v1/collaboration",Method="POST",
            Headers={["Content-Type"]="text/plain",["X-DevFlow-Key"]=clipboardKey:sub(1,32),
                ["X-DevFlow-Time"]=tostring(os.time())},
            Body=string.format("%.0f %.0f %.0f %s %s %s",account,uid,pid,marker,operation,expected),
        })
        assert(response.Success and response.StatusCode==200)
        local result=http:JSONDecode(response.Body)
        assert(result.proof==clipboardKey:sub(33) and type(result.team)=="boolean" and type(result.drafts)=="boolean")
        return result
    end)
    strip:Destroy()
    if ok then return data end
end

local function switchPair(name,state,change)
    local label=if state then tr("On","Aktif") else tr("Off","Nonaktif")
    section(name.."  ·  "..label)
    local bar = Instance.new("Frame")
    order += 1
    bar.Name,bar.LayoutOrder = name,order
    bar.Size,bar.BackgroundColor3,bar.BorderSizePixel = UDim2.new(1,-40,0,48),colors.field,0
    round(bar,11)
    bar.Parent = panel
    for i,value in {"on","off"} do
        local enabled = i==1
        local title = if enabled then tr("On","Aktif") else tr("Off","Nonaktif")
        local action = if not change or state==enabled then nil else function()
            if bar.Parent==panel and widget.Enabled then change(enabled) end
        end
        local item = row(title,action,false,false,name.." "..string.upper(value))
        item.Parent = bar
        item.Size = UDim2.new(0.5,-6,0,40)
        item.Position = UDim2.new(if enabled then 0 else 0.5,if enabled then 4 else 2,0,4)
        if not action then
            item.BackgroundColor3,item.BackgroundTransparency = if state==enabled then colors.primary else colors.field,0
            if state==enabled then item.TextColor3=colors.ink end
            item.TextXAlignment = Enum.TextXAlignment.Center
            round(item,8)
        end
    end
end

local function automation(root,stillCurrent,previous)
    if not stillCurrent() then return end
    local env=root:GetAttribute("Environment")
    page("AutoCommit & AutoSave",previous,env)
    local back=tr("Back","Kembali")
    if env=="PRODUCTION" then
        note(tr("Production requires manual commits and saves.","Commit dan penyimpanan PRODUCTION dilakukan manual."),colors.warning)
        row(back,previous)
        return
    end
    local function validate()
        if not stillCurrent() then return false end
        local ok,found=pcall(Project.inspect,Storage,game.GameId,game.PlaceId)
        if not ok or found~=root or root:GetAttribute("Environment")~=env then
            previous()
            return false
        end
        return true
    end
    local function option(name,instructions)
        agentPrompt(string.format(tr(
            "Load skill-roblox-devflow. %s: verify Edit mode, %s, universe %.0f, place %.0f and Studio user %.0f. Check rules and pending receipts. ",
            "Muat skill-roblox-devflow. %s: cek mode Edit, %s, universe %.0f, place %.0f, akun Studio %.0f, aturan dan operasi tertunda. "),
            name,env,game.GameId,game.PlaceId,Studio:GetUserId())..instructions..tr(
            " Never retry, change settings or publish.",
            " Jangan ulangi, ubah pengaturan, atau publikasikan."),name,validate)
    end
    option("AutoCommit & AutoSave",tr(
        "Confirm active Drafts Mode and AutoSaveWithNotes. Review my selected drafts. Show paths, diff, tests, generated commit message, proposed version and save notes. Request one explicit approval for all steps. Then commit just those drafts, verify shared source and draft removal, record the version, save once with notes and verify Version History.",
        "Pastikan Drafts Mode dan AutoSaveWithNotes aktif. Tinjau draf pilihan saya. Tampilkan jalur, diff, hasil uji, usulan pesan commit, versi dan catatan penyimpanan. Minta satu persetujuan eksplisit untuk semua langkah. Setelah disetujui, commit draf pilihan saja, verifikasi sumber bersama dan penghapusan draf, catat versi, simpan sekali dengan catatan dan cek Version History."))
    option("AutoCommit",tr(
        "Confirm active Drafts Mode. Let me select the drafts. Review them and show paths, diff, tests and a generated commit message. After my explicit approval, commit only those drafts once. Verify shared source and draft removal.",
        "Pastikan Drafts Mode aktif. Minta saya memilih draf. Tinjau dan tampilkan jalur, diff, hasil uji dan usulan pesan commit. Setelah saya setujui, commit hanya draf pilihan sekali. Verifikasi sumber bersama dan penghapusan draf."))
    option("AutoSave",tr(
        "Confirm AutoSaveWithNotes. Review verified shared changes. Reuse a matching unsaved version or propose a new version. Show changes, place version, title and save notes. After my explicit approval, record the version if needed, save once with notes and verify Version History.",
        "Pastikan AutoSaveWithNotes aktif. Tinjau perubahan bersama yang terverifikasi. Gunakan versi sesuai yang belum disimpan atau usulkan versi baru. Tampilkan perubahan, versi place, judul dan catatan. Setelah saya setujui, catat versi jika perlu, simpan sekali dengan catatan dan cek Version History."))
    row(back,previous)
end

local companionSetup,problem
local function device(root,checkRules)
    local ok,plan=pcall(Project.rulesPlan,root)
    if not ok then return problem(plan) end
    local sessionKey = key()
    local acknowledged = plugin:GetSetting(sessionKey)==true
    local checkLabel = tr("Check this device","Periksa perangkat ini")
    local draftsLabel = "Team Create"
    local automationLabel = "AutoCommit & AutoSave"
    local backLabel = tr("Back","Kembali")
    local function stillCurrent()
        if RunService:IsEdit() and Studio:GetUserId()>0 and key() == sessionKey and root.Parent == Storage then
            local valid,allowed=pcall(Project.compatible,root)
            if valid and allowed then return true end
            device(root)
            return false
        end
        page(tr("Place or account changed","Place atau akun berubah"))
        row(tr("Reopen DevFlow and verify the place and Studio account again.","Buka kembali DevFlow dan periksa place serta akun Studio."))
        dismissButton(tr("Close","Tutup"))
        return false
    end
    local function home()
        if stillCurrent() then device(root) end
    end
    local rulesLabel=tr("Project rules","Aturan proyek")
    if not plan.compatible then
        local function refresh() device(root,true) end
        page(tr("Newer DevFlow required","Perlu DevFlow lebih baru"),close,rulesLabel)
        note(tr("Automation is paused. Update DevFlow before changing this project.",
            "Otomatisasi dijeda. Perbarui DevFlow sebelum mengubah proyek ini."),colors.warning)
        row("Rules: "..tostring(plan.version or "—").."   ·   DevFlow: "..toolVersion)
        if plan.minimum then row("Minimum DevFlow: "..plan.minimum) end
        updateEntry(refresh)
        dismissButton(tr("Close","Tutup"))
        return
    end
    local function reviewRules(details)
        if not stillCurrent() then return end
        local uid,pid,user=game.GameId,game.PlaceId,Studio:GetUserId()
        local function summary() reviewRules(false) end
        local function apply(rollback)
            if not widget.Enabled or not stillCurrent() or not sessionMatches(user) or Studio:GetUserId()~=user then return end
            local recording=History:TryBeginRecording("DevFlowRules","DevFlow: "..rulesLabel)
            if not recording then return problem("Studio is busy. Reopen DevFlow.") end
            local success,message=pcall(function()
                if rollback then Project.rollbackRules(Storage,uid,pid,rollback)
                else Project.migrateRules(Storage,uid,pid,plan,user,os.date("!%Y-%m-%dT%H:%M:%SZ"),http:GenerateGUID(false)) end
            end)
            History:FinishRecording(recording,if success then Enum.FinishRecordingOperation.Commit else Enum.FinishRecordingOperation.Cancel)
            if not success then return problem(message) end
            device(root)
        end
        page(if plan.pending then tr("Project rules update available","Pembaruan aturan proyek tersedia") else rulesLabel,
            if details then summary else home,plan.environment)
        readings("RulesComparison",{tr("Installed","Terpasang"),plan.version or tr("Unversioned","Tanpa versi")},
            {tr("Available","Tersedia"),Project.rulesVersion})
        if plan.unknown then
            note(tr("Unknown templates. Review Rules manually in ServerStorage.",
                "Templat tidak dikenal. Tinjau Rules secara manual di ServerStorage."),colors.warning)
        else
            local labels={current=tr("Current","Terkini"),custom=tr("Custom · keep","Kustom · pertahankan"),
                update=tr("Update","Perbarui"),missing=tr("Missing · restore","Hilang · pulihkan")}
            for _,item in plan.items do
                row(item.name.."  ·  "..labels[item.state])
                if details and item.state~="current" then
                    if item.value then row(tr("Current: ","Saat ini: ")..item.value) end
                    if item.state~="custom" then row(tr("Proposed: ","Usulan: ")..item.target) end
                end
            end
            if plan.pending then
                note(tr("Shared change. Back up rules, apply the listed updates and stamp the rules version. Custom rules and game history stay intact.",
                    "Perubahan bersama. Cadangkan aturan, terapkan pembaruan terdaftar dan catat versi aturan. Aturan kustom dan riwayat game tetap utuh."))
                if not details then row(tr("Review changes","Tinjau perubahan"),function() reviewRules(true) end,true) end
                if details then row(tr("Back","Kembali"),summary) end
                if details or plan.environment=="ALPHA" or plan.environment=="SINGLE" then
                    row(tr("Confirm rules update","Konfirmasi pembaruan aturan").." · "..plan.environment,function() apply(false) end)
                end
            elseif plan.tip then
                utilityRow(tr("Review rollback","Tinjau pemulihan"),function()
                    local valid,restore=pcall(Project.rollbackPlan,Storage,uid,pid,plan)
                    if not valid then return problem(restore) end
                    page(tr("Restore previous rules?","Pulihkan aturan sebelumnya?"),summary,plan.environment)
                    row(tr("Backup: ","Cadangan: ")..plan.tip)
                    row("Rules: "..plan.version.." → "..(restore.previous or tr("Unversioned","Tanpa versi")))
                    for _,item in restore.items do
                        if item.restore=="missing" then row(tr("Remove: ","Hapus: ")..item.name)
                        elseif item.restore=="update" then row(item.name..": "..item.prior) end
                    end
                    note(tr("Undo the last migration, including removal of rules it restored. Edited targets block rollback.",
                        "Batalkan migrasi terakhir, termasuk penghapusan aturan yang dipulihkan. Perubahan pada target memblokir pemulihan."),colors.warning)
                    row(tr("Cancel","Batal"),summary,true)
                    row(tr("Confirm rollback","Konfirmasi pemulihan").." · "..plan.environment,function() apply(restore) end)
                end)
            end
        end
        row(if plan.pending then tr("Later","Nanti") else backLabel,home)
    end
    if checkRules=="review" or (checkRules and (plan.pending or plan.unknown)) then return reviewRules(false) end
    local function drafts(operation,expected)
        if not stillCurrent() then return end
        local previous = returning(draftsLabel,home)
        local group = tr("COLLABORATION","KOLABORASI")
        page(draftsLabel,previous,group)
        local message=note(if operation then tr("Saving and verifying in Studio","Menyimpan dan memeriksa di Studio")
            else tr("Reading Studio settings","Membaca pengaturan Studio"))
        local ok,data=pcall(syncSettings,operation or "read",expected or "-",message)
        if message.Parent~=panel or not widget.Enabled or not stillCurrent() then return end
        if not ok or not data then
            message.TextColor3=colors.warning
            message.Text=if operation then tr("Could not verify the change. Inspect Basic Info before trying again.",
                "Perubahan belum terverifikasi. Periksa Basic Info sebelum mencoba lagi.")
                else tr("Studio settings unavailable. Inspect File → Experience Settings → Basic Info.",
                "Pengaturan Studio tidak tersedia. Periksa File → Experience Settings → Basic Info.")
            row(tr("For automatic controls, run the paired companion with --collaboration and close Experience Settings before opening this page.",
                "Untuk kontrol otomatis, jalankan pendamping berpasangan dengan --collaboration dan tutup Experience Settings sebelum membuka halaman ini."))
            row(backLabel,previous)
            return
        end
        local bits=(data.team and "1" or "0")..(data.drafts and "1" or "0")
        message.Text=tr("Changes save directly in Studio.","Perubahan langsung disimpan di Studio.")
        if operation and data[operation:sub(1,-2)]~=(operation:sub(-1)=="1") then
            message.TextColor3=colors.warning
            message.Text=tr("Change not applied. Showing Studio settings.","Perubahan tidak diterapkan. Menampilkan pengaturan Studio.")
        end
        switchPair("Team Create",data.team,function(enabled)
            drafts(enabled and "team1" or "team0",bits)
        end)
        switchPair("Drafts Mode",data.drafts,if data.team then function(enabled)
            drafts(enabled and "drafts1" or "drafts0",bits)
        end else nil)
        if not data.team then
            note(tr("Enable Team Create first.","Aktifkan Team Create dahulu."))
        else
            row(tr("Turning off Team Create can disconnect collaborators. Drafts changes require everyone to leave and rejoin. With drafts off, edits may be shared immediately.",
                "Menonaktifkan Team Create bisa memutus koneksi tim. Setelah mengubah Drafts, semua harus keluar dan masuk kembali. Tanpa draf, perubahan bisa langsung dibagikan."))
        end
        row(backLabel,previous)
        focus(#choices,false)
    end
    local function finish()
        if not stillCurrent() then return end
        plugin:SetSetting(sessionKey,true)
        if plugin:GetSetting(sessionKey)~=true then
            page(tr("Reminder still enabled","Pengingat masih aktif"),home)
            row(tr("Could not save your local preference. You can keep working.","Preferensi lokal tidak tersimpan. Anda tetap bisa bekerja."))
            row(backLabel,home)
            return
        end
        device(root)
    end
    local function connect()
        if not stillCurrent() then return end
        local previous = returning(checkLabel,home)
        page(checkLabel,previous,tr("WORKSPACE","RUANG KERJA"))
        section(tr("Device requirements","Persyaratan perangkat"))
        row(tr("Use Python 3.9 or later and Studio MCP in Edit mode.",
            "Gunakan Python 3.9 atau lebih baru dan Studio MCP di mode Edit."))
        row(tr("macOS: Allow Accessibility and System Events access for the app running your agent.",
            "macOS: Izinkan akses Accessibility dan System Events untuk aplikasi agen."))
        row(tr("Windows: Use Windows PowerShell 5.1. Run Studio and your agent on the same desktop with matching privileges.",
            "Windows: Gunakan Windows PowerShell 5.1. Jalankan Studio dan agen di desktop yang sama dengan hak akses setara."))
        row(tr("If native controls are unavailable, complete the commit manually.",
            "Jika kontrol tidak tersedia, lakukan commit secara manual."))
        agentPrompt(string.format(tr(
            "Load skill-roblox-devflow. In Edit mode verify universe %.0f, place %.0f and my Studio account. Compare the workspace and installed tool versions. If missing, outdated or conflicting, show the affected files and ask before any repair. Read only; do not edit the game.",
            "Muat skill-roblox-devflow. Di mode Edit verifikasi universe %.0f, place %.0f dan akun Studio saya. Bandingkan versi workspace dan alat terpasang. Jika ada berkas hilang, usang atau konflik, tampilkan berkas terkait dan minta izin sebelum memperbaiki. Hanya baca; jangan ubah game."),game.GameId,game.PlaceId))
        if not acknowledged then
            row(tr("After workspace verification, dismiss this reminder for your account and place. Drafts still need a session check.",
                "Setelah workspace diverifikasi, tutup pengingat untuk akun dan place ini. Draf tetap perlu pemeriksaan sesi."))
            row(tr("Done on this device","Selesai di perangkat ini"),finish)
        end
        row(backLabel,previous)
    end
    page(tr("Project overview","Ringkasan proyek"),close,root:GetAttribute("Environment").."    /    v"..root:GetAttribute("CurrentVersion"))
    if not acknowledged then
        row(tr("First time here? Check your workspace.",
            "Baru bergabung? Periksa workspace Anda."))
        row(checkLabel,connect,true)
        row(tr("Already checked — dismiss reminder","Sudah diperiksa — tutup pengingat"),finish)
    end
    section(tr("Development","Pengembangan"))
    local tools=Instance.new("Frame")
    order+=1
    tools.Name,tools.LayoutOrder,tools.BackgroundTransparency="ProjectTools",order,1
    local tileHeight=52
    tools.AutomaticSize=Enum.AutomaticSize.Y
    tools.Size,tools.Parent=UDim2.new(1,-40,0,tileHeight),panel
    local function tile(index,label,action)
        local button=row(label,action)
        button.Size=UDim2.new(0.5,-4,0,tileHeight)
        button.Position=UDim2.new((index-1)*0.5,(index-1)*8,0,0)
        button.TextSize,button.Font,button.Parent=14,Enum.Font.GothamBold,tools
        button.TextXAlignment=Enum.TextXAlignment.Center
    end
    tile(1,automationLabel,function()
        automation(root,stillCurrent,returning(automationLabel,home))
    end)
    tile(2,"Release Manager",function()
        releaseManager(root,stillCurrent,returning("Release Manager",home))
    end)
    section(tr("Workspace","Ruang kerja"))
    if acknowledged then
        utilityRow(checkLabel,connect)
    end
    local settingsLabel=tr("Companion settings","Pengaturan pendamping")
    utilityRow(settingsLabel,function()
        if stillCurrent() then companionSetup(returning(settingsLabel,home),stillCurrent) end
    end)
    utilityRow(draftsLabel,drafts)
    local recovery = tr("Check an interrupted operation","Periksa proses yang terputus")
    utilityRow(recovery,function()
        if not stillCurrent() then return end
        local previous = returning(recovery,home)
        page(recovery,previous,tr("RECOVERY","PEMULIHAN"))
        note(tr("A commit or save may already have succeeded. Check before trying again.",
            "Commit atau penyimpanan mungkin sudah berhasil. Periksa sebelum mencoba lagi."),colors.warning)
        agentPrompt(string.format(tr(
            "Load skill-roblox-devflow. Read-only recovery check for universe %.0f, place %.0f and my current account. Compare pending receipts with Drafts, shared source, linked history and Version History. Report last verified phase, uncertain step and next safe check. Do not retry, clear receipts, commit, record, save or publish.",
            "Muat skill-roblox-devflow. Periksa pemulihan hanya baca untuk universe %.0f, place %.0f dan akun saat ini. Bandingkan bukti lokal tertunda dengan Drafts, sumber bersama, riwayat terkait dan Version History. Laporkan tahap terakhir terverifikasi, langkah yang belum pasti dan pemeriksaan berikutnya. Jangan ulangi operasi, hapus bukti, commit, catat, simpan atau publikasikan."),game.GameId,game.PlaceId))
        row(backLabel,previous)
    end)
    section(tr("Preferences","Preferensi"))
    updateEntry(home)
    languageEntry(home,stillCurrent)
    utilityRow(rulesLabel,function() if stillCurrent() then device(root,"review") end end)
    dismissButton(if acknowledged then tr("Close","Tutup") else tr("Remind me next time","Ingatkan nanti"))
end
problem=function(message)
    page(tr("Setup needs attention","Penyiapan perlu ditinjau"))
    local detail = tostring(message)
    local advice
    if detail:find("Ambiguous",1,true) or detail:find("Both configuration folders",1,true) then
        advice = tr("Check duplicate objects before continuing. Keep both copies until the project owner confirms which one to use.",
            "Periksa objek duplikat. Simpan kedua salinan sampai pemilik proyek menentukan pilihan.")
    elseif detail:find("another place",1,true) then
        identity()
        advice = tr("Compare these IDs with the original place. Open the matching place instead of changing the copied IDs.",
            "Bandingkan ID ini dengan place asli. Buka place yang sesuai tanpa mengubah ID salinan.")
    elseif detail:find("schema",1,true) then
        advice = tr("Check your plugin version with the project owner before changing this configuration.",
            "Periksa versi plugin dengan pemilik proyek sebelum mengubah konfigurasi ini.")
    else
        advice = tr("Check the place and account. Ask your agent to inspect the setup before retrying.",
            "Periksa place dan akun. Minta agen memeriksa konfigurasi sebelum mencoba lagi.")
    end
    note(advice,colors.warning)
    section(tr("Diagnostic details","Detail diagnostik"))
    row(detail)
    dismissButton(tr("Close","Tutup"))
end

local function installRules(uid,pid,environment,legacy)
    if not RunService:IsEdit() or uid<=0 or pid<=0 or game.GameId~=uid or game.PlaceId~=pid then
        return problem("Studio target changed. Reopen setup.")
    end
    local recording = History:TryBeginRecording("SkillRobloxDevFlowSetup","Configure Skill Roblox DevFlow")
    if not recording then return problem("Studio is busy. Reopen setup later.") end
    local ok, result = pcall(function()
        local existing,current = Project.inspect(Storage,uid,pid)
        assert(not existing and current==legacy,"Configuration changed. Reopen setup.")
        return Project.create(Storage,uid,pid,environment,legacy~=nil)
    end)
    History:FinishRecording(recording,if ok then Enum.FinishRecordingOperation.Commit else Enum.FinishRecordingOperation.Cancel)
    if ok then device(result) else problem(result) end
end

local function review(environment, legacy, back)
    local uid,pid = game.GameId,game.PlaceId
    local account = Studio:GetUserId()
    page(tr("Review your choices","Tinjau pilihan Anda"),back,"PROJECT SETUP",3)
    placeSection(environment.."  •  ")
    identity()
    if legacy then
        row("Adopt v"..legacy:GetAttribute("CurrentVersion")..". Keep previous history linked and intact. Retire the old writer before using Skill Roblox DevFlow.")
    end
    row(tr("Setup creates ServerStorage.SkillRobloxDevFlow for your team. It won’t save or publish this place.",
        "Penyiapan membuat ServerStorage.SkillRobloxDevFlow untuk tim tanpa menyimpan atau memublikasikan place."))
    note(if environment == "PRODUCTION" then tr("Production: commit and save manually.","Produksi: commit dan simpan secara manual.")
        elseif legacy then tr("Reuse existing automation flags, defaulting to manual.","Gunakan pengaturan otomatisasi lama dengan opsi manual sebagai bawaan.")
        else tr("Save with notes is on. Assisted commits require active drafts and your approval.",
            "Simpan dengan catatan aktif. Commit berbantuan memerlukan draf aktif dan persetujuan Anda."))
    row(tr("Back","Kembali"),back)
    row(tr("Confirm setup","Konfirmasi penyiapan"),function()
        if account<=0 or Studio:GetUserId()~=account then return problem("Studio account changed. Reopen setup.") end
        installRules(uid,pid,environment,legacy)
    end,true)
    dismissButton(tr("Cancel","Batal"))
end

local function environments()
    return {
        {"SINGLE",tr("One place for development","Satu place untuk pengembangan"),
            tr("Choose this if you build and test in one place. You can work alone or with a team. No separate testing or release places are needed.",
                "Pilih ini jika Anda membuat dan menguji game di satu place, sendiri atau bersama tim. Tidak perlu place pengujian atau rilis terpisah.")},
        {"ALPHA",tr("Build and test new features","Buat dan uji fitur baru"),
            tr("Use a separate development place for experiments and unfinished features. Move changes to BETA when they are ready for testing.",
                "Gunakan place pengembangan terpisah untuk eksperimen dan fitur yang belum selesai. Pindahkan perubahan ke BETA saat siap diuji.")},
        {"BETA",tr("Review changes before release","Tinjau perubahan sebelum rilis"),
            tr("Use a separate test place to playtest changes from ALPHA and catch problems before moving them to PRODUCTION.",
                "Gunakan place uji terpisah untuk menguji perubahan dari ALPHA dan menemukan masalah sebelum dipindahkan ke PRODUCTION.")},
        {"PRODUCTION",tr("Live game · manual commits and saves","Game live · commit dan simpan manual"),
            tr("Choose this for the place players use. Commit and save manually. Selecting this environment does not publish the game.",
                "Pilih ini untuk place yang dimainkan pemain. Lakukan commit dan simpan secara manual. Pilihan ini tidak memublikasikan game.")},
    }
end

local function environmentHelp(returnTo)
    local help=tr("Help","Bantuan")
    row(help,function()
        local back=returning(help,returnTo)
        page(tr("Choosing an environment","Memilih lingkungan"),back,"DEVFLOW")
        note(tr("This choice describes the current place. It does not create other places or move changes.",
            "Pilihan ini menentukan fungsi place saat ini, tanpa membuat place lain atau memindahkan perubahan."))
        for _,option in environments() do
            section(option[1])
            row(option[3])
        end
        row(tr("Back","Kembali"),back)
    end)
end

local function singleLine(id,value,placeholder,autofocus)
    local input = row(value,nil,nil,true)
    nameInput = input
    input.Name = id
    input.PlaceholderText = placeholder
    input.PlaceholderColor3 = colors.muted
    input.TextEditable,input.ClearTextOnFocus,input.MultiLine = true,false,false
    input.Size = UDim2.new(1,-40,0,44)
    input.BackgroundTransparency,input.BackgroundColor3,input.TextColor3 = 0,colors.surface,colors.text
    border(input,colors.accent)
    inset(input,12,10)
    round(input,8)
    if autofocus then
        task.defer(function()
            if widget.Enabled and nameInput==input then input:CaptureFocus() end
        end)
    end
    return input
end

local function cloudExperience(previous,refresh)
    local name = ""
    local user = Studio:GetUserId()
    local personal = tr("Personal account","Akun pribadi")..string.format(" · %.0f",user)
    local owner, ownerId, role = personal, user, "SINGLE"
    local back = tr("Back","Kembali")
    local first = true
    local function edit()
        pendingCreation = nil
        page(tr("Create an experience","Buat experience"),previous,"ROBLOX CLOUD")
        section(tr("Experience name","Nama experience"))
        local input = singleLine("ExperienceName",name,tr("Enter an experience name","Masukkan nama experience"),first)
        first = false
        local ownerTitle = tr("Select Owner","Pilih pemilik")
        section(ownerTitle)
        row(owner,function()
            name = input.Text
            page(ownerTitle,edit,"ROBLOX CLOUD")
            local function personalChoice()
                row(personal,function()
                    owner,ownerId = personal,user
                    edit()
                end)
            end
            personalChoice()
            local loading = note(tr("Loading groups…","Memuat grup…"))
            row(back,edit)
            local ok, groups = pcall(function()
                return game:GetService("GroupService"):GetGroupsAsync(user)
            end)
            if loading.Parent~=panel or not widget.Enabled then return end
            page(ownerTitle,edit,"ROBLOX CLOUD")
            personalChoice()
            if not ok or Studio:GetUserId()~=user then
                note(tr("Groups unavailable. Go back and try again.","Grup tidak tersedia. Kembali dan coba lagi."),colors.warning)
            elseif #groups==0 then
                note(tr("No groups found.","Tidak ada grup."))
            else
                note(tr("Studio checks group publishing permissions.","Studio memeriksa izin publikasi grup."))
                for _,group in groups do
                    local label = string.format("%s · %.0f",group.Name,group.Id)
                    row(label,function()
                        owner,ownerId = label,group.Id
                        edit()
                    end)
                end
            end
            row(back,edit)
        end)
        local envTitle = tr("Environment","Lingkungan")
        section(envTitle)
        local function chooseRole()
            page(envTitle,edit,"DEVFLOW")
            for _,option in environments() do
                local env = option[1]
                row(env.."  ·  "..option[2],function()
                    role = env
                    edit()
                end,env==role)
            end
            environmentHelp(chooseRole)
            row(back,edit)
        end
        row(role,function()
            name = input.Text
            chooseRole()
        end)
        note(tr("Access: Private","Akses: Privat"),colors.mint)
        local hint = row(tr("Create shows the steps to publish privately in Studio.",
            "Buat menampilkan langkah publikasi privat di Studio."))
        row(back,previous)
        row(tr("Create","Buat"),function()
            if input ~= nameInput or not widget.Enabled then return end
            if game.GameId~=0 or game.PlaceId~=0 then return refresh() end
            if user<=0 or Studio:GetUserId()~=user then
                hint.Text = tr("Sign in and reopen creation.","Masuk dan buka kembali halaman pembuatan.")
                hint.TextColor3 = colors.warning
                return
            end
            name = input.Text:match("^%s*(.-)%s*$")
            if name=="" or name:find("%c") then
                hint.Text = tr("Enter a name on one line.","Masukkan nama dalam satu baris.")
                hint.TextColor3 = colors.warning
                input:CaptureFocus()
                return
            end
            pendingCreation = {user=user,ownerId=ownerId,group=owner~=personal,role=role}
            page(tr("Create in Studio","Buat di Studio"),edit,"ROBLOX CLOUD")
            section(tr("Experience name","Nama experience"))
            local copy = row(name,nil,nil,true)
            copy.Name = "CloudName"
            copy.TextEditable,copy.ClearTextOnFocus = false,false
            copy.BackgroundTransparency,copy.BackgroundColor3,copy.TextColor3 = 0,colors.surface,colors.text
            border(copy,colors.rule)
            inset(copy,12,10)
            round(copy,8)
            copy.Focused:Connect(function()
                task.defer(function()
                    if copy.Parent==panel and copy:IsFocused() then
                        copy.CursorPosition,copy.SelectionStart = 1,#name+1
                    end
                end)
            end)
            note(tr("Owner: ","Pemilik: ")..owner)
            note(envTitle..": "..role.."  ·  "..tr("Access: Private","Akses: Privat"),colors.mint)
            row(tr("Click the name and press ⌘C or Ctrl+C. Choose File → Publish to Roblox, paste the name, choose the owner above and keep access private. Confirm the environment in DevFlow after publishing.",
                "Klik nama dan tekan ⌘C atau Ctrl+C. Pilih File → Publish to Roblox, tempel nama, pilih pemilik di atas dan pertahankan akses privat. Konfirmasi lingkungan di DevFlow setelah publikasi."))
            local message = row(tr("After publishing, check the cloud IDs to continue setup.",
                "Setelah publikasi, periksa ID cloud untuk melanjutkan."))
            row(tr("Check cloud IDs","Periksa ID cloud"),function()
                if game.GameId==0 or game.PlaceId==0 then
                    message.Text = tr("Cloud IDs are not ready yet. Finish publishing in Studio first.",
                        "ID cloud belum tersedia. Selesaikan publikasi di Studio terlebih dahulu.")
                    message.TextColor3 = colors.warning
                    return
                end
                refresh()
            end,true)
            row(tr("Back","Kembali"),edit)
        end,true)
    end
    edit()
end

local function placeRequest(user,ticket,marker,port)
    local response = http:RequestAsync({
        Url="http://localhost:"..tostring(port or companionPort).."/v1/places",Method="POST",
        Headers={["Content-Type"]="text/plain",["X-DevFlow-Key"]=clipboardKey:sub(1,32),
            ["X-DevFlow-Time"]=tostring(os.time())},
        Body=string.format("%.0f %s %s",user,ticket,marker or "-"),
    })
    assert(response.Success and response.StatusCode==200)
    local data = http:JSONDecode(response.Body)
    assert(type(data)=="table" and data.proof==clipboardKey:sub(33))
    return data
end

companionSetup = function(nextPage,cloudCurrent,verifiedPort)
    local user = Studio:GetUserId()
    local universe,place=game.GameId,game.PlaceId
    local function valid()
        if not widget.Enabled or not RunService:IsEdit() or Studio:GetUserId()~=user then return false end
        if cloudCurrent then return cloudCurrent() end
        return universe==game.GameId and place==game.PlaceId
    end
    local function home()
        if Studio:GetUserId()~=user or (cloudCurrent and activationRequired()) then return refresh(true) end
        companionSetup(nextPage,cloudCurrent)
    end
    local back = tr("Back","Kembali")
    local function manualSetup()
        row(tr("From the installed skill folder, run one command below. Keep the terminal open and connect within three minutes.",
            "Dari folder skill terpasang, jalankan salah satu perintah berikut. Biarkan terminal terbuka dan hubungkan dalam tiga menit."))
        note("~/.agents/skills/skill-roblox-devflow  ·  Claude Code: ~/.claude/skills/skill-roblox-devflow")
        helperCommands(" --places-session")
    end
    local function files()
        section(tr("On this computer","Di komputer ini"))
        note(tr("The helper runs on this computer, outside Studio. Manual: localhost:48763. On demand: localhost:48764.",
            "Pendamping berjalan di komputer ini, di luar Studio. Manual: localhost:48763. Otomatis: localhost:48764."))
        note("macOS · ~/Library/LaunchAgents/com.skill-roblox-devflow.places.plist")
        note("Windows · HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run\nSkill Roblox DevFlow")
        row(tr("Windows: the optional launcher starts at sign-in. The companion starts only when requested. Run these commands from the installed skill folder to enable or remove the launcher:",
            "Windows: peluncur opsional aktif saat masuk. Pendamping hanya berjalan saat diminta. Jalankan perintah ini dari folder skill terpasang untuk mengaktifkan atau menghapus peluncur:"))
        note("py -3 automation\\clipboard.py --enable-on-demand\npy -3 automation\\clipboard.py --disable-on-demand")
        row(tr("If py -3 fails, replace it with python (3.9+).",
            "Jika py -3 gagal, ganti dengan python (3.9+)."))
        row(tr("Helper · relative to your home folder (Claude Code uses .claude instead of .agents)",
            "Pendamping · dari folder pengguna (Claude Code memakai .claude sebagai pengganti .agents)"))
        note(".agents/skills/skill-roblox-devflow/automation/clipboard.py")
        row(tr("Studio plugin · default paths","Plugin Studio · lokasi bawaan"))
        note("macOS  ~/Documents/Roblox/Plugins/SkillRobloxDevFlow.rbxmx\nWindows  %LOCALAPPDATA%\\Roblox\\Plugins\\SkillRobloxDevFlow.rbxmx")
        row(tr("Private pairing receipt · do not share","Berkas pemasangan pribadi · jangan dibagikan"))
        note("~/.skill-roblox-devflow/installation.json")
    end
    local function startSession(port)
        local lease={user=user,universe=universe,place=place}
        companionLease=lease
        if port then companionPort=port end
        if port then
            local function renew()
                if companionLease~=lease then return end
                if not RunService:IsEdit() or Studio:GetUserId()~=user then
                    companionLease=nil
                    updateStatus()
                    if widget.Enabled and RunService:IsEdit() then
                        home()
                    end
                    return
                end
                local ok,data=pcall(placeRequest,user,"connect",nil,port)
                if companionLease~=lease then return end
                if ok and data.places==true and type(data.session)=="boolean" then
                    systemMode(data.appearance)
                    task.delay(20,renew)
                else
                    local current=sessionMatches(user)
                    companionLease=nil
                    updateStatus()
                    if current and widget.Enabled and RunService:IsEdit() then
                        home()
                    end
                end
            end
            task.delay(20,renew)
        end
        if cloudCurrent then
            return companionSetup(nextPage,cloudCurrent,port)
        end
        nextPage()
    end
    local function enable()
        if Studio:GetUserId()~=user then return refresh(true) end
        if not valid() then return end
        page(tr("Connect the companion","Hubungkan pendamping"),home,"DEVFLOW")
        updateStatus(true)
        local status = note(tr("Checking this computer…","Memeriksa komputer ini…"))
        local paired = #clipboardKey==64
        if paired and user>0 and cloudCurrent and connected(user) then
            row(back,home)
            local function current() return status.Parent==panel and valid() end
            local port=prepareCopy(companionPort,current)
            if not current() or not connected(user) then return end
            if port then
                companionLease.manualCopy=false
                return companionSetup(nextPage,cloudCurrent,port)
            end
            companionLease=nil
            page(tr("Connect the companion","Hubungkan pendamping"),home,"DEVFLOW")
            status=note("")
        elseif paired and user>0 then
            row(back,home)
            local port = 48763
            local ok,result = pcall(placeRequest,user,"connect",nil,port)
            -- Only retry the read-only handshake, never a save or open action.
            if not ok and valid() and status.Parent==panel then
                port = 48764
                ok,result = pcall(placeRequest,user,"connect",nil,port)
            end
            if not valid() or status.Parent~=panel then return end
            if ok and result.places==true and type(result.session)=="boolean" then
                local function current() return status.Parent==panel and valid() end
                if prepareCopy(port,current) then
                    systemMode(result.appearance)
                    return startSession(port)
                end
                if not current() then return end
            end
            page(tr("Connect the companion","Hubungkan pendamping"),home,"DEVFLOW")
            status = note("")
        end
        updateStatus()
        status.TextColor3=colors.error
        if not paired then
            status.Text=tr("This standalone plugin needs a paired installation. Follow INSTALL.md, then restart Studio.",
                "Plugin mandiri ini perlu dipasangkan. Ikuti INSTALL.md, lalu mulai ulang Studio.")
        elseif user<=0 then
            status.Text=tr("Sign in to Studio first.","Masuk ke Studio dahulu.")
        else
            status.Text=tr("Connection failed. Check that the paired helper is running and allow localhost:48763 (manual) or localhost:48764 (launcher) if Studio asks.",
                "Koneksi gagal. Pastikan pendamping terpasang berjalan dan izinkan localhost:48763 (manual) atau localhost:48764 (peluncur) jika diminta Studio.")
            row(tr("Retry connection","Coba lagi"),enable,true)
            row(tr("Close for now","Tutup sementara"),close)
            row(tr("Stop other DevFlow modes first. Use Ctrl+C to stop manually.","Hentikan mode DevFlow lain dahulu. Gunakan Ctrl+C untuk berhenti manual."))
            manualSetup()
        end
        row(back,home)
        files()
    end
    if cloudCurrent then
        page(tr("Companion settings","Pengaturan pendamping"),nextPage,tr("WORKSPACE","RUANG KERJA"))
        local manual=not smartCopyEnabled(user)
        if verifiedPort then
            note(tr("Connection verified","Koneksi terverifikasi").." · localhost:"..tostring(verifiedPort),colors.mint)
        elseif manual then
            note(tr("Manual copy · Ctrl+C or ⌘C","Salin manual · Ctrl+C atau ⌘C"))
        else
            note(tr("Smart Clipboard · On demand","Smart Clipboard · Sesuai kebutuhan"))
        end
        row(tr("Manual mode lasts until the next activation. You can always select a prompt and press Ctrl+C or ⌘C.",
            "Mode manual berlaku hingga aktivasi berikutnya. Anda selalu dapat memilih prompt lalu menekan Ctrl+C atau ⌘C."))
        row(if verifiedPort then tr("Check connection","Periksa koneksi") else tr("Enable companion","Aktifkan pendamping"),enable,true)
        if not manual then
            row(tr("Use manual copy only","Gunakan salin manual saja"),function()
                if not valid() or not connected(user) then return end
                companionLease.manualCopy=true
                home()
            end)
        end
    else
        page(tr("DevFlow companion","Pendamping DevFlow"),close,"DEVFLOW",nil,activationRequired())
        local intro=row(tr("Copy prompts with one click and open Studio dialogs like Save Experience. You decide when to save.",
                "Salin prompt dengan satu klik dan buka dialog Studio seperti Save Experience. Anda yang menentukan kapan menyimpan."))
        inset(intro,0,6)
        row(tr("Enable companion","Aktifkan pendamping"),enable,true)
        if activationRequired() then
            local warning=row(activationHint())
            warning.TextXAlignment,warning.TextColor3=Enum.TextXAlignment.Center,colors.warning
            inset(warning,0,6).PaddingBottom=UDim.new(0,22)
        end
        if #clipboardKey~=64 then
            row(tr("Standalone plugin: install the paired version for automatic features.",
                "Plugin mandiri: pasang versi berpasangan untuk fitur otomatis."))
            row(tr("Continue in manual mode","Lanjut dalam mode manual"),function()
                if valid() then startSession(nil) end
            end)
        end
    end
    utilityRow(tr("How it works & file locations","Cara kerja dan lokasi berkas"),function()
        page(tr("Companion details","Detail pendamping"),home,"DEVFLOW")
        row(back,home)
        if activationRequired() then manualSetup() end
        files()
        if cloudCurrent then
            row(tr("Checking the connection does not copy anything. Manual copy leaves updates and Team Create available.",
                "Pemeriksaan koneksi tidak menyalin apa pun. Pembaruan dan Team Create tetap tersedia dalam mode manual."))
        else
            row(tr("Session mode checks the connection every 20 seconds while this place is open. Saving stays in your hands. Updates and collaboration use separate modes.",
                "Mode sesi memeriksa koneksi setiap 20 detik selama place terbuka. Anda sendiri yang menyimpan. Pembaruan dan kolaborasi memakai mode terpisah."))
        end
    end)
    languageEntry(home,valid)
    if cloudCurrent then
        row(back,nextPage)
    elseif activationRequired() then
        row(tr("Close for now","Tutup sementara"),close)
    else
        dismissButton(tr("Cancel","Batal"))
    end
end

local function existingExperience(previous)
    local user = Studio:GetUserId()
    local title = tr("Open an existing experience","Buka experience yang ada")
    local back = tr("Back","Kembali")
    local labels = {tr("Select Owner","Pilih pemilik"),tr("Select Experience","Pilih experience"),tr("Place","Place")}
    local selected = {}
    local function currentPlace()
        return widget.Enabled and RunService:IsEdit() and game.GameId==0 and game.PlaceId==0
            and user>0 and Studio:GetUserId()==user
    end
    local function help(message,returnTo)
        page(title,returnTo,"ROBLOX CLOUD")
        if message then note(message,colors.warning) end
        if not connected(user) then
            row(tr("Return to Companion settings to enable automatic opening.",
                "Kembali ke Pengaturan pendamping untuk mengaktifkan pembukaan otomatis."))
        else
            row(tr("Keep one other Studio window on the Start Page. Run the place picker from the installed skill folder:",
                "Biarkan satu jendela Studio lain di Start Page. Jalankan pemilih place dari folder skill terpasang:"))
            helperCommands(" --places")
        end
        row(tr("Or save your local work and open the experience from Studio Home.",
            "Atau simpan pekerjaan lokal dan buka experience dari Studio Home."))
        row(back,returnTo)
    end
    local render
    local function browse(level,ticket,returnTo)
        if not currentPlace() then return end
        if not connected(user) then return help(nil,returnTo) end
        page(labels[level],returnTo,"ROBLOX CLOUD")
        local loading = row(tr("Loading from Studio…","Memuat dari Studio…"))
        row(back,returnTo)
        local ok,data = pcall(placeRequest,user,ticket)
        if loading.Parent~=panel or not currentPlace() then return end
        if not ok or data.error or type(data.items)~="table" then
            return help(if ok then data.error else tr("Place picker unavailable.","Pemilih place tidak tersedia."),returnTo)
        end
        local function options()
            page(labels[level],returnTo,"ROBLOX CLOUD")
            if #data.items==0 then row(tr("No options available.","Tidak ada pilihan.")) end
            for _,entry in data.items do
                local item=entry
                row(item.label,function()
                    if not currentPlace() then return end
                    if not selected[level] or selected[level].ticket~=item.ticket then
                        for i=level+1,3 do selected[i]=nil end
                    end
                    selected[level]=item
                    render(level)
                end)
            end
            if data.more and data.more~="" then
                row(tr("Next page","Halaman berikutnya"),function() browse(level,data.more,options) end)
            end
            row(back,returnTo)
        end
        options()
    end
    local opening = false
    local function open()
        if opening or not currentPlace() or not selected[3] then return end
        opening = true
        page(tr("Opening place","Membuka place"),function() end,"ROBLOX CLOUD")
        local status = note(tr("Respond to Studio’s save prompt if it appears. Keep this window open.",
            "Tanggapi permintaan simpan Studio jika muncul. Biarkan jendela ini terbuka."))
        -- A unique visible widget binds this click to the originating Studio, not a title.
        local marker = http:GenerateGUID(false):gsub("-",""):lower()
        local flag
        local ok,result = pcall(function()
            flag = plugin:CreateDockWidgetPluginGuiAsync("DevFlowOpen"..marker,
                DockWidgetPluginGuiInfo.new(Enum.InitialDockState.Float,false,true,330,70,260,60))
            flag.Title=tr("DevFlow · Switching place","DevFlow · Beralih place")
            local text=Instance.new("TextLabel")
            text.Size=UDim2.new(1,0,1,0)
            text.BackgroundColor3,text.TextColor3=colors.canvas,colors.text
            text.TextWrapped,text.Text=true,selected[3].label
            text.Parent=flag
            flag.Enabled=true
            return placeRequest(user,selected[3].ticket,marker)
        end)
        if flag then flag:Destroy() end
        if not currentPlace() or status.Parent~=panel then return end
        status.Text=if ok and result.error then result.error else tr("Inspect Studio and the picker terminal before continuing.",
            "Periksa Studio dan terminal pemilih sebelum melanjutkan.")
        status.TextColor3=colors.warning
        goBack=previous
        row(back,previous)
    end
    render=function(completed)
        if not currentPlace() then return end
        page(title,previous,"ROBLOX CLOUD")
        for i,label in labels do
            local level=i
            local enabled=i==1 or selected[i-1]~=nil
            local function pick()
                browse(level,if level==1 then "owners" else selected[level-1].ticket,render)
            end
            section(label)
            local value=if selected[i] then selected[i].label elseif enabled then tr("Select…","Pilih…")
                elseif i==2 then tr("Choose an owner first","Pilih pemilik dahulu")
                else tr("Choose an experience first","Pilih experience dahulu")
            if enabled then row(value,pick) else note(value,colors.muted) end
        end
        row(tr("Save local work first. Open uses this window or the picker’s Start Page if this window closes.",
            "Simpan pekerjaan lokal dahulu. Jika jendela ini tertutup, place akan dibuka di Start Page pemilih."))
        row(back,previous)
        if selected[3] then row(tr("Open","Buka"),open,true) else note(tr("Open","Buka"),colors.muted) end
        if completed then
            -- Keep Open an explicit choice after selecting a place.
            local index = math.min(completed+1,3)
            focus(index,false)
            local pageChoices = choices
            task.defer(function()
                if choices==pageChoices and current==index then focus(index,true) end
            end)
        end
    end
    if user<=0 then return help(tr("Sign in to Studio first.","Masuk ke Studio dahulu."),previous) end
    render()
end

local function localWorkspace(previous,refresh)
    local start = tr("Start a new workspace","Buat workspace baru")
    local resume = tr("Resume a workspace","Lanjutkan workspace")
    local back = tr("Back","Kembali")
    local id = ""
    local user = Studio:GetUserId()
    local function menu()
        if game.GameId>0 and game.PlaceId>0 then
            localSetupUser=user
            return refresh()
        end
        localSetupUser=nil
        page(tr("Work on this computer","Bekerja di komputer ini"),previous,"LOCAL PLACE")
        note(tr("Universe ID: Not assigned\nPlace ID: Not assigned","Universe ID: Belum tersedia\nPlace ID: Belum tersedia"))
        row(tr("Save this place to Roblox, then choose an environment and review its rules before setup.",
            "Simpan place ke Roblox, lalu pilih lingkungan dan tinjau aturannya sebelum penyiapan."))
        row(start,function()
            if not widget.Enabled or not RunService:IsEdit() or user<=0 or Studio:GetUserId()~=user then
                return problem("Check your Studio account and reopen setup.")
            end
            localSetupUser = user
            if game.GameId>0 and game.PlaceId>0 then return refresh() end
            page(tr("Save Experience","Simpan experience"),menu,"ROBLOX CLOUD")
            local status = note(tr("Waiting for both IDs from Studio…","Menunggu kedua ID dari Studio…"))
            row(tr("Choose Name, Creator, Team Create and Data Sharing in Studio. Click Save there to continue. Cancel and go Back to stay local.",
                "Pilih Name, Creator, Team Create dan Data Sharing di Studio. Klik Save untuk melanjutkan. Pilih Cancel lalu Kembali untuk tetap lokal."))
            row(tr("Check cloud IDs","Periksa ID cloud"),function()
                if game.GameId>0 and game.PlaceId>0 then refresh() end
            end)
            row(back,menu)
            if not Project.isLocal(game.GameId,game.PlaceId) then return end
            local manual = tr("If no dialog appears, choose File → Save to Roblox in Studio.",
                "Jika dialog tidak muncul, pilih File → Save to Roblox di Studio.")
            status.Text = manual
            if not connected(user) then return end
            status.Text = tr("Opening Save Experience…","Membuka Save Experience…")
            local flag
            local ok,result = pcall(function()
                local marker = http:GenerateGUID(false):gsub("-",""):lower()
                flag = plugin:CreateDockWidgetPluginGuiAsync("DevFlowSave"..marker,
                    DockWidgetPluginGuiInfo.new(Enum.InitialDockState.Float,false,true,320,60,260,60))
                if status.Parent~=panel or not widget.Enabled or not Project.isLocal(game.GameId,game.PlaceId) then return end
                flag.Title="DevFlow · Save Experience"
                local text=Instance.new("TextLabel")
                text.Size=UDim2.new(1,0,1,0)
                text.BackgroundColor3,text.TextColor3=colors.canvas,colors.text
                text.TextWrapped,text.Text=true,status.Text
                text.Parent=flag
                flag.Enabled=true
                return placeRequest(user,"save",marker)
            end)
            if flag then flag:Destroy() end
            if status.Parent==panel then
                status.Text=if ok and result and result.requested then
                    tr("Waiting for Studio to assign both IDs…","Menunggu Studio menetapkan kedua ID…")
                    else manual
            end
        end,true)
        row(resume,function()
            local again = returning(resume,menu)
            local function edit()
                page(resume,again,"LOCAL PLACE")
                section(tr("Workspace ID","ID workspace"))
                local input = singleLine("WorkspaceId",id,tr("Paste the 32-character ID","Tempel ID 32 karakter"),true)
                local hint = row(tr("Use the last folder name in your local workspace path.",
                    "Gunakan nama folder terakhir di lokasi workspace lokal."))
                row(tr("Continue","Lanjutkan"),function()
                    if not widget.Enabled or input~=nameInput then return end
                    if game.GameId~=0 or game.PlaceId~=0 then return refresh() end
                    id = input.Text:match("^%s*(.-)%s*$"):lower()
                    if #id~=32 or not id:match("^[0-9a-f]+$") then
                        hint.Text = tr("Enter 32 characters using 0–9 and a–f.","Masukkan 32 karakter dengan 0–9 dan a–f.")
                        hint.TextColor3 = colors.warning
                        input:CaptureFocus()
                        return
                    end
                    page(resume,edit,"LOCAL PLACE")
                    note(tr("Confirm the folder with your agent before resuming.",
                        "Konfirmasi folder dengan agen sebelum melanjutkan."))
                    agentPrompt(string.format(tr("Load skill-roblox-devflow. Verify this unpublished place. Resume only local workspace %s. Confirm the exact folder with me, validate its ID and read HANDOVER.md. If missing or mismatched, stop. Do not create or migrate a workspace.",
                        "Muat skill-roblox-devflow. Verifikasi place yang belum dipublikasikan. Lanjutkan hanya workspace lokal %s. Konfirmasi folder dengan saya, verifikasi ID dan baca HANDOVER.md. Berhenti jika tidak ada atau tidak cocok. Jangan buat atau migrasikan workspace."),id))
                    row(back,edit)
                end,true)
                row(back,again)
            end
            edit()
        end)
        row(back,previous)
    end
    menu()
end

local function newExperience(refresh)
    local function home() newExperience(refresh) end
    local function setup() companionSetup(home) end
    page(tr("Where do you want to work?","Di mana Anda ingin bekerja?"),setup,"LOCAL PLACE")
    if connected(Studio:GetUserId()) then
        note(tr("Companion connected","Pendamping terhubung"),colors.mint)
    end
    row(tr("Start on this computer or connect to a Roblox experience. You can move your local work later.",
        "Mulai di komputer ini atau hubungkan ke experience Roblox. Workspace lokal dapat dipindahkan nanti."))
    local localLabel = tr("Continue developing locally","Lanjut secara lokal")
    row(localLabel,function()
        localWorkspace(returning(localLabel,home),refresh)
    end,true)
    local create = tr("Create a cloud experience","Buat experience di Roblox")
    utilityRow(create,function()
        cloudExperience(returning(create,home),refresh)
    end)
    local existing = tr("Open an existing experience","Buka experience yang ada")
    utilityRow(existing,function()
        existingExperience(returning(existing,home))
    end)
    note(tr("Unpublished places don’t use Team Create drafts.","Place yang belum dipublikasikan tidak menggunakan draf Team Create."))
    updateEntry(home)
    languageEntry(home,function() return RunService:IsEdit() and Project.isLocal(game.GameId,game.PlaceId) end)
    utilityRow(tr("Companion settings","Pengaturan pendamping"),setup)
    dismissButton(tr("Cancel","Batal"))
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
    dismissButton(tr("Cancel","Batal"))
    row("Confirm folder migration",function()
        if not RunService:IsEdit() or game.GameId ~= uid or game.PlaceId ~= pid then
            return problem("Target changed. Reopen setup.")
        end
        local recording = History:TryBeginRecording("SkillRobloxDevFlowUpgrade","Rename v1 configuration")
        if not recording then return problem("Studio is busy. Reopen setup later.") end
        local ok, result = pcall(Project.upgrade,Storage,uid,pid,previous,version,environment)
        History:FinishRecording(recording,if ok then Enum.FinishRecordingOperation.Commit else Enum.FinishRecordingOperation.Cancel)
        if ok then device(result,true) else problem(result) end
    end,true)
end

-- A save can restart Studio before settings reach the new plugin instance.
-- Route the first cloud screen from verified project state, not a shared hint.
local firstCloudScreen = true
local function show()
    if not RunService:IsEdit() then return end
    widget.Enabled = true
    local account=Studio:GetUserId()
    -- A first save assigns IDs to this same open document. Preserve the verified session.
    if companionLease and companionLease.user==account and companionLease.place==0
        and game.GameId>0 and game.PlaceId>0 and (localSetupUser==account or (pendingCreation and pendingCreation.user==account)) then
        companionLease.universe,companionLease.place=game.GameId,game.PlaceId
    end
    if not sessionMatches(account) then
        companionLease=nil
        return companionSetup(show)
    end
    if startupUpdate(show) then return end
    local setupUser = localSetupUser
    localSetupUser = nil
    local plan = pendingCreation
    pendingCreation = nil
    if Project.isLocal(game.GameId,game.PlaceId) then
        return newExperience(show)
    end
    local initial = firstCloudScreen
    firstCloudScreen = false
    local ok, root, legacy, previous = pcall(Project.inspect, Storage,game.GameId,game.PlaceId,true)
    if not ok then return problem(root) end
    if previous then return reviewUpgrade(previous) end
    if root then return device(root,true) end
    if setupUser and (setupUser<=0 or account~=setupUser) then return problem("Studio account changed. Reopen setup.") end
    local suggested
    if plan and not legacy and Studio:GetUserId()==plan.user and game.CreatorId==plan.ownerId
        and game.CreatorType==(if plan.group then Enum.CreatorType.Group else Enum.CreatorType.User) then
        suggested = plan.role
    end
    local uid,pid = game.GameId,game.PlaceId
    local function home()
        if game.GameId==uid and game.PlaceId==pid then pendingCreation=plan end
        show()
    end
    local use = tr("Use this place","Gunakan place ini")
    local back = tr("Back","Kembali")
    local function environment()
        local previous = returning(use,home)
        if legacy then return review(legacy.Name,legacy,previous) end
        page(tr("Choose an environment","Pilih lingkungan"),previous,"PROJECT SETUP",2)
        identity()
        row(tr("Select a role for this place. Only Confirm setup installs rules.",
            "Pilih fungsi place ini. Aturan hanya dipasang setelah Konfirmasi penyiapan."))
        local restoring = restoreLabel~=nil
        local preferred
        for _,option in environments() do
            local env = option[1]
            local label = env.."  ·  "..option[2]
            row(label,function()
                if game.GameId~=uid or game.PlaceId~=pid or Studio:GetUserId()~=account then
                    return problem("Studio target changed. Reopen setup.")
                end
                review(env,nil,returning(label,environment))
            end,env==suggested)
            if suggested==env then preferred=#choices end
        end
        if preferred and not restoring then focus(preferred,false) end
        environmentHelp(environment)
        row(back,previous)
        dismissButton(tr("Cancel","Batal"))
    end
    if not legacy and (setupUser or (initial and not plan)) then return environment() end
    page(tr("Is this the right place?","Apakah place ini sudah benar?"),close,"PROJECT SETUP",1)
    placeSection("")
    identity()
    if suggested then
        note(tr("Planned environment: ","Rencana lingkungan: ")..suggested,colors.mint)
    elseif plan and not legacy then
        note(tr("Owner not verified. Check the owner in Studio before setup.",
            "Pemilik belum terverifikasi. Periksa pemilik di Studio sebelum penyiapan."),colors.warning)
    end
    row(tr("Choose an environment to review before setup.",
        "Pilih lingkungan untuk ditinjau sebelum penyiapan."))
    row(use,environment,true)
    updateEntry(home)
    dismissButton(tr("Cancel","Batal"))
end

-- Edit sessions can remain unloaded indefinitely. Observe identity instead.
local lastUniverse, lastPlace
local queued, unloaded = false, false
local nameRequest = 0
local function refreshPlaceName(place)
    nameRequest += 1
    local request = nameRequest
    -- Studio's DataModel name can be a session placeholder such as Place6.
    projectName.Text = if place > 0 then string.format("Place %.0f",place) else game.Name
    if place <= 0 then return end
    task.defer(function()
        local ok,info = pcall(function()
            return game:GetService("MarketplaceService"):GetProductInfoAsync(place,Enum.InfoType.Asset)
        end)
        if unloaded or request ~= nameRequest or game.PlaceId ~= place then return end
        if ok and type(info)=="table" and type(info.Name)=="string" and info.Name:find("%S") then
            projectName.Text = info.Name
            if placeLabel then placeLabel.Text = placePrefix .. info.Name end
        end
    end)
end
refresh = function(manual)
    if unloaded or not RunService:IsEdit() then return end
    local universe, place = game.GameId, game.PlaceId
    if not manual and lastUniverse ~= nil then
        if universe == lastUniverse and place == lastPlace then return end
        if not widget.Enabled then
            localSetupUser,pendingCreation=nil,nil
        end
    end
    lastUniverse, lastPlace = universe, place
    refreshPlaceName(place)
    if (universe == 0) ~= (place == 0) then
        widget.Enabled = true
        page(tr("Waiting for Studio","Menunggu Studio"))
        row(tr("Setup continues automatically when both the experience ID and place ID are available.",
            "Penyiapan berlanjut otomatis saat ID experience dan ID place tersedia."))
        dismissButton(tr("Cancel","Batal"))
        return
    end
    local ok, message = pcall(show)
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
-- Dismissing the panel never grants a lease. show() checks it again on reopen.
widget:BindToClose(close)
local universeChanged = game:GetPropertyChangedSignal("GameId"):Connect(schedule)
local placeChanged = game:GetPropertyChangedSignal("PlaceId"):Connect(schedule)
plugin.Unloading:Once(function()
    unloaded = true
    themeChanged:Disconnect()
    footerResized:Disconnect()
    widget:BindToClose()
    companionLease=nil
    click:Disconnect()
    universeChanged:Disconnect()
    placeChanged:Disconnect()
end)
schedule()
