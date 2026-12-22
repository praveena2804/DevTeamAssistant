# DevTeam AI — Development Progress

**Run 1 — Part A**

I created the basic application settings. The application now checks its settings before it starts, refuses unknown or unsafe settings, and has a low-memory mode for this laptop.

**Run 2 — Part A**

I added the logging system. The application now records what happens, links related actions together, and hides passwords and secret keys in its logs.

**Run 3 — Part A**

I created the database and its backup. The application can now store information and makes a backup copy before it changes the database layout.

**Run 4 — Part A**

I built a basic back office (API) and web page that talk to each other. The page shows whether the system is healthy. This is only a shell; it does no real work yet.

**Run 5 — Part A**

I added setup scripts, a computer health check, automatic tests, and security scans. All tests passed on this laptop. GitHub's online checks could not be run because Git use is not allowed yet.

**Run 6 — Part A**

I measured how fast four small AI models run on this laptop. The first attempt was unfair to the models, so I kept it marked as invalid and ran it again; all four then passed. No model has been chosen yet; that is your decision.

**Run 7 — Planning only**

No development changes were made. I checked how AI models will be chosen for each task (not built yet) and wrote the plan for Part B.

**Run 8 — Tracker only**

No development changes were made. I simplified this progress page.

**Run 9 — Part B**

I saved Part A as the first version in your local Git history, then built the project "front door". You can now create projects, upload BRDs (PDF, Word, text or Markdown), and read the extracted text, where every piece shows the page, section and paragraph it came from. Damaged, locked, disguised or oversized files are refused with a plain explanation while the good files go through. Only someone with the local key on this computer can use it, each project's files are kept apart, and every action, including refused ones, is written to a log that cannot be changed. All tests passed. Very large PDFs (300 pages) take about 40 seconds to read. You haven't reviewed it yet, and there is still no AI involved.

**Run 10 — Part B release**

No new features were built. You approved Part B, so I re-ran all the tests (all passed), marked it as version 0.2.0, and saved it into the main line of your local Git history. I then wrote the plan for Part C, the safety system all agents will go through, and listed the decisions I need from you before building it.

**Run 11 — Part C planning**

No development changes were made. I recorded your Part C decisions, wrote out the full table of proposed values and limits for you to review, corrected one limit I had set too high for this laptop, and broke Part C into its four checkpoints.

**Run 12 — Part C, checkpoint C.1**

I recorded your approval of the values and limits (with 3 minutes per AI call), then built the first of Part C's four checkpoints: the fixed "forms" that every agent and part of the system must use to pass work around. These forms now refuse, on their own, paths that try to leave the project folder, an agent borrowing another agent's job, an agent claiming tests passed or approving anything, requirements the AI invented without a source, and BRD text dressed up as system instructions. I wrote attack tests for all of these, and proved each protection matters by switching it off and watching the tests catch it. All tests passed, including everything from Parts A and B. Nothing is enforced while the system runs yet; that starts in the next checkpoint, which I have not begun.

**Run 13 — Part C, checkpoint C.2**

You asked me to push everything to GitHub, but GitHub refused: the account signed in on this computer is not allowed to write to your repository, so nothing was sent. I then built the second checkpoint: the system's rulebook now decides, for every agent and every action, whether it is allowed, refuses everything not explicitly permitted, and logs each refusal; editing the rule files cannot give an agent more power than the specification allows. BRD text is now handed to the AI clearly marked as "data, not instructions", and agent answers that claim tests passed or contain secrets are rejected. Your sign-in key was moved into Windows Credential Manager: all four of your checks passed, and only then was the old key file deleted; the app and the sign-in link work as before. Along the way the tests caught and I fixed three real problems, including a place where a secret could have slipped into a log. All tests passed.

**Run 14 — Part C, checkpoint C.3**

I built the third checkpoint. Agents can now only touch files through five controlled tools (there is no way to run commands), and every file path is checked against the real disk, so tricks such as hidden shortcuts that point outside the project folder are refused. Every tool use, allowed or refused, goes into the activity log, and file changes are recorded with before-and-after fingerprints. The activity log is now tamper-evident: each entry is chained to the one before, and the Activity page shows "Log intact" (or exactly where it was broken). Your existing log entries were kept exactly as they were and are covered by the check. Your database was backed up and upgraded, and the app works as before. The tests found and I fixed one real design problem along the way. One attack test could not run on this computer because Windows does not allow it for your account; the closely related junction attack was tested and blocked. All other tests passed.

