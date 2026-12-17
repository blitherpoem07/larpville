--!strict
-- Pure job-shift rules. A shift lives in server memory only (it ends on leave);
-- cooldowns persist in data.JobCooldowns as Unix times so rejoining does not reset them.
-- Every step is checked on the server: distance to the target and a minimum time,
-- so prompts fired from afar or teleporting between targets earn nothing.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Progression = require(ReplicatedStorage.Shared.Progression)

local Shift = {}

export type Step = { Name: string, Target: Vector3, MinSeconds: number }
export type Task = { Steps: { Step }, Index: number, StepStartedAt: number }
export type State = { JobId: string, StartedAt: number, TasksDone: number, Earned: number, Task: Task? }

-- Returns ok, reason ("rank" | "cooldown"), secondsLeft.
function Shift.canStart(data: any, job: any, nowEpoch: number): (boolean, string?, number?)
	if Progression.rankForXP(data.LarpXP) < job.RequiredRank then
		return false, "rank", nil
	end
	local untilTime = if type(data.JobCooldowns) == "table" then data.JobCooldowns[job.Id] else nil
	if type(untilTime) == "number" and nowEpoch < untilTime then
		return false, "cooldown", math.ceil(untilTime - nowEpoch)
	end
	return true, nil, nil
end

function Shift.new(job: any, now: number): State
	return { JobId = job.Id, StartedAt = now, TasksDone = 0, Earned = 0, Task = nil }
end

function Shift.assign(shift: State, steps: { Step }, now: number)
	shift.Task = { Steps = steps, Index = 1, StepStartedAt = now }
end

function Shift.currentStep(shift: State): Step?
	local task = shift.Task
	return if task then task.Steps[task.Index] else nil
end

-- Returns status ("rejected" | "next" | "done"), reason, pay ({ Cash, XP } on "done").
function Shift.advance(shift: State, job: any, now: number, position: Vector3): (string, string?, any)
	local task = shift.Task
	if not task then
		return "rejected", "no_task", nil
	end
	local step = task.Steps[task.Index]
	local distance = (position - step.Target).Magnitude
	if not (distance <= job.ReachDistance) then -- also false for NaN
		return "rejected", "too_far", nil
	end
	if now - task.StepStartedAt < step.MinSeconds then
		return "rejected", "too_fast", nil
	end
	if task.Index < #task.Steps then
		task.Index += 1
		task.StepStartedAt = now
		return "next", nil, nil
	end
	shift.Task = nil
	shift.TasksDone += 1
	shift.Earned += job.PayPerTask
	return "done", nil, { Cash = job.PayPerTask, XP = job.XPPerTask }
end

function Shift.isFull(shift: State, job: any): boolean
	return shift.TasksDone >= job.MaxTasksPerShift
end

function Shift.finish(data: any, job: any, nowEpoch: number, fired: boolean)
	if type(data.JobCooldowns) ~= "table" then
		data.JobCooldowns = {}
	end
	data.JobCooldowns[job.Id] = nowEpoch + (if fired then job.FiredCooldownSeconds else job.CooldownSeconds)
end

return table.freeze(Shift)
