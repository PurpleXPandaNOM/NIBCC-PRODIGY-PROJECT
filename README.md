# Rooted

Rooted is a teaching companion that connects course readings, guided questions, practice and revision. A teacher can publish a lesson, a student can ask about a specific passage, and both can see how a practice attempt changes the next review date. The student’s 3D forest shows subjects as trees, modules as branches and topics as leaves.

**Demo scope.** Use fictional course content and student data. The profile switcher gives anyone using the demo access to its sample student and teacher accounts.

## Run locally

From the project directory, use Python 3.11 or later. The local tutor works without an API key.

```sh
python -m pip install -r requirements.txt
python server.py
```

Open [Rooted on localhost](http://127.0.0.1:8123). Keep the terminal open while presenting and press Ctrl+C to stop. On Windows, the [launcher](Start%20Rooted.cmd) also starts the server. The first visit opens Aanya’s garden. Use the profile at the bottom of the sidebar to switch users. On a phone, open the menu first.

## Three-minute course-material demo

| Step | What to do | What to show |
| --- | --- | --- |
| 1. Publish a subject | Switch to **Mira Shah**. Open **Courses → Add subject → Fill demo example → Create subject**. | The Earth science subject now has a Rain shadows topic, Cedar Ridge field notes and a practice question. |
| 2. Add a reading | With Rain shadows selected, choose **Add course material**. Title it **Weather station log** and paste “Our hygrometer measured lower humidity behind Cedar Ridge.” Save it. | Teachers can add their own text or upload a plain-text file for a specific topic. |
| 3. Ask about the reading | Switch to **Aanya Patel**. In **AI Tutor**, select **Earth science · Rain shadows**. Ask “What did our hygrometer measure?” | Compare the reply’s reading title and paragraph number with the expandable **Weather station log**. The first turn asks the learner what they have tried. |
| 4. Show adaptive review | Choose **Open practice**. Answer “windward”, rate confidence and check the response. Retry with “leeward”. | Compare the next review dates shown after each attempt, then open the calendar to see the saved revision session. |

For a student-led demonstration, choose **My Garden → Add subject**. This creates an independent study subject for that learner with a reading and a first practice question.

## Explore the learning workflow

- **Knowledge forest.** Select a subject, branch and topic in the same view. Drag to orbit, focus the canvas and use the arrow keys to move, or scroll to zoom. A topic shows its evidence and next review. Settings includes theme and reduced-motion preferences. Browsers without WebGL 2 use the pixel garden.
- **Practice and progress.** The planner starts with review targets on days 0, 1, 3, 7 and 14, with longer intervals for later recall. Incorrect answers bring reinforcement forward. Explain-back checks for rubric terms and sends eligible explanations to the teacher for mastery review.
- **Academic integrity.** Try asking for the final answer on **Kinetic energy**, a graded-open topic. Then try **Slope**, an exam topic where help is limited to wording. Teachers configure the assessment mode and hint ceiling in **Courses**.
- **Consent and teacher review.** Select **Newton’s Laws → My feedback** to see an assignment-scoped permission request. Students can revoke access in **Privacy center**. Ask to speak to a teacher to create a shared request in **Teacher Connect**, then switch to Mira to respond. Requests stay in the demo inbox.
- **Calendar and peer practice.** Add events, block study time or import a headerless CSV with the columns `title,start,minutes,kind,topic_id`. For a private timed challenge, open a second browser profile as Leo and join the same practice topic from both accounts.

## Optional Gemini tutoring

For the adult synthetic-data demo, copy [.env.example](.env.example) to a local file named `.env` and enter your own `GEMINI_API_KEY`. Set `GEMINI_MODEL` to select a model. Process environment variables take precedence. Keep the key server-side. Enable **Use Gemini** in **AI Tutor** for the signed-in session.

In practice mode, Rooted matches words from the question against paragraphs attached to the selected topic. The local tutor uses authored prompts and reading pointers. With Gemini enabled, the server can send the fictional question, lesson context, permitted hint level, selected excerpt and recent generated tutor replies for that topic. The server applies course and assessment rules before returning the reply. A paragraph reference identifies the selected material for the presenter to inspect. [Gemini API terms](https://ai.google.dev/gemini-api/terms)

## Configuration and hosting

| Setting | Purpose |
| --- | --- |
| `ROOTED_PORT` | Local HTTP port, default `8123`. |
| `ROOTED_DB` | SQLite file, default `rooted.db`. Choose a fresh filename for a new demonstration. |
| `ROOTED_ALLOWED_ORIGINS` | Comma-separated HTTP or HTTPS origins allowed to make API requests. Include the exact custom-domain origin when hosting. |
| `GEMINI_MODEL` | Optional model override. See [.env.example](.env.example) for the configured default. |

Set server and database options in the process environment. The local `.env` reader handles Gemini settings.

**Render.** Create a Python Web Service from the repository root. Use `pip install -r requirements.txt` as the build command and `python server.py` as the start command. On Render, Rooted uses the platform port and external URL and enables secure session cookies. For durable demo data, attach a persistent disk at `/var/data` and set `ROOTED_DB=/var/data/rooted.db`. Configure any Gemini key through the service environment.

## Code and verification

| Files | Responsibility |
| --- | --- |
| [server.py](server.py), [app.py](app.py), [schema.sql](schema.sql) | HTTP requests, sessions, enrollment, course actions and SQLite storage |
| [policy.py](policy.py), [gemini.py](gemini.py) | Tutor decisions, consent, escalation and optional model requests |
| [learning.py](learning.py), [social.py](social.py) | Review scheduling, learning evidence and peer challenges |
| [public/](public/) | Browser interface, Three.js forest and Canvas fallback |

```sh
python -m unittest -v
python build.py
```

The build creates and checks `dist/Rooted.zip`, a source distribution that excludes local databases and API keys. For the browser walkthrough, install Playwright with `python -m pip install playwright` and run `python smoke.py`. The test uses a disposable database on port 8137. It uses installed Chrome on Windows or Chromium installed with `python -m playwright install chromium`.

## Data and demo limits

Sessions expire after eight hours. Assignment feedback permission can be revoked and expires at most seven days after the deadline. The server cleans up chats older than 30 days during API access. Other demo records persist in the selected SQLite file.

Practice questions are course-authored. Teachers make formal mastery decisions. Production identity, institutional gradebook synchronization, external notifications and emergency response services are outside the current demo.