**Run 15 — Part C, checkpoint C.4**

I built the last checkpoint of Part C. Every agent now has spending limits (time, AI usage, number of attempts and tool uses) that are checked before each step, and work stops cleanly when a limit is reached. Approvals can only be given by a person with the right role, are tied to one exact version of the specification, and fake or reused approvals are refused. The AI connection is now a single controlled doorway that refuses to send secrets, makes the AI handle one request at a time, and is connected only to a fake AI for testing. The ten agent folders now exist with their job descriptions but no behaviour yet, and automatic checks stop any agent code from reaching files, the network, the database or another agent directly. A short demo command shows allowed and refused actions and the tamper check. Your database was backed up and upgraded, and the app works as before. The tests found and I fixed two real problems, and showed one limit had no test, which I added. All tests passed except the one symlink test this computer cannot run.

**Run 16 — Part C final check**

No features were built or changed. I ran every check on the finished Part C: all tests (all passed except the one symlink test this computer cannot run), the code-quality checks, a security check of every outside package the project uses (no known problems), and a scan for leaked secrets (none). I checked your real database without changing it: the activity log is intact, and your sign-in key is still safely in Windows Credential Manager. I ran the demonstration and wrote the Part C completion report for your approval.

**Run 17 — Part C release**

No new features were built. You approved Part C, so I re-ran the tests and checks after marking it as version 0.3.0, and saved it into the main line of your local Git history with the Part C approval tags. Nothing was sent to GitHub, and Part D has not been started.

**Run 18 — GitHub connection**

No development changes were made. I checked the project's link to GitHub: it already points to your repository, praveena2804/DevTeamAssistant, which is still empty. The push failed again because this computer is signed in to GitHub as a different account (Praveena-ROR), so nothing was sent. Your sign-in as praveena2804 is needed before Parts A to C can be uploaded.

**Run 19 — GitHub backup and Part D plan**

No features were built. Parts A to C are now safely on GitHub: the main line and all six version and approval labels were uploaded to praveena2804/DevTeamAssistant, and I checked that GitHub matches this computer exactly. I then read the plans and the finished Part C and wrote the Part D plan, which explains how the project will move through all its stages with stand-in agents, wait for your approvals, and survive a crash or restart. Part D has not been started; the plan is waiting for your approval.

**Run 20 — Part D, step 1 (foundations)**

I uploaded the plan to GitHub and checked it matches this computer. Then I laid the groundwork for the assembly line: added the LangGraph library, wrote down the full list of workflow steps and which step may follow which, added the database tables the background worker will need (job queue, worker lock, progress events, spec versions, plans), and added rules that stop agents and lower layers from ever touching the workflow engine. A check while writing the step list found a mistake in my own plan (a "cancel" could, on paper, have led into building), which I fixed. Nothing runs yet; the stand-in agents and the workflow itself come in the next steps.

**Run 21 — Part D, step 2 (Head Agent rules and service steps; partly blocked)**

I wrote the Head Agent's planning rules as plain code with no AI: it builds a fixed task list, checks any task list and names every problem it finds (circular steps, unknown agents, writing outside allowed folders, missing requirements and more), picks the next step in the right order, and decides what happens after a failure (refusals are never retried, a failed task gets one more try, a crash is not counted as a failure). I added the service steps that are not built yet as honest stand-ins that can only say "not done", and the real step that locks the approved specification after re-checking your approval. Following your new rule, nothing can use the fake AI, and that is now enforced by a check. I also listed every library's licence, as you asked for orjson, and found a second MPL-licensed library (certifi) that has been there since Part A. The ten stand-in agents were not built: your rule needs a real AI connection, and the platform has none until Part F, so this step is blocked until you decide how to proceed.

**Run 22 — Part D, steps 2 to 5 (completed in one run)**

Following your decision, I connected the platform to the AI model that runs on this laptop (Ollama), through the existing AI gateway only, and nowhere else: it refuses any address that is not this computer and ignores proxy settings. All ten agents now do a small but genuine job with the local AI. The analyst lists the BRD's requirements with their sources, the build agents write design notes, and the documenter writes run notes from the facts only, each labelled "not built, tested or verified". I then built the full workflow with its approval stops, the background worker that runs it (it survives being killed and carries on without redoing finished work), the controls to pause, resume and cancel, and the browser pages to start a run, approve each step, watch progress live, and see the trace and history. Full runs with the real AI completed several times; one long test was spoiled because the laptop went to sleep, and I reran it. The fake AI from Part C is still used only by Part C's own tests. Nothing was pushed to GitHub, and your real database was not changed (it will be backed up and updated the next time you start the app).

