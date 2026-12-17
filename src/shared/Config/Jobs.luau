--!strict
-- Job tuning. Data only. Pay and XP are per completed task; the server pays, never the client.
export type Job = {
	Id: string,
	Name: string,
	LocationId: string, -- where the shift starts
	RequiredRank: number,
	PayPerTask: number,
	XPPerTask: number,
	MaxTasksPerShift: number,
	CooldownSeconds: number, -- after a normal shift end
	FiredCooldownSeconds: number, -- after getting caught LARPing on the job
	ReachDistance: number, -- server check, studs from a task target
	MinStepFactor: number, -- minimum step time = walk time at 16 studs/s times this
	MaxShiftRadius: number, -- walking this far from the stand ends the shift
}

local LIST: { Job } = {
	{
		Id = "valet",
		Name = "Valet",
		LocationId = "bh_valet",
		RequiredRank = 1,
		PayPerTask = 45,
		XPPerTask = 12,
		MaxTasksPerShift = 6,
		CooldownSeconds = 20,
		FiredCooldownSeconds = 180,
		ReachDistance = 14,
		MinStepFactor = 0.5,
		MaxShiftRadius = 260,
	},
}

local BY_ID: { [string]: Job } = {}
for _, job in LIST do
	BY_ID[job.Id] = table.freeze(job)
end

return table.freeze({ List = table.freeze(LIST), ById = table.freeze(BY_ID) })
