# Rooted

Grow what you know.

Rooted runs a local learning garden with a Python HTTP server, SQLite, and a Canvas interface. Use synthetic data only. Everyone who can access the demo can switch to any demo identity, including the teacher.

## Start

Use Python 3.11 or later and run these commands from the project directory.

```powershell
python -m pip install -r requirements.txt
python server.py
```

On this Windows computer, double-click **Start Rooted.cmd**. Open [the garden](http://127.0.0.1:8123) and keep the terminal running. Stop with Ctrl+C. The server binds to loopback. It reads ROOTED_PORT and ROOTED_DB from the process environment. See .env.example for defaults. Choose a new database path to start a fresh garden. Existing databases have no automatic migrations.

Open Settings and enable Dark mode to switch the interface theme. The preference is saved in this browser.

## Gemini and the 3D forest

For an adult developer demo, set GEMINI_API_KEY in the server environment or a local .env file. GEMINI_MODEL selects the model. The default is gemini-3.5-flash-lite. Enable Use Gemini in AI Tutor for each signed-in session. Only use fictional content. The provider receives the lesson topic and principle, the permitted hint level and the practice question you type. It can also receive the last two generated tutor replies for that topic within 30 minutes. Graded-open guidance uses the intent category. Local policy handles restricted actions, data permissions and human handoffs. Generated replies are labeled Gemini. See [Google’s API terms](https://ai.google.dev/gemini-api/terms) before deployment.

In My Garden, choose a subject, then a module and a topic. Drag to orbit, use arrows with the canvas focused to move, scroll or press + and - to zoom. Use the path across the top to return. Three.js is bundled locally under the MIT license. Browsers without WebGL 2 use the original pixel garden.

## Walkthrough

### Three-minute course-material demo

1. As Mira, open **Courses → Add subject → Fill demo example**. Review the Cedar Ridge field notes and the retrieval question, then choose **Create subject**. This publishes Earth science to the enrolled class. A student can also use **My Garden → Add subject** to create an independent study subject.
2. With Rain shadows selected, choose **Add course material**. Name it “Weather station log” and paste “Our hygrometer measured lower humidity behind Cedar Ridge.” Save it. A plain-text file works here too.
3. Switch to Aanya. Open **AI Tutor**, choose **Earth science · Rain shadows**, and expand **Weather station log** under **Course material**. For live generated tutoring, enable **Use Gemini** with fictional notes.
4. Ask “What did our hygrometer measure?” Show the paragraph reference beside the reply and compare it with the reading. The first turn asks for an attempt. Try “I think humidity drops as air descends. Why?” Practice tutoring selects a paragraph from this topic by matching question words, with the newest reading as the tie-breaker. The local tutor uses prompts and reading pointers. Gemini receives the selected excerpt for opted-in practice chat.
5. Choose **Open practice**. Try “windward”, record confidence and inspect the next review date. Retry with “leeward” and open the calendar to show the updated plan.

1. The first visit opens Aanya’s synthetic account. Use the bottom profile button to switch accounts or sign out. On phones open the menu first.
2. In Explore tree, open Physics and Friction. In Practice, enter 40 and choose confidence. Check the new revision date, retry with 12, then compare the plan and tree. Repeated successes earn at most one growth credit per topic per 24 hours.
3. Try Explain-back with a sentence connecting coefficient and normal force. The demo checks for rubric terms. A teacher reviews the submitted explanation. In Progress you can authorize publication of a standardized summary. Raw explanations never appear to classmates.
4. In AI Tutor, ask for the answer to Kinetic energy. Switch to Slope for exam restrictions. For consent, choose Newton’s Laws and My feedback. Use Privacy center to revoke sharing, inspect changes, contest an estimate or clear chat.
5. Ask to talk to a teacher. Check Teacher Connect and add a note. Switch to Mira for requests, evidence review, course creation and mode settings. Use the teacher Calendar for shared events. All demo students join newly created courses.
6. For an optional peer challenge, open a second browser profile as Leo. Both students join the same practice topic and submit within 60 seconds. Challenges expire and do not change the tree.
7. Calendar imports simple headerless CSV with five fields per line. For example, `Read chapter,2027-01-12T17:00,30,Study,3`. Use local wall time and a numeric topic ID. Quoted commas are unsupported. A conflict stops import and keeps previously imported rows.

## Implementation checklist

- [x] Local sessions, enrollment checks, per-user evidence, shared courses and teacher actions in server.py and app.py.
- [x] Original pixel landscape, automatic or manual light, reduced motion and per-subject views in public/.
- [x] Calendar, 0/1/3/7/14/21/30-day review targets, shorter reinforcement and availability checks in learning.py. Conflicts move targets to free time. Timezone changes retain calendar wall times.
- [x] Teacher tags, dial ceilings, local tutor, consent, reference check, audit and escalation packets in policy.py. Graded-closed permits L0 and exams allow wording only. Guide or Partner is required for explicit practice solutions after an attempt.
- [x] Student-approved lighter weeks and teacher-approved pauses. Changes apply to existing generated review blocks. New practice replans that concept.
- [x] Small demo cohort uses manual flags. No automated class-wide inference.
- [ ] Production identity, secure hosting, institutional integrations, verified live responders, external notifications and scheduled digest delivery.
- [ ] Production provider validation, semantic intent and answer checking, generative exercises, full transcript retrieval and automated disengagement detection.
- [ ] Separate assessment records per task within a topic, full calendar interchange, production retention controls and formal policy validation.

## Limits and privacy

The local tutor uses keyword routing and authored responses. LocalTutor.draft is the provider boundary. GeminiTutor handles opted-in generated tutoring. External institutional services are simulated. Topic readings appear as escaped text. Opted-in Gemini practice can receive one matching excerpt as untrusted reference material. Explanations use a simple term check. Practice modes reuse each topic’s authored problem. A full solution gives the applicable principle and result. The timed practice clock is self-paced. The 3D forest reflects current course records. Growth uses independent successes and verification as proxies for learning.

The inbox is simulated and refreshes on navigation. Alerts never reach a real responder. Support information is scoped to India. This software cannot detect every concerning message. Do not use it for real assessments, emergency routing or personal data. The reference checker is a literal normalized comparison, and fixed policy replies are scripted. The local server is for demonstration only.

Sessions expire after eight hours. Optional grants start off. Feedback access ends no later than seven days after the associated deadline. Chats expire after 30 days. Memory and chats are cleared on access after the 90-day demo term. Other demo records remain in SQLite. Use a new ROOTED_DB after the term.

## Verify and package

- Run `python -m unittest -v` for the backend checks.
- For smoke.py install Playwright with `python -m pip install playwright`. The test uses installed Chrome on Windows or a Playwright Chromium installation. It runs a temporary database on port 8137 and writes desktop.png and mobile.png.
- Run `python build.py` to create and check dist/Rooted.zip. This source distribution excludes local databases and tools. It requires Python on the destination computer.
