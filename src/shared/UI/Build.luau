--!strict
-- Small UI construction helpers shared by client controllers. Client use only.
local Theme = require(script.Parent.Theme)

local Build = {}

function Build.make(className: string, props: { [string]: any }, children: { Instance }?): any
	local inst = Instance.new(className)
	for k, v in props do
		(inst :: any)[k] = v
	end
	for _, child in children or {} do
		child.Parent = inst
	end
	return inst
end

function Build.corner(radius: UDim): UICorner
	return Build.make("UICorner", { CornerRadius = radius })
end

function Build.stroke(color: Color3, transparency: number, thickness: number?): UIStroke
	return Build.make("UIStroke", {
		Color = color,
		Transparency = transparency,
		Thickness = thickness or 1,
		ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
	})
end

function Build.text(props: { [string]: any }): TextLabel
	local base: { [string]: any } = {
		BackgroundTransparency = 1,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextColor3 = Theme.Color.White,
		FontFace = Theme.Font.Body,
		TextSize = 14,
		TextTruncate = Enum.TextTruncate.AtEnd,
	}
	for k, v in props do
		base[k] = v
	end
	return Build.make("TextLabel", base)
end

function Build.padding(px: number): UIPadding
	local p = UDim.new(0, px)
	return Build.make("UIPadding", { PaddingLeft = p, PaddingRight = p, PaddingTop = p, PaddingBottom = p })
end

return table.freeze(Build)
