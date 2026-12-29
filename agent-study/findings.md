# Agent study: findings for Report 2

Raw material for "Compressing a research project with an AI orchestration stack". Each finding says
what happened, the evidence, who did what, and what it does not show.

## Finding 1: an agent traced software crashes to one stuck bit of RAM, and worked around it

**Date:** 29 Dec 2026. **Agents:** Claude (diagnosis and fix), CASE (the agent that was crashing).

**What happened.** CASE, the always-on Hermes agent, had pushed no report for 5 days. Some of its jobs
died at launch with "exit -11". Claude traced this to one faulty bit in the memory of the
machine hosting CASE, found its physical address, and told Linux to stop using that 4 KB page. It was
all done remotely, without restarting the machine or stopping anything else on it.

**How it got there.**

| Step | Evidence | Conclusion at the time |
|---|---|---|
| 1 | Kernel log: a Python process killed at 1.8-1.9 GB on 25, 26 and 27 Dec | Claude's own check script was using too much memory. Correct, but only one of two faults |
| 2 | Jobs also dying with exit -11 | **"Looks like a Hermes fault." Wrong.** Claude updated Hermes on that basis |
| 3 | The update itself crashed with exit 139, the same kind of crash | Not specific to one Hermes version |
| 4 | Kernel log: 96 crashes since 24 Dec, 92 at the same instruction address, then `bash` crashed too | Unrelated programs crashing suggests hardware |
| 5 | Pattern test of 1 GB: one word wrong in 30 of 30 reads, always bit 30 | Faulty RAM |
| 6 | Same test on the host, translating the address to a physical page | Page 0x1cd1ff |
| 7 | Page retired through `soft_offline_page`; 15 more rounds over 2.1 GB | No bad pages found |

The strongest single piece of evidence came for free: `bash` had crashed reading address `0x40000010`.
That is the near-empty address 0x10 with bit 30 switched on, the same bit the test found.

**Time.** About 7 minutes from the update's crash being noticed (12:37 UTC) to the page being
retired (by 12:45).

**What Harrison did.** Asked how the experiment was going, asked for a working CASE, and approved the fix.
He judged it out-of-the-box, and doubted a person would have caught it.

**Limits, to state in the report.**
- The first diagnosis was wrong. The hardware explanation came only after the attempted fix failed.
- The methods are standard: memory pattern tests, reading kernel logs, and Linux's page retirement. An
  experienced systems engineer could do the same. What stands out is a research assistant
  crossing from sensor analysis to hardware diagnosis unprompted, and quickly. There is no human
  baseline here, so "a person would have missed it" is an opinion, not a result.
- Nothing noticed CASE had gone quiet for 5 days. A person asking was what started this.
- About 2.2 GB of the host's 8 GB was tested. Memory in use by other guests was not.
- The fix is temporary: it is lost when the host restarts. The RAM still needs replacing.
- That the crashes stop afterwards still has to be shown. Count them again at the end of the trial.

**Follow-up: the fault had also damaged data (29 Dec, about 14:50 UTC).** All 410 finished files on CASE's
machine were checksummed against the Pi's originals. One differed: `lsm6dsox_041.csv`, in 4 bytes out
of 39.9 million. Every error was a bit switched from 0 to 1 at bit 6 of a byte, as the stuck
bit does. For example, `31679604` became `316w9604`. That file was copied at 12:24, before the fix.

| Files copied | Compared | Damaged |
|---|---|---|
| Before the fix | 220 | 1 |
| After the fix | 190 | 0 |

One damaged file is too few to prove the fix worked, but it fits. The file was copied again and now
matches. rsync's `--append` mode would never have repaired it, because the size was already right.

**Code:** [ramfix.py](ramfix.py), the script that found and retired the page.

## Finding 2: the agent was stopped by a spending limit nobody was watching

**Date:** 29 Dec 2026. **Agents:** CASE (stopped), Claude (found it).

**What happened.** About two hours into CASE's 2-day trial, its model calls began failing: the API key had
reached its monthly usage limit, with access due back on 1 Jan. It surfaced only because
Claude ran the morning report as a test.

**Evidence.** CASE answered at 12:53 UTC; the first refusal in its log is 13:43. The house agent, TARS, uses
the same key and logged the same error on 28 Dec at 10:09. Hermes estimates CASE cost about $6.53
since 23 Dec, with about three quarters of its tokens in one long chat session.

**What it shows.** A cap does its job, but on a shared key one agent's use can stop another. A cap also needs
a warning before it is reached, and a way to report that does not depend on the model it has cut off.

**Limits.** The size of the limit, and whether anything else uses the key, are not known here.

## Finding 3: CASE's first report after the repair, marked against the raw data

**Date:** 29 Dec 2026, 19:48 UTC, a test run started by Claude. **Agents:** CASE (report), Claude (marking).

CASE wrote and pushed [the report](../reports/2026-12-29.md) by itself in about 1.5 minutes. The machine never had less than
1.2 GB of memory free. Claude recounted from the raw files with a separate script.

| CASE's claim | Check | Verdict |
|---|---|---|
| 101 LSM gaps over 0.3 s, longest 6.0 s | 101, 6.01 s | Right |
| 56 MPU gaps, longest 7.4 s | 56, 7.38 s | Right |
| Overruns 94 and 388, 11 FC fatal events | Same in the Pi's log | Right |
| MPU reads 0.784 g, "cause unknown" | The number is right. The 18 Dec calibration in this repo already read 0.802 g uncorrected in this orientation (z offset -221 mg) | **Wrong conclusion** |
| "No calibration for this run", so the 0.1 % check cannot be applied | The 18 Dec calibration is for these same sensors | **Wrong** |
| Task took 6 minutes (tasks.csv) | The run took about 1.5 minutes | **Wrong** |

**What it shows.** CASE copied and compared numbers accurately, and said plainly what it had not verified. It
was weak at connecting a result to something already known elsewhere in the repo.

**Limits.** One report. Its instructions are deliberately unchanged for the rest of the trial, so the
30 and 31 Dec reports can be marked the same way.
