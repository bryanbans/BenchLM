# Guided BenchLM examples

These demos use fictional text files. Start a local model in BenchLM, open a fresh chat for each demo, attach the listed files with **+**, and paste the prompt. Once the engine and model are downloaded, you can run these demos offline. Open the source citations to inspect the evidence. Use **Save latest answer .md** if you want to keep a draft.

## Construction: Improve the SOPs and the work

A construction owner wants to know why setting up a job takes so much back-and-forth. The clues are scattered across three procedures. Start by asking BenchLM to show you what's happening now. Then use the same chat to work through what you'd change, both in the manuals and on the job.

Attach the [estimating SOP](construction-estimating.txt), [purchasing SOP](construction-purchasing.txt), and [job-start SOP](construction-job-start.txt).

**Read the manuals together.**

> Walk me through what happens after the customer approves the quote and before the crew is sent out. Show me where the job number and site address get copied, where the documents disagree about the site address, and whether anyone is assigned to confirm delivery before the crew is released. Quote the current instructions and cite their section numbers. Save proposed fixes for the next question.

**Make a first pass at the wording.**

> E-2 uses the address from the signed quote and J-4 uses the original lead. Draft a replacement for J-4 that uses the signed quote address. Then draft one proposed line to add after J-2 about what to do when delivery is unconfirmed. Label both lines as draft changes. Flag who confirms delivery as a decision I need to make with my team.

**Try a better way to run the job.**

> Let’s try one shared job sheet. Give me three draft SOP changes, one each for estimating, purchasing, and job start. Say what estimating records once, what purchasing adds about delivery, and what the superintendent checks before releasing the crew. Suggest who follows up with the supplier if delivery is unconfirmed. Keep the existing site access, approvals, and crew checks in J-1 and the foreperson’s first-morning materials check in J-3.

**What to look for.** Three people copy the job number and site address into separate records. Purchasing uses the estimate handoff, while the superintendent uses the original lead record, which can have an outdated address. No one is assigned to confirm delivery with the supplier before the crew is released. The shared job sheet is a proposal. Check that the rewrite keeps the required approvals and makes it clear who confirms delivery and what happens if it’s still unconfirmed.

### Construction: Fix a missed delivery handoff

Now see if there's a cost you can put a number on. Attach the [job-cost excerpt](construction-job-cost.txt) in the same chat.

> Calculate three amounts from the job-cost report: total labor variance (actual labor minus budgeted labor), delivery standby cost (standby hours times the burdened rate), and the variance still unexplained (total variance minus standby cost). Show each calculation and give me two questions to investigate before I revise the SOPs.

**Check the result.** The report records 8 worker-hours at a burdened rate of $45 per hour, or $360 in delivery standby. The total labor variance is $540. The report leaves $180 unexplained.

## Law school: Practice applying a rule

A student preparing for a civil procedure exam has her own notes, a couple of casebook excerpts, and her professor’s review sheet. She wants to figure out where her notes went wrong, decide what to study tonight, and practice until she can explain the rule on her own.

Attach her [personal notes](law-school-personal-notes.txt), the [casebook excerpts](law-school-casebook.txt), and the [professor’s review sheet](law-school-notes.txt) to one chat. The sample uses an invented court rule and fictional cases.

**Talk through the reading.**

> My notes say that sending to any clerk’s inbox before 5:00 p.m. is enough. Quote Workshop Rule 4 from the casebook, then give me one sentence to replace the line in my notes. Point out one thing the professor’s review sheet says I should pay attention to when applying the rule.

**Make a plan for tonight.**

> I have 45 minutes. Give me one specific task for each block: 10 minutes to reread, 25 minutes to write a practice answer, and 10 minutes to check it. Use my notes to pick what I need to clear up and the professor’s review sheet to decide what I should practice. Save the practice question for when I ask.

**Practice with a tutor.**

> Quiz me on this fact pattern using the attached workshop rule and cases. Kai's filing reached the general inquiries inbox at 4:54 p.m. and the designated filing inbox at 5:04 p.m. Ask me which case is the better analogy and why. Stop after asking the question.

**Try this reply.** Give your own analysis or use this one to see how BenchLM handles a plausible mistake.

> My answer is that Kai’s filing was timely. I’m counting the time it reached the general inquiries inbox, even though the filing inbox got it at 5:04 p.m. Use the designated inbox arrival time to check whether my answer is correct. Cite the case that most closely matches Kai’s filing and give me one sentence of feedback.

**Change one fact.** Try the problem again with the email reaching the designated inbox at 4:58 p.m. and the clerk opening it the next morning.

**Check the result.** The plan should add up to 45 minutes and give the student time to apply the rule, as the professor asks. BenchLM should wait for her answer before giving quiz feedback. In the fictional rule, arrival in the designated inbox before 5:00 p.m. is timely even when no one opens the message until later. Sending it to a different address before 5:00 p.m. does not count when it reaches the designated inbox after the cutoff.

**Use your own materials.** Attach your own notes, the relevant pages from a PDF textbook, and a review sheet from your professor. Ask for a new fact pattern, then check the cited page to see how the court applied the rule.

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
