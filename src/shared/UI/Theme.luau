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
		-- Design system v1 (vault: "UI Design System"). The phone uses these.
		Ink = Color3.fromRGB(11, 11, 13),
		Surface = Color3.fromRGB(22, 22, 26),
		Raised = Color3.fromRGB(34, 34, 40),
		Text = Color3.fromRGB(243, 239, 232),
		TextDim = Color3.fromRGB(169, 164, 155),
		TextFaint = Color3.fromRGB(110, 106, 99),
		Champagne = Color3.fromRGB(201, 169, 110),
		ChampagneBright = Color3.fromRGB(227, 200, 142),
		Confirm = Color3.fromRGB(63, 174, 106),
		Cancel = Color3.fromRGB(217, 83, 79),
	},
	Font = {
		Display = Font.new("rbxasset://fonts/families/Montserrat.json", Enum.FontWeight.Bold),
		Heavy = Font.new("rbxasset://fonts/families/Montserrat.json", Enum.FontWeight.ExtraBold),
		Body = Font.new("rbxasset://fonts/families/Montserrat.json", Enum.FontWeight.Medium),
		Label = Font.new("rbxasset://fonts/families/Montserrat.json", Enum.FontWeight.SemiBold),
		Medium = Font.new("rbxasset://fonts/families/Montserrat.json", Enum.FontWeight.Medium),
		-- Serif display (brand, titles, clock), as in the phone concept.
		Serif = Font.new("rbxasset://fonts/families/Merriweather.json", Enum.FontWeight.Regular),
		SerifLight = Font.new("rbxasset://fonts/families/Merriweather.json", Enum.FontWeight.Light),
		SerifItalic = Font.new(
			"rbxasset://fonts/families/Merriweather.json",
			Enum.FontWeight.Regular,
			Enum.FontStyle.Italic
		),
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
		Press = TweenInfo.new(0.12, Enum.EasingStyle.Quint, Enum.EasingDirection.Out),
		PhoneOpen = TweenInfo.new(0.42, Enum.EasingStyle.Quint, Enum.EasingDirection.Out),
		PhoneClose = TweenInfo.new(0.3, Enum.EasingStyle.Quint, Enum.EasingDirection.In),
		AppOpen = TweenInfo.new(0.32, Enum.EasingStyle.Quint, Enum.EasingDirection.Out),
		AppClose = TweenInfo.new(0.26, Enum.EasingStyle.Quint, Enum.EasingDirection.Out),
	},
}

return table.freeze(Theme)