**Run 23 — Part D upload and Part E plan**

I uploaded the finished Part D work to GitHub as its own branch, separate from the main line, because you have not approved Part D yet, and checked that GitHub now holds exactly the same six commits and the same version tags as this laptop. I then read the specification, roadmap, working plan and trackers again and wrote the plan for Part E: the sealed, offline Docker room where generated code will be allowed to run, and the two starter kits every generated application will begin from. No Part E code was written; the plan waits for your decisions, starting with which Docker you can use under its licence terms.

**Run 24 — Part E plan, second version**

Following your choice of the free Docker Engine inside WSL instead of Docker Desktop, and your rule that everything must be free, I reworked the Part E plan. I looked (without changing anything) at the Ubuntu system already installed in WSL on this laptop: it is ready for Docker, but Docker is not installed yet. The plan now explains how Docker will be installed from Ubuntu's own free packages, how the platform will connect to it safely using private certificates so no other program can use it, and lists every tool and library with its free licence. No Part E code was written; the plan waits for your approval.

**Run 25 — Part E plan, third version**

Following your review, I corrected the Part E plan. Licences are now handled in sensible groups: the free operating-system parts inside the containers may carry GPL licences, while the libraries that end up in generated applications must be permissive, and all of it is checked automatically. Before anything depends on them, three small trial checks will prove that the secure connection to Docker works with the locked key, that the React starter kit builds without internet, and that files move in and out of containers safely; if any of them fails, I stop and ask you. PostgreSQL is moved to Part K. I also wrote down exactly what "free only" means and where every download comes from. I recorded your Docker decision in its decision document. No Part E code was written and nothing was installed; these changes are not yet committed.

**Run 26 — Part D approved**

You approved Part D. I marked it as version 0.4.0, joined it into the main line of the project on this laptop and labelled it, as was done for Parts A to C. Nothing was uploaded to GitHub.

**Run 27 — Part E**

I built Part E, the safe place where generated code will be built and tested. Docker now runs inside the Ubuntu system on this laptop (the free version, not Docker Desktop), and the platform talks to it over a locked connection whose key is kept encrypted, with its password in Windows Credential Manager. Every build or test runs in a fresh, throw-away container with no internet, a read-only system, no administrator rights and fixed limits on memory, processor and time, and the container is deleted afterwards. Only ten fixed build and test steps can be run; there is no way to type an arbitrary command. I made two starter kits (React and plain HTML, each with a FastAPI and SQLite back end) and both passed their own tests inside the sandbox without internet. One verification was first recorded as "blocked" because the laptop was short of memory while I ran other checks at the same time; it passed when re-run on its own. The sandbox can be checked from the new Sandbox page. The project runs from Part D do not use the sandbox yet; that comes in a later part. The full test run, including a complete project run with the real AI model, found two faults that I fixed: the background worker could stop at start-up when the starter-kit folder was missing, and one long sandbox test switched Docker off and left the tests after it without Docker. I also fixed an older test that failed by chance about once in sixteen runs.

**Run 28 — Part E approved**

You asked me to finish Part E completely. I ran every check again, fixed what they found, marked Part E as version 0.5.0, joined it into the main line of the project and labelled it, and uploaded all of it to GitHub, where I checked that everything matches what was tested here.

**Run 29 — Part F planning**

I wrote the plan for Part F, which completes how the platform talks to the local AI models and adds search over the uploaded documents. I first checked what earlier parts had already built, so the plan reuses that work instead of redoing it. An independent review of the first draft found eighteen problems, including work that belongs to a later part, and I corrected all of them. The plan lists the decisions I need from you, such as approving the AI models and choosing the document-search model. No code was written and nothing was committed or uploaded.

**Run 30 — Part F**

I built Part F, which governs how the platform uses the local AI models and adds search over the uploaded documents. A settings file now says which approved model does which job; if a model runs out of memory or is too slow, the platform first gives it less text, then tries the smaller model, and if nothing fits it pauses the work safely instead of failing or calling anything outside this computer. Every model call is now recorded without its content, and the prompts live in checked files that cannot be changed silently. I added a way to score prompts against sample cases, and a check that will stop changes once a prompt needs scoring. Uploaded documents are now turned into a searchable index on this computer (a small local model plus ChromaDB), and searches only ever return the same project's own text and references. ChromaDB came with four published security warnings that concern only its server mode, which the platform never uses; you accepted it on that basis. A new Settings page shows the models and limits. Everything was tested, including runs with the real AI model, and the work was uploaded to GitHub as its own branch; it is not yet joined to the main line.

