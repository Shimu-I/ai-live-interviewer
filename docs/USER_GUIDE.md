# User guide

How to open the app and use every part of it. No technical knowledge needed.

## 1. Open the app

**Every time**

1. Open a terminal in the project folder. In the file manager: right-click inside the folder and
   choose *Open in Terminal*.
2. Type this and press Enter:

   ```bash
   ./scripts/run.sh
   ```

3. Wait for the line `Uvicorn running on ...`.
4. Open **http://localhost:8000** in your browser. Use exactly this address: on `0.0.0.0` the
   browser blocks the microphone.

Leave the terminal open while you use the app. To stop the app, press **Ctrl+C** in it.

**Check before you start**

1. Is Ollama on? It runs the AI, and usually starts by itself with the computer. Type:

   ```bash
   ollama list
   ```

   You should see `llama3.2` in the list. If it says it can't connect, switch Ollama on and try again:

   ```bash
   sudo systemctl start ollama
   ```

   If `llama3.2` is missing, download it with `ollama pull llama3.2`.
2. Is another program using port 8000? Then start the app on 8001:

   ```bash
   PORT=8001 ./scripts/run.sh
   ```

   Open `http://localhost:8001` instead, even though the first line in the terminal still says 8000.
3. Is everything ready? With the app running, choose **New interview**. If the AI or the hearing isn't
   ready, a message at the top says so and what to do. No message means you can start.

**Only the first time on a new computer**

Install Python 3.12 or newer, Node.js 24 and [Ollama](https://ollama.com). Then, in the project
folder:

```bash
./scripts/setup.sh            # the app's packages
./scripts/setup-local-ai.sh   # the AI models, a big download
```

## 2. Make an account

On the start page, pick your job. You can press the topics around the robot to see real questions, and
the names to hear the voices. Choose **Start an interview**, then fill in your name, email and a password. The account exists only
on this computer. **Write the password down:** there is no "forgot password" yet.

## 3. Prepare

Choose **Prepare** in the menu. You don't need an account for this. Pick your job and go through the
topics one by one: think of your answer, then uncover what a good answer has. Press **I'm ready for this**
to tick it off. Under each question is a link to where it was published.

## 4. Set up an interview

Choose **New interview**, then:

1. **Which job:** pick one, or type your own.
2. **Kind, level, difficulty and length:** the choices explain themselves. Start with 10 minutes, or choose
   **Custom** and set your own length, up to two hours.
3. **Who interviews you:** press **Listen** under a name to hear the voice.
4. **Make it yours** (optional): upload your resume and the job description as PDF, Word or text file, or
   paste them. Wait a few seconds and you see what the interviewer can ask about. Press the cross to leave a
   topic out. A longer interview gets to more of them.
   The green panel at the side shows what you have chosen so far.
5. Press **Continue**, then **Test my microphone**. Allow the microphone when the browser asks, and
   say something: the bars should move.
6. Press **Begin the interview**.

## 5. During the interview

Just talk. You don't press anything to answer. Pausing to think is fine, and you can interrupt.

| Button | Key | What it does |
|---|---|---|
| I'm done | D | Ends your answer now instead of waiting |
| Say again | R | Repeats the question |
| Mute | M | Turns your microphone off |
| Pause | P | Stops the clock until you press Resume |
| Type | | Lets you write an answer instead |
| Options | | "Let me interrupt", and the list of keys |
| End | | Ends the interview and starts the report |

The menu is at the top, or at the bottom on a phone. If you choose something there, the interview pauses and you're asked first.

If you leave or close the page by accident, open the interview again from the dashboard and press
**Continue**.

## 6. Read your report

It takes a few minutes to write. You can leave the page; it will be on your dashboard.

- **The score** and five skills, what went well, what was missing and how to do better.
- **How each answer went:** one column per answer. Pick one to jump to its feedback.
- **Question by question:** four signs show what your answer had: did you answer, with details, a
  reason and a result? The feedback is below them. The bookmark saves a question for practice.
- **How to approach it:** four steps to build a better answer. Green ones you already had, orange ones are for next
  time. The small labels appear a little later than the report; they are things to think of.
- **Transcript:** everything that was said. Save it as Text or Markdown.
- **Save as PDF:** opens the print window. Choose *Save as PDF* there.
- **Write this report again:** at the bottom, if something looks wrong. It takes a few minutes and
  replaces the old one. Use it once to get the new pictures for an older report.
- **Delete:** removes the interview and its report for good.

The score shows how well your answers are built. It doesn't check every technical fact.

## 7. Practise

**Practice** holds the questions you answered weakly and the ones you bookmarked. Pick one, follow the
steps under **How to approach it**, press **Answer out loud** (or type), correct the text if needed, and press **Get feedback**. You see what
worked, what to add, a stronger way to say it, and whether you improved. With **Add your own
question** you can practise anything.

## 8. Follow your progress

The **Dashboard** shows your minutes, scores over time, skills, and what to work on next. Click a
point in the score chart to open that report. The moon button switches between light and dark.

## If something goes wrong

| What you see | What to do |
|---|---|
| The page doesn't open | Is the terminal still open and running? Is the address `http://localhost:8000`? |
| "address already in use" in the terminal | The app is already running in another terminal. Use that one, or stop it with Ctrl+C. If another program uses the address, start with `PORT=8001 ./scripts/run.sh` and open `http://localhost:8001` |
| "The interviewer isn't ready yet" | Follow the line shown under it. Usually Ollama isn't running: type `sudo systemctl start ollama`, or `ollama serve` in a second terminal |
| The microphone is blocked | Click the icon left of the address, allow the microphone, reload the page |
| It keeps interrupting itself | Use headphones, or turn off **Let me interrupt** in Options |
| Replies are slow | Close other heavy programs. The AI runs on your own processor |
| The voice sounds robotic | The natural voice is missing. Run `./scripts/setup-local-ai.sh` again |
| You are logged out | Log in again. That happens after a week |

## Your data

Everything is in one file in the project folder: `ai_live_interviewer.db`. To make a backup, stop the
app and copy that file. Don't share it: it holds your resume and your answers.

More detail about each part: [features](features/README.md).
