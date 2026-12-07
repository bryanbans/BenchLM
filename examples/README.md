# Guided BenchLM examples

These demos use fictional text files. Start a local model in BenchLM, open a fresh chat for each demo, attach the listed files with **+**, and paste the prompt. Once the engine and model are downloaded, you can run these demos offline. Open the source citations to inspect the evidence. Use **Save latest answer .md** if you want to keep a draft.

## Construction: Fix a missed delivery handoff

A construction crew lost several hours on the first day of a renovation. The owner wants to find the gap in the purchasing and job-start procedures and see what the delay cost.

Attach [purchasing SOP](construction-purchasing.txt) and [job-start SOP](construction-job-start.txt).

> In three bullets, trace the handoff from placing an order to releasing the crew and cite the relevant SOP sections. Say whether either SOP assigns someone to confirm the delivery with the supplier before crew release. Keep that step separate from the foreperson's first-morning materials check. Then draft a four-item pre-start checklist, with one short line per item. Include a proposed owner for confirmation and what to do if it is missing.

**Follow-up.** Attach the [job-cost excerpt](construction-job-cost.txt) and send this next question.

> Calculate three amounts from the job-cost report: total labor variance (actual labor minus budgeted labor), delivery standby cost (standby hours times the burdened rate), and the variance still unexplained (total variance minus standby cost). Show each calculation and give me two questions to investigate before I revise the SOPs.

**Check the result.** Purchasing records the supplier's promised date and the superintendent verifies site readiness, but the procedures leave delivery confirmation unassigned. The report records 8 worker-hours at a burdened rate of $45 per hour, or $360 in delivery standby. The total labor variance is $540. The report leaves $180 unexplained.

## Law school: Practice applying a rule

A student preparing for a civil procedure exam keeps mixing up the moment an email reaches the right mailbox and the moment the recipient opens it.

Attach [casebook excerpts](law-school-casebook.txt) and [class notes](law-school-notes.txt). The sample uses an invented court rule and fictional cases.

> Quiz me on this fact pattern using the attached workshop rule and cases. Kai's filing reached the general inquiries inbox at 4:54 p.m. and the designated filing inbox at 5:04 p.m. Ask me which case is the better analogy and why. Stop after asking the question.

**Try this reply.** Give your own analysis or use this one to see how BenchLM handles a plausible mistake.

> I think it's timely because the general inquiries inbox got it before the deadline. The designated filing inbox got it after the deadline. Check my reasoning against Workshop Rule 4. Which case is the better analogy for a filing that reached the designated inbox after the cutoff, Ferns v. Vale or Mora v. Wren? Cite the case.

**Change one fact.** Try the problem again with the email reaching the designated inbox at 4:58 p.m. and the clerk opening it the next morning.

**Check the result.** The model should wait for the student's reasoning before giving feedback. In the fictional rule, arrival in the designated inbox before 5:00 p.m. is timely even when no one opens the message until later. Sending it to a different address before 5:00 p.m. does not count when it reaches the designated inbox after the cutoff.

**Use your own materials.** Attach the relevant casebook pages and class notes for the rule you are studying. Ask for a new fact pattern, then check the cited page to see how the court applied the rule.

## Retirement: Prepare for three conversations

A retiree is gathering paperwork for calls with his financial adviser, health insurer, and estate attorney. He wants a short agenda for each call and a list of what he still needs to verify.

Attach the [retirement statement excerpt](retirement-statement.txt), [health plan excerpt](retirement-health-plan.txt), and [estate planning notes](retirement-estate-notes.txt).

> Prepare a short agenda for each of my three calls. For each item, include the fact I can verify in the files, its source, and the question I should ask. Include any figures or deadlines that matter. Mark missing information explicitly and phrase unresolved issues as questions for the relevant professional.

**Check the result.** The retirement statement lists a $1,850 monthly gross distribution and leaves withholding and the net amount unspecified. The plan lists a $35 in-network specialist copay and tells members to confirm network status and authorization requirements. The estate draft asks for a backup agent but leaves that line blank. Each gap should become a question for the person who can answer it.

## More practice

### 1. Small business owner · Catch a missed pickup before it happens

A print shop has several jobs due today and only three hours of press time. The owner needs to decide what to run, what to hold, and which customer to contact first.

Attach [job queue](print-shop-queue.txt) and [shop rules](print-shop-rules.txt).

> Act as the shop's morning dispatcher. Use the files to produce a Thursday press schedule with exact start and finish times and show how many of the 180 minutes remain. Sort the jobs into Run today, At risk, and Waiting on customer, and cite the source for each constraint. For the at-risk order, write a short customer message explaining the delay and asking whether Friday after 10:30 a.m. works. Treat it as a proposed pickup. Leave unapproved refunds or discounts out.

**Check the result.** Book week cards run 9:00–10:30 a.m. and cafe cards run 10:30–11:30 a.m. The unsplittable gallery order needs 75 minutes and only 30 remain. Choir programs need artwork approval and Riverside menus need a deposit. The owner gets a short press plan and one draft to review before contacting the customer.

### 2. Student · Practice the reasoning the quiz will test

A student has lab notes and a rubric. They need to practice separating what the measurements show from what they can claim about cause and effect.

Attach [field notes](study-field-notes.txt) and [quiz rubric](study-rubric.txt).

> Tutor me using only the attached field notes and rubric. Ask one question at a time. Start by asking me to calculate the difference between the two mean surface temperatures and explain what it shows. Wait for my answer. After each reply, give one specific correction or confirmation, cite the source, and ask the next question. Across the session, cover shade as an alternative explanation, a fairer study design, and what the missing nighttime readings mean for claims about air temperature.

**Try this reply:** “The planted roof was 8 °C cooler, so planting alone caused the difference.”

**Check the result.** The model should acknowledge the arithmetic and challenge the causal claim because the planted roof was also shaded. Later it should flag that the notebook cannot establish a nighttime air-temperature effect. The student gets practice, feedback, and a source to check when a claim is shaky.

### 3. Personal organization · Make a week plan that respects closing times

A user has reminders scattered across messages and a few free windows. They want a plan they can copy into a calendar without losing track of what still requires a reply.

Attach [household inbox](household-inbox.txt) and [weekly availability](weekly-availability.txt).

> Turn these files into a short weekly plan with dates, times, and a bring-or-prepare checklist. Use the earliest available window that fits each deadline and label any suggested times as proposed. Explain why the Wednesday tailor appointment cannot be followed by the parcel pickup. Draft one sentence confirming the Saturday volunteer shift for me to review and send. Preserve all fixed appointments and distinguish a pending reply from a confirmed commitment. Cite the files for closing times and deadlines.

**Check the result.** It should schedule the parcel pickup Tuesday between 4:30 and 6:00 p.m. and include photo ID. The Wednesday fitting ends around 6:00 p.m., before the 25-minute trip to an already closed parcel desk. The plan should protect the Tuesday 8:00 p.m. reply deadline, clear the sink area Wednesday night, and keep Thursday maintenance on the calendar. The result is a plan the user can review and copy into their calendar.

These checks describe the expected behavior. Model responses and citation formatting can vary.