**Run 31 — Part G (planning)**

You approved Part F. I checked that all of its work was already saved on GitHub on its own branch (nothing was left behind) and did not join it to the main line, as you asked. I then wrote the plan for Part G, which will teach the platform to check a BRD's requested technologies against a fixed list of what it can really build, show a report with the share of work it can deliver, and let you decide whether to go ahead. No Part G code was written; the plan is waiting for your review.

**Run 32 — Part G**

I built Part G on its own branch. The platform now has a fixed list of the technologies it can really build, and it only counts something as buildable when its starter kit has actually passed its own tests on this machine, so on this laptop it honestly shows those kits as not yet verified. After a BRD is analysed, a new check compares the requested technologies with that list, blocks the requirements that cannot be built, offers alternatives without applying them, shows what share of the work can be delivered, and asks you to go ahead or cancel; a real run stopped at that question and recorded the decision. While demonstrating it I found and fixed a mistake in the list that cut some explanations short. I ran the whole test collection, including the slow, Docker and local-model tests, and it passed after one attempt had to be repeated because the laptop went to sleep. The branch is saved on GitHub; nothing was joined to the main line, and Part G is waiting for your review.

**Run 33 — Part G (completion)**

You accepted the two Part G design choices that were waiting for you, and I added tests that prove the "nothing can be built" rule works exactly as agreed. I tracked down the three test problems left open last time: one came from this laptop's clock being too coarse to order two quick events, one from two tests that accidentally depended on how much memory the laptop had free, and one from the web tests failing when started from a folder path written with a small "c:". All three are fixed and each fix is proven. I rebuilt everything from scratch, re-ran every test including the slow, Docker and local-model ones, and repeated the security and licence checks. Everything passed except one local-model test that the platform itself paused because the laptop was short of memory at that moment, which is the intended safety behaviour; it passed when run again. Part G is saved on GitHub and is waiting for your decision; nothing was joined to the main line.

**Run 34 — Part H implementation and G-H evaluation gate**

You approved G-G and the five outstanding design decisions, so I built Part H on its own continuation branch. The BRD Analyst now extracts the documented categories with source references, stores deterministic analysis records, renders the BRD analysis report from those records, and makes it available through a read-only API and page. The full eight-case evaluation completed: the answers were valid and correctly cited, but the completeness checklist score was zero in every case. I have not marked G-H as passed; the proposed evaluation thresholds and this checklist result need your ruling first. The focused regression and real local-model workflow passed, and the web security scan found a critical dependency issue that I fixed in its lockfile. Parts I and J remain unstarted until you approve the G-H evaluation gate. Nothing was merged into the main line or released.


**Run 35 - Part H checklist evaluation investigation (2026-12-01)**

You approved five D-12 thresholds; checklist recall ?0.70 is provisional only. I traced v4 zero recall to a checklist field that could be omitted, and found that v7 also allowed every extracted analysis section to be omitted. The v8 contract now requires the fixed checklist object and every top-level analysis array, while allowing empty arrays when the source supports no records. Expected checklist positives were expanded only where excerpts directly support them; checklist precision is now reported beside recall. The v8 run was not valid for quality decisions: 3/8 cases validated, 5 exhausted the model budget, one response was invalid JSON, and valid calls took 129.3s, 132.1s and 129.3s, over the approved 35s maximum. I corrected the CI evaluation gate so such a report fails. I am stopping at G-H; Parts I/J remain unstarted until a valid baseline supports a checklist recommendation and you approve its final threshold. No merge, tag or release was made.

**Run 36 — G-H bounded remediation and diagnostics (2026-12-02)**

Implemented the approved BRD Analyst token budget, evaluation wiring, and focused tests. The two authorized targeted case runs produced one timeout and one valid response that exceeded the 35-second limit. Measured resource use and runtime options are recorded in the diagnostic report. G-H remains pending; Parts I and J remain unstarted. No full baseline, merge, tag, or release was performed.

**Run 37 — Part H alternative-runtime investigation (2026-12-03)**

