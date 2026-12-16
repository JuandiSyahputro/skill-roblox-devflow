-- Minimal non-replicating tree for running the production module under the Luau CLI.
local methods = {}
local Instance = {}
function Instance.new(class)
    return setmetatable({_class=class, _attrs={}, _children={}}, {
        __index = function(self, key)
            if methods[key] then return methods[key] end
            for _, child in self._children do
                if child.Name == key then return child end
            end
        end,
        __newindex = function(self, key, value)
            if key == "Parent" and value then table.insert(value._children,self) end
            rawset(self,key,value)
        end,
    })
end
function methods:IsA(class) return class == self._class end
function methods:GetChildren() return self._children end
function methods:GetAttributes() return self._attrs end
function methods:GetAttribute(key) return self._attrs[key] end
function methods:SetAttribute(key,value) self._attrs[key] = value end
function methods:GetDescendants()
    local all = {}
    for _,child in self._children do
        table.insert(all,child)
        for _,desc in child:GetDescendants() do table.insert(all,desc) end
    end
    return all
end
local Project = (function()
-- INSERT_PROJECT
end)()

local storage = Instance.new("Folder")
assert(Project.isLocal(0,0))
assert(not Project.isLocal(0,202) and not Project.isLocal(101,0))
assert(not Project.isLocal(101,202))
assert(not pcall(Project.create,storage,0,0,"SINGLE",false))
assert(#storage:GetChildren()==0)
assert(not pcall(Project.create,storage,0,202,"ALPHA",false))
local root = Project.create(storage,101,202,"ALPHA",false)
assert(not pcall(Project.create,storage,101,202,"ALPHA",false))
assert(not pcall(Project.inspect,storage,101,203))
assert(Project.inspect(storage,101,202) == root)
assert(Project.bump("1.2.3","patch") == "1.2.4")
assert(Project.bump("1.2.3","minor") == "1.3.0")
assert(Project.bump("1.2.3","major") == "2.0.0")
assert(not pcall(Project.bump,"1.02.3","patch"))
local req = {universe=101, place=202, environment="ALPHA", base="0.0.0", kind="minor",
    previousHandover="", handover="First", summary=string.rep("Long title ",10), details="tested"}
assert(not pcall(Project.record,root,req,303,"Example","UTC"))
req.verified = true
assert(root.Configuration:GetAttribute("RequireVersionConfirmation")==true)
assert(not pcall(Project.record,root,req,303,"Example","UTC"))
req.scopeDigest,req.versionApproval = string.rep("a",64),string.rep("b",64)
req.noteTopic,req.changeRecord,req.description = "Rewards",'[{"summary":"Added rewards"}]',"Added\n- Added rewards"
root.Memory.Architecture.Value = "Existing team notes"
req.previousArchitecture,req.architectureNote = "", "Queue owns countdown state."
assert(not pcall(Project.record,root,req,303,"Example","UTC"))
assert(root:GetAttribute("CurrentVersion")=="0.0.0" and #root.Versions:GetChildren()==0)
req.previousArchitecture = "Existing team notes"
local first = Project.record(root,req,303,"Example","UTC")
assert(Project.snapshot(root).memory.Architecture.text=="Existing team notes\nQueue owns countdown state.")
req.previousArchitecture,req.architectureNote = nil,nil
assert(#first.title<=48 and first.autoSave and first.version=="0.1.0")
assert(first.title=="[ALPHA] v0.1.0 Rewards @Example")
assert(root.Versions["v0.1.0"]:GetAttribute("VersionApproval")==req.versionApproval)
assert(root.Versions["v0.1.0"].ReleaseNotes.Value==first.description and first.description:find("@Example"))
local current = Project.currentRecord(root,303)
assert(current.linked and current.base=="0.0.0" and current.scopeDigest==req.scopeDigest)
assert(not Project.currentRecord(root,304).linked)
local entry = root.Versions["v0.1.0"].SourceEntry.Value
entry.Name = "wrong-version"
assert(not pcall(Project.currentRecord,root,303))
assert(not pcall(Project.snapshot,root))
entry.Name = "v0.1.0"
local history = Project.history(root,{JSONDecode=function(_,json)
    assert(json==req.changeRecord)
    return {{summary="Added rewards"}}
end})
assert(history.entries[1].userId==303 and history.entries[1].base=="0.0.0")
assert(history.entries[1].changes[1].summary=="Added rewards")
assert(not pcall(Project.record,root,req,303,"Example","UTC"))
req.base = first.version
assert(not pcall(Project.record,root,req,303,"Example","UTC"))
req.previousHandover = "First"
assert(not pcall(Project.record,root,req,304,"Example","UTC"))
Project.record(root,req,303,"Renamed","UTC")
assert(#root.Changelog:GetChildren()==1 and #root.Changelog.User_Renamed:GetChildren()==2)
assert(root.Versions["v0.1.0"].SourceEntry.Value.Parent == root.Changelog.User_Renamed)
assert(Project.snapshot(root).version=="0.2.0")
root.Name = "DevFlow"
assert(not pcall(Project.create,storage,101,202,"ALPHA",false))
assert(not pcall(Project.inspect,storage,101,202))
local _,_,prior = Project.inspect(storage,101,202,true)
assert(prior==root and root.Name=="DevFlow")
assert(not pcall(Project.upgrade,storage,101,202,prior,"0.1.0","ALPHA"))
assert(not pcall(Project.upgrade,storage,101,203,prior,"0.2.0","ALPHA"))
assert(Project.upgrade(storage,101,202,prior,"0.2.0","ALPHA")==root)
assert(storage.SkillRobloxDevFlow==root and Project.snapshot(root).version=="0.2.0")
assert(root.Versions["v0.1.0"].SourceEntry.Value.Parent == root.Changelog.User_Renamed)
assert(not pcall(Project.upgrade,storage,101,202,prior,"0.2.0","ALPHA"))
local prod = Project.create(Instance.new("Folder"),101,204,"PRODUCTION",false)
assert(not prod.Configuration:GetAttribute("AutoCommitScripts"))
prod.Configuration:SetAttribute("AutoSaveWithNotes",true)
req.place,req.environment,req.base,req.previousHandover = 204,"PRODUCTION","0.0.0",""
assert(not Project.record(prod,req,303,"Example","UTC").autoSave)

local beta = Project.create(Instance.new("Folder"),101,205,"BETA",false)
local hash = string.rep("a",64)
local promotion = {version="0.4.2",sourceDigest=hash,source={101,202},approval=hash,backup=hash,
    contributors='["Example"]',flags=table.clone(beta.Configuration:GetAttributes()),prior=""}
local move = {promotion=promotion,universe=101,place=205,environment="BETA",verified=true,
    previousHandover="",handover="",base="0.0.0",summary="[BETA] v0.4.2 Queue",details="Queue",
    description="Added queue",changeRecord=req.changeRecord}
beta.Configuration:SetAttribute("AutoSaveWithNotes",false)
assert(not pcall(Project.record,beta,move,303,"Example","UTC"))
assert(#beta.Versions:GetChildren()==0)
beta.Configuration:SetAttribute("AutoSaveWithNotes",true)
move.handover="Promotion verified"
local promoted = Project.record(beta,move,303,"Example","UTC")
assert(promoted.title==move.summary and promoted.version=="0.4.2" and promoted.description==move.description)
assert(beta.Versions["v0.4.2"]:GetAttribute("SourceDigest")==hash)
assert(not pcall(Project.record,beta,move,303,"Example","UTC"))
assert(beta:GetAttribute("PlaceId")==205 and beta:GetAttribute("Environment")=="BETA")

local old = Instance.new("Folder")
local function folder(parent,name)
    local child = Instance.new("Folder")
    child.Name,child.Parent = name,parent
    return child
end
local legacy = folder(folder(folder(old,"AI"),"Environments"),"BETA")
legacy:SetAttribute("UniverseId",101)
legacy:SetAttribute("PlaceId",202)
legacy:SetAttribute("CurrentVersion","2.4.1")
assert(not pcall(Project.create,old,101,202,"BETA",false))
local adopted = Project.create(old,101,202,"BETA",true)
assert(adopted.LegacyProfile.Value==legacy and adopted:GetAttribute("CurrentVersion")=="2.4.1")
assert(not adopted.Configuration:GetAttribute("AutoCommitScripts"))
print("PASS: project setup, isolation, versions, conflict, identity, production and migration")
