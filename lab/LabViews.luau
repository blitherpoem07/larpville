--!strict
-- LabViews: the fixed review cameras, framed on any model's bounding box. Front is the model's -Z,
-- the house convention for every vehicle (Blender -Y). The builder places the camera rig with this
-- and LabCamera uses it in Play, so both always show the same seven shots.
local LabViews = {}

-- Direction from the subject to the camera, in the subject's own frame.
LabViews.Order = { "Front", "Rear", "Left", "Right", "Top", "FrontThreeQuarter", "RearThreeQuarter" }
LabViews.Directions = {
	Front = Vector3.new(0, 0.12, -1),
	Rear = Vector3.new(0, 0.12, 1),
	Left = Vector3.new(-1, 0.1, 0),
	Right = Vector3.new(1, 0.1, 0),
	Top = Vector3.new(0, 1, 0),
	FrontThreeQuarter = Vector3.new(-0.75, 0.28, -0.75),
	RearThreeQuarter = Vector3.new(0.75, 0.28, 0.75),
}

-- Distance at which a sphere around the box fills the frame (fov in degrees, vertical).
function LabViews.distance(size: Vector3, fov: number): number
	return (size.Magnitude / 2) / math.tan(math.rad(fov) / 2) * 1.45
end

function LabViews.cframe(name: string, boxCf: CFrame, size: Vector3, fov: number): CFrame
	local dir = LabViews.Directions[name]
	assert(dir, "unknown view: " .. name)
	local center = boxCf.Position
	local pos = center + boxCf:VectorToWorldSpace(dir.Unit) * LabViews.distance(size, fov)
	-- straight down has no usable up vector, so Top keeps the nose at the top of the frame
	local up = if name == "Top" then boxCf.LookVector else Vector3.yAxis
	return CFrame.lookAt(pos, center, up)
end

return LabViews