Completed a read-only review of local inference options and prepared a focused proposal. Ollama can use the existing Intel Iris Xe Vulkan device with the same model digest; a prior qualification confirmed GPU layer offload but stopped when free RAM crossed the existing safeguard, before producing cold or warm performance measurements. The proposal awaits approval. No repository configuration or evaluation data changed, no scored evaluation ran, G-H remains pending, and Parts I/J remain unstarted.


**Run 38 - Part H CPU-only validation (2026-12-03)**

I recorded the owner-approved 150-second CPU-only runtime cap and kept the prompt, schema, dataset, expected-label hash, model digest, quality thresholds and 1,933 MB free-RAM safeguard unchanged. The full eight-case baseline ran locally on Ollama 0.40.19 using `cpu_avx2`; all eight cases finished within 150 seconds (39.469-135.172 s), and minimum observed free RAM was 4,948.1 MB. Seven responses were valid; `complete-well-structured` hit the 2,048-token output ceiling and produced invalid JSON. Schema validity was 0.875 versus 1.00 required; citation validity, term recall and no-forbidden-terms were all 1.00. The gate correctly fails. The focused tests passed (42 passed), Ruff passed, and the exact CPU route and digest were recorded. G-H remains pending. Parts I/J remain unstarted pending the G-H owner gate; no prompt/schema/label changes, merge, tag or release were made.


**Run 39 - Part H output-limit diagnosis (2026-12-03)**

I reviewed the saved v9 scorecard, Ollama logs, provider request construction and evaluation code. The malformed case used exactly the configured 2,048 output tokens; the provider already sends the JSON Schema, and the evaluator validates without repair. The logs do not preserve the model's stop reason or response text, but the cap match and incomplete JSON point to output-budget exhaustion. No code, prompt, schema, budget, data, threshold or model change was made, and no rerun was performed. G-H remains pending. Owner approval is needed before changing the locked prompt or output/context budget; Parts I/J remain unstarted.


**Run 40 - Part H minified-output prompt and baseline (2026-12-03)**

Following your authorization to resolve the remaining failure, I added prompt v11's single-line minified-JSON instruction and regression coverage. It preserves all fields, facts, quotes, citations, checklist keys, schema, inputs and thresholds. The full eight-case CPU-only baseline completed on the exact pinned digest. Seven cases validated; `complete-well-structured` again reached 2,048 output tokens and produced malformed JSON. Schema validity was 0.875 against 1.00 required. All cases were within 150 seconds; citation validity, term recall and no-forbidden-terms were 1.00; provisional checklist recall was 0.7143. Minimum free RAM was 2,679.5 MB, above the 1,933 MB floor. The gate failed. The smallest remaining practical change appears to require an output/context-budget increase; I have not changed either. G-H remains pending, and I/J remain unstarted pending your approval of that requirement change and the G-H gate. Tests: 98 focused cases passed across eight relevant modules using short temporary paths; Ruff and prompt registry checks passed. No merge, tag, release, or Part K work.


**Run 41 - Part H approved budget qualification and baseline (2026-12-03)**

Implemented the approved BRD Analyst budget (output 2,304, input 3,072, context 5,632), preserving the exact model digest, prompt v11, schema, dataset, expected labels, thresholds, CPU-only route and 1,933 MB RAM safeguard. Qualification free RAM: 5,610.7 MB before and 4,457.4 MB minimum sampled. Full run: 5,713.3 MB preflight and 4,110.6 MB minimum. Seven of eight cases returned valid output; `complete-well-structured` timed out at 151.094 seconds, above the 150-second cap, and returned no output (Ollama logged 2,076 generated tokens before cancellation). Aggregate schema validity was 0.875 against 1.00 required; citation validity, no-forbidden-terms and term recall were 1.00. The evaluation gate failed. No output repair was used. G-H remains pending and Parts I/J remain unstarted. Evidence: `docs/evals/brd_analyst-v11.md` and `docs/evals/run-artifacts/brd_analyst-v11-budget-2304-cpu-only/`.


**Run 42 — Part H final evaluation and approval (2026-12-11)**

I pinned the BRD Analyst to prompt v12 and ran the full eight-case evaluation on the isolated CPU-only Ollama with 10 threads, checking the exact model digest before and after each run and watching free RAM every second. The first full run failed: one case timed out because the model got stuck repeating the same text. A small anti-repetition setting fixed that. The next run then had four cases refused, because a model-speed safety switch was still set for the old 35-second limit, so I raised it to suit the 150-second limit. The final run passed on all eight cases: valid output and valid citations everywhere, checklist recall 0.75 against your retained 0.70 minimum, the slowest case 104.3 seconds, and free RAM never below 3,883.8 MB. Prompt, budgets, schema, data and thresholds were not changed. Under your instruction I recorded the G-H approval and started Part I. No merge, tag, release or Part K work.


