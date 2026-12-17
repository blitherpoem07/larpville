--!strict
-- MAYBACHS BOUNCING visual tokens. One palette, one type scale, one motion curve.
-- Black / charcoal / silver with gold accents.
local Theme = {
	Color = {
		Black = Color3.fromRGB(8, 8, 10),
		Charcoal = Color3.fromRGB(22, 22, 26),
		Graphite = Color3.fromRGB(38, 38, 44),
		Silver = Color3.fromRGB(196, 198, 204),
		SilverDim = Color3.fromRGB(128, 130, 138),
		White = Color3.fromRGB(245, 245, 247),
		Gold = Color3.fromRGB(212, 175, 95),
		GoldBright = Color3.fromRGB(240, 208, 130),
		Danger = Color3.fromRGB(214, 92, 92),
	},
	Font = {
		Display = Font.new("rbxasset://fonts/families/Montserrat.json", Enum.FontWeight.Bold),
		Heavy = Font.new("rbxasset://fonts/families/Montserrat.json", Enum.FontWeight.ExtraBold),
		Body = Font.new("rbxasset://fonts/families/Montserrat.json", Enum.FontWeight.Medium),
		Label = Font.new("rbxasset://fonts/families/Montserrat.json", Enum.FontWeight.SemiBold),
	},
	Radius = {
		Card = UDim.new(0, 14),
		Pill = UDim.new(1, 0),
	},
	Transparency = {
		Glass = 0.18,
	},
	Motion = {
		Fast = TweenInfo.new(0.18, Enum.EasingStyle.Quint, Enum.EasingDirection.Out),
		Base = TweenInfo.new(0.32, Enum.EasingStyle.Quint, Enum.EasingDirection.Out),
		Slow = TweenInfo.new(0.6, Enum.EasingStyle.Quint, Enum.EasingDirection.Out),
	},
}

return table.freeze(Theme)
