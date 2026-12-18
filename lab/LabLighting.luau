--!strict
-- LabLighting: the Asset Lab's two lighting presets. Lighting is global, so only one is on at a time.
--   Studio  -> night outside; the closed studio room is lit only by its own softboxes (neutral, no tint)
--   Outdoor -> late-afternoon Beverly Hills sun, the same values as the main map (tools/BuildBeverlyHills.luau)
local Lighting = game:GetService("Lighting")

local LabLighting = {}

LabLighting.Presets = { "Studio", "Outdoor" }

local function effect(className: string, name: string): any
	local e = Lighting:FindFirstChild(name) or Instance.new(className)
	e.Name = name
	e.Parent = Lighting
	return e
end

local function setStudioLights(on: boolean)
	local lab = workspace:FindFirstChild("AssetLab")
	local lights = lab and lab:FindFirstChild("Studio") and lab.Studio:FindFirstChild("Lights")
	if not lights then
		return
	end
	for _, d in lights:GetDescendants() do
		if d:IsA("Light") then
			d.Enabled = on
		end
	end
end

function LabLighting.apply(preset: string)
	local atmosphere = effect("Atmosphere", "LabAtmosphere")
	local cc = effect("ColorCorrectionEffect", "LabColorCorrection")
	local bloom = effect("BloomEffect", "LabBloom")
	-- the baseplate template's own effects would tint both presets
	for _, name in { "Atmosphere", "Bloom", "SunRays", "DepthOfField" } do
		local stock = Lighting:FindFirstChild(name)
		if stock and stock:IsA("PostEffect") then
			stock.Enabled = false
		elseif stock and stock:IsA("Atmosphere") then
			stock:Destroy()
		end
	end
	Lighting.GlobalShadows = true
	if preset == "Studio" then
		Lighting.ClockTime = 0
		Lighting.Brightness = 0
		Lighting.Ambient = Color3.fromRGB(78, 78, 80)
		Lighting.OutdoorAmbient = Color3.fromRGB(78, 78, 80)
		Lighting.EnvironmentDiffuseScale = 0
		Lighting.EnvironmentSpecularScale = 0.4
		atmosphere.Density = 0
		atmosphere.Haze = 0
		atmosphere.Glare = 0
		cc.Saturation, cc.Contrast, cc.TintColor = 0, 0.04, Color3.new(1, 1, 1)
		bloom.Intensity, bloom.Size, bloom.Threshold = 0.2, 18, 2
		setStudioLights(true)
	elseif preset == "Outdoor" then
		Lighting.ClockTime = 16.6
		Lighting.Brightness = 2.6
		Lighting.Ambient = Color3.fromRGB(70, 66, 62)
		Lighting.OutdoorAmbient = Color3.fromRGB(140, 128, 118)
		Lighting.EnvironmentDiffuseScale = 0.6
		Lighting.EnvironmentSpecularScale = 0.6
		atmosphere.Density, atmosphere.Offset = 0.28, 0.15
		atmosphere.Color, atmosphere.Decay = Color3.fromRGB(230, 205, 175), Color3.fromRGB(150, 120, 110)
		atmosphere.Glare, atmosphere.Haze = 0.3, 1.4
		cc.Saturation, cc.Contrast, cc.TintColor = 0.08, 0.06, Color3.fromRGB(255, 248, 238)
		bloom.Intensity, bloom.Size, bloom.Threshold = 0.35, 22, 1.6
		setStudioLights(false)
	else
		error("unknown lighting preset: " .. preset)
	end
	Lighting:SetAttribute("LabPreset", preset)
end

return LabLighting
