# Three ways to use BenchLM

These demos use fictional text files. Start a local model in BenchLM, open a fresh chat for each demo, attach the two listed files with **+**, and paste the prompt. Once the engine and model are downloaded, you can run these demos offline. Open the source citations to inspect the evidence. Use **Save latest answer .md** if you want to keep a draft.

## 1. Small business owner · Catch a missed pickup before it happens

A print shop has several jobs due today and only three hours of press time. The owner needs to decide what to run, what to hold, and which customer to contact first.

Attach [job queue](print-shop-queue.txt) and [shop rules](print-shop-rules.txt).

> Act as the shop's morning dispatcher. Use the files to produce a Thursday press schedule with exact start and finish times and show how many of the 180 minutes remain. Sort the jobs into Run today, At risk, and Waiting on customer, and cite the source for each constraint. For the at-risk order, write a short customer message explaining the delay and asking whether Friday after 10:30 a.m. works. Treat it as a proposed pickup. Leave unapproved refunds or discounts out.

**Check the result.** Book week cards run 9:00–10:30 a.m. and cafe cards run 10:30–11:30 a.m. The unsplittable gallery order needs 75 minutes and only 30 remain. Choir programs need artwork approval and Riverside menus need a deposit. The owner gets a short press plan and one draft to review before contacting the customer.

## 2. Student · Practice the reasoning the quiz will test

A student has lab notes and a rubric. They need to practice separating what the measurements show from what they can claim about cause and effect.

Attach [field notes](study-field-notes.txt) and [quiz rubric](study-rubric.txt).

> Tutor me using only the attached field notes and rubric. Ask one question at a time. Start by asking me to calculate the difference between the two mean surface temperatures and explain what it shows. Wait for my answer. After each reply, give one specific correction or confirmation, cite the source, and ask the next question. Across the session, cover shade as an alternative explanation, a fairer study design, and what the missing nighttime readings mean for claims about air temperature.

**Try this reply:** “The planted roof was 8 °C cooler, so planting alone caused the difference.”

**Check the result.** The model should acknowledge the arithmetic and challenge the causal claim because the planted roof was also shaded. Later it should flag that the notebook cannot establish a nighttime air-temperature effect. The student gets practice, feedback, and a source to check when a claim is shaky.

## 3. Personal organization · Make a week plan that respects closing times

A user has reminders scattered across messages and a few free windows. They want a plan they can copy into a calendar without losing track of what still requires a reply.

Attach [household inbox](household-inbox.txt) and [weekly availability](weekly-availability.txt).

> Turn these files into a short weekly plan with dates, times, and a bring-or-prepare checklist. Use the earliest available window that fits each deadline and label any suggested times as proposed. Explain why the Wednesday tailor appointment cannot be followed by the parcel pickup. Draft one sentence confirming the Saturday volunteer shift for me to review and send. Preserve all fixed appointments and distinguish a pending reply from a confirmed commitment. Cite the files for closing times and deadlines.

**Check the result.** It should schedule the parcel pickup Tuesday between 4:30 and 6:00 p.m. and include photo ID. The Wednesday fitting ends around 6:00 p.m., before the 25-minute trip to an already closed parcel desk. The plan should protect the Tuesday 8:00 p.m. reply deadline, clear the sink area Wednesday night, and keep Thursday maintenance on the calendar. The result is a plan the user can review and copy into their calendar.

These checks describe the expected behavior. Model responses and citation formatting can vary.
