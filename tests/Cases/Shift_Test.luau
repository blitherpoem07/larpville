-- Tests for ServerScriptService.Server.Domain.Shift (job shifts: start rules, steps, pay, cooldowns).
return function(t)
	local Shift = require(game:GetService("ServerScriptService").Server.Domain.Shift)
	local expect = t.expect

	local JOB = {
		Id = "test_job",
		RequiredRank = 1,
		PayPerTask = 40,
		XPPerTask = 10,
		MaxTasksPerShift = 2,
		CooldownSeconds = 30,
		FiredCooldownSeconds = 300,
		ReachDistance = 10,
	}

	local function twoSteps()
		return {
			{ Name = "pickup", Target = Vector3.new(0, 0, 0), MinSeconds = 0 },
			{ Name = "park", Target = Vector3.new(100, 0, 0), MinSeconds = 5 },
		}
	end

	-- A fresh player can start.
	t.test("canStart allows a player with no cooldown", function()
		expect.truthy((Shift.canStart({ LarpXP = 0, JobCooldowns = {} }, JOB, 1000)))
	end)

	-- Rank gate uses LARP XP.
	t.test("canStart refuses below the required rank", function()
		local job = table.clone(JOB)
		job.RequiredRank = 3
		local ok, reason = Shift.canStart({ LarpXP = 0, JobCooldowns = {} }, job, 1000)
		expect.falsy(ok)
		expect.equal(reason, "rank")
	end)

	-- Cooldown blocks until it expires.
	t.test("canStart refuses during cooldown and reports seconds left", function()
		local ok, reason, wait = Shift.canStart({ LarpXP = 0, JobCooldowns = { test_job = 1030 } }, JOB, 1000)
		expect.falsy(ok)
		expect.equal(reason, "cooldown")
		expect.equal(wait, 30)
		expect.truthy((Shift.canStart({ LarpXP = 0, JobCooldowns = { test_job = 1030 } }, JOB, 1030)))
	end)

	-- Old profiles without the table still work.
	t.test("canStart treats a missing JobCooldowns table as no cooldown", function()
		expect.truthy((Shift.canStart({ LarpXP = 0 }, JOB, 1000)))
	end)

	-- Steps advance in order and the last one pays.
	t.test("advance walks the steps and pays on the last", function()
		local shift = Shift.new(JOB, 0)
		Shift.assign(shift, twoSteps(), 0)
		local status = Shift.advance(shift, JOB, 1, Vector3.new(3, 0, 0))
		expect.equal(status, "next")
		local status2, _, pay = Shift.advance(shift, JOB, 10, Vector3.new(100, 0, 4))
		expect.equal(status2, "done")
		expect.equal(pay.Cash, 40)
		expect.equal(pay.XP, 10)
		expect.equal(shift.TasksDone, 1)
		expect.equal(shift.Earned, 40)
		expect.equal(shift.Task, nil)
	end)

	-- Server-side distance check (prompts alone are not trusted).
	t.test("advance rejects a player who is too far from the target", function()
		local shift = Shift.new(JOB, 0)
		Shift.assign(shift, twoSteps(), 0)
		local status, reason = Shift.advance(shift, JOB, 1, Vector3.new(50, 0, 0))
		expect.equal(status, "rejected")
		expect.equal(reason, "too_far")
		expect.equal(shift.Task.Index, 1)
	end)

	-- Minimum step time defeats teleporting between targets.
	t.test("advance rejects a step finished faster than its minimum time", function()
		local shift = Shift.new(JOB, 0)
		Shift.assign(shift, twoSteps(), 0)
		Shift.advance(shift, JOB, 1, Vector3.new(0, 0, 0))
		local status, reason = Shift.advance(shift, JOB, 3, Vector3.new(100, 0, 0))
		expect.equal(status, "rejected")
		expect.equal(reason, "too_fast")
	end)

	-- Nothing to do without a task.
	t.test("advance without a task is rejected", function()
		local shift = Shift.new(JOB, 0)
		local status, reason = Shift.advance(shift, JOB, 1, Vector3.zero)
		expect.equal(status, "rejected")
		expect.equal(reason, "no_task")
	end)

	-- NaN positions never count as in reach.
	t.test("advance rejects a NaN position", function()
		local shift = Shift.new(JOB, 0)
		Shift.assign(shift, twoSteps(), 0)
		local status = Shift.advance(shift, JOB, 1, Vector3.new(0 / 0, 0, 0))
		expect.equal(status, "rejected")
	end)

	-- Shift is full after MaxTasksPerShift.
	t.test("isFull after the max number of tasks", function()
		local shift = Shift.new(JOB, 0)
		for i = 1, 2 do
			expect.falsy(Shift.isFull(shift, JOB))
			Shift.assign(shift, { { Name = "only", Target = Vector3.zero, MinSeconds = 0 } }, i * 10)
			expect.equal((Shift.advance(shift, JOB, i * 10 + 1, Vector3.zero)), "done")
		end
		expect.truthy(Shift.isFull(shift, JOB))
	end)

	-- Finishing sets the normal or the fired cooldown.
	t.test("finish sets the normal cooldown, or the longer one when fired", function()
		local data = { JobCooldowns = {} }
		Shift.finish(data, JOB, 1000, false)
		expect.equal(data.JobCooldowns.test_job, 1030)
		Shift.finish(data, JOB, 1000, true)
		expect.equal(data.JobCooldowns.test_job, 1300)
	end)
end