**Run 43 — Part I requirements, clarification, approval and freeze (2026-12-11)**

I built Part I. The system now decides in code which missing details are critical. When the BRD is missing something important it shows one clarification form, which can be submitted only once. Unanswered items are left out of the build, and "not sure" answers have to be settled before approval. The approval screen shows a project summary in which every line says where it came from, lets you settle highlighted items there, and refuses approval while anything is open. Approving freezes the specification and writes a confirmation file with its version, fingerprint, approver and time. I added the web page, API routes and tests for spec scenarios 1 to 8, and ran them once with the real local model. That real-model run first dipped below the 1,933 MB free-memory floor, which revealed a memory setting that needs your decision. I fixed one bug where a refused second submission was not kept in the audit log. All 2,825 fast tests pass (one skipped because this machine cannot create symlinks). G-I is ready for your approval; I moved on to Part J as you instructed.

**Run 44 — Part J build plan and architecture contract (2026-12-11)**

I built Part J. After the specification is approved, the Head Agent now asks the local model for a build plan, and code checks it: every requirement must be covered, every build agent must have a step, nothing may wait in a circle, and everything must wait for the architecture step. If the model keeps getting it wrong, the system uses its fixed template plan and says so openly. The architecture step now produces an OpenAPI contract and an architecture document from code, links every endpoint to the requirements it serves, rejects technology the specification did not approve, and then freezes the contract with a fingerprint so no later agent can overwrite it. A change made on disk is caught. I added a page that shows the plan, its coverage and the frozen contract. On the real local model, the first prompt version kept making the first step wait for itself, so the system correctly fell back to the template. I fixed the prompt wording and added a missing check, and the model's own plan is now accepted. I also found that two older whole-run real-model tests now stop at the BRD Analyst step; this is recorded for you and is not caused by Part J. All 2,863 fast tests pass (one skipped because this machine cannot create symlinks). G-I and G-J are waiting for your approval; I did not start Part K.

**Run 45 — Parts H to J completion (2026-12-14 to 2026-12-15)**

I recorded your approval of G-I and G-J and worked through the open issues. The system now keeps at least 1,933 MB of memory free before it loads a model, unloading an idle model first if that helps; this means the smaller model is used more often on this laptop. I added an eight-case test set for the Head Agent's build plans, and it passes. I found why the BRD Analyst failed in full runs: it was not given its approved answer length, so its answer was cut off, and a small ID mistake stored a broken analysis. Both are fixed. After that, full runs stopped at the feasibility check, because the analyst was calling things like "web application", "loan" or a named clause technologies or external systems. I improved its instructions, now version 15, which passed all eight evaluation cases with better scores. I also made the code throw away any technology or system the BRD does not actually name. The full real-model run, the restart-and-resume run and the worker crash-and-restart run now pass. Twelve of the thirteen real-model tests and all 2,881 fast tests pass. One test still fails: the model treats an odd test sentence ("the Quillfeather-7731 lending clause") as a technology. That needs your decision, so I committed the work locally but did not push it. I did not start Part K.

**Run 46 — KI-066 fix and Part K plan (2026-12-22)**

I fixed the last open issue. The BRD Analyst sometimes called a named rule, such as "the Quillfeather-7731 lending clause", a technology, and then the feasibility check rightly stopped the whole run. Nothing was checking the analyst's labels. The analyst now asks the local model a second, short question about each technology or external system it found: what is this, according to the text? If the answer is a rule, the project's own data or a person, the item becomes an open question for you instead of a hard requirement. Every other answer keeps it, so the feasibility check still sees every real technology. My first version asked about several names at once, and the model kept saying "yes" to the first name and "no" to the others, so I dropped it. Asking about one name at a time, and asking what kind of thing it is, worked. It got all 40 test names right, including 18 new names it had not seen while I was tuning it. The previously failing test now passes, all 13 real-model tests pass, and every other test suite passes too. While testing I also found and fixed a small bug on the settings page that showed the wrong evaluation status. Then I started Part K by writing its plan. It needs your decisions on who owns database tests (D-23), whether PostgreSQL stays switched off (D-16), and a few other proposals before I write any Part K code. Because everything now passes, I pushed the Parts H to J branch to GitHub as you allowed earlier. Nothing was merged, tagged or released.
