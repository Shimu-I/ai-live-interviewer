// Live voice interview — free local pipeline.
//
//  * The interviewer's reply streams in sentence by sentence (text + audio); its
//    words appear one at a time, in step with the voice.
//  * While you speak, drafts of your words are transcribed every moment and
//    appear one word at a time; the final transcript replaces the draft.
//  * When time is nearly up the interviewer cuts in to say it's time to wrap up (even mid-answer).
//    At zero it never cuts a candidate off mid-answer: you finish your answer, then the interviewer
//    concludes. (A very long answer is politely cut off after GRACE_SECONDS.) Then the report is written.
document.addEventListener("DOMContentLoaded", () => {
  if (!document.getElementById("interview-root")) return;
  const U = window.VoiceUtils;

  const interviewId = window.INTERVIEW_ID;
  const TOTAL_SECONDS = window.INTERVIEW_DURATION_SECONDS;
  const WRAP_AT = window.WRAP_UP_SECONDS;
  const GRACE_SECONDS = window.GRACE_SECONDS || 120;   // how long you may keep answering after time is up
  let secondsRemaining = TOTAL_SECONDS;
  let secondsElapsed = 0;

  const $ = (id) => document.getElementById(id);
  const orb = $("orb"), orbLabel = $("orb-label"), errorBox = $("error-box");
  const timerEl = $("timer"), transcriptEl = $("transcript"), aiAudio = $("ai-audio"), wrapBanner = $("wrap-banner");
  const startBtn = $("start-btn"), recordBtn = $("record-btn"), endBtn = $("end-btn");
  const startControls = $("start-controls"), answerControls = $("answer-controls"), liveControls = $("live-controls");
  const endedPanel = $("ended-panel"), endedTitle = $("ended-title"), endedSummary = $("ended-summary");
  const evalStatus = $("eval-status"), reportLink = $("report-link");

  // ── state ───────────────────────────────────────────────────────────────
  let ended = false, closing = false, timeUp = false, concluding = false;
  let graceTimer = null, interruptSpeaking = false;
  let timerStarted = false, timerInterval = null;
  let wrapNoticeGiven = false, pendingWrapUp = false, spokeAnything = false;
  // your answer
  let isRecording = false, uploading = false, mediaRecorder = null, recordedChunks = [], activeStream = null;
  let recordingMime = "audio/webm", recordingId = 0, partialTimer = null, partialBusy = false;
  let pendingUpload = Promise.resolve();
  let userLine = null, userShown = [], userTarget = [], userStepTimer = null;
  // the interviewer's turn
  let aiAbort = null, aiBusy = false, aiStreamDone = true, aiLine = null;
  let playing = false, stopAi = false, currentPlayFinish = null;
  const playQueue = [];

  const stopped = () => ended || closing || concluding;

  const LABELS = {
    idle: "Your turn \u2014 click \u201cStart answering\u201d",
    thinking: "Thinking...",
    speaking: "Speaking",
    listening: "Listening \u2014 click again when you're done",
    transcribing: "Working out what you said...",
    finished: "Interview finished",
    error: "Something went wrong",
  };
  const setOrb = (state) => { orb.dataset.state = state; orbLabel.textContent = LABELS[state] || state; };
  const showError = (msg) => { setOrb("error"); errorBox.textContent = msg; errorBox.style.display = "block"; };
  const clearError = () => { errorBox.style.display = "none"; };
  const showAnswerControls = () => { if (!stopped()) answerControls.style.display = "flex"; };
  const hideAnswerControls = () => { answerControls.style.display = "none"; };
  const fmt = (s) => { s = Math.max(0, s); return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`; };

  async function readError(res) {
    const text = await res.text();
    try { return JSON.parse(text).detail || text; } catch (e) { return text || `Server responded ${res.status}`; }
  }

  // ── transcript lines ────────────────────────────────────────────────────
  function createLine(speaker) {
    const line = document.createElement("div");
    line.className = "transcript-line " + (speaker === "AI" ? "ai" : "user");
    const label = document.createElement("span");
    label.className = "transcript-speaker";
    label.textContent = speaker === "AI" ? "Interviewer" : "You";
    const textEl = document.createElement("div");
    line.append(label, textEl);
    transcriptEl.appendChild(line);
    transcriptEl.scrollTop = transcriptEl.scrollHeight;
    return { line, textEl };
  }
  function appendWord(textEl, word) {
    textEl.textContent += (textEl.textContent ? " " : "") + word;
    transcriptEl.scrollTop = transcriptEl.scrollHeight;
  }

  // ── timer & time-awareness ──────────────────────────────────────────────
  function startTimerOnce() {
    if (timerStarted) return;
    timerStarted = true;
    timerInterval = setInterval(tick, 1000);
  }
  function tick() {
    if (ended) return;
    secondsRemaining -= 1; secondsElapsed += 1;
    timerEl.textContent = fmt(secondsRemaining);
    timerEl.classList.toggle("timer-low", secondsRemaining <= WRAP_AT);
    if (secondsRemaining <= 0) triggerTimeUp();
    else if (!wrapNoticeGiven && secondsRemaining <= WRAP_AT) triggerWrapUp();
  }

  async function triggerWrapUp() {
    if (wrapNoticeGiven || stopped() || timeUp) return;
    wrapNoticeGiven = true;
    wrapBanner.style.display = "block";
    if (isRecording) {
      // Cut in while the candidate is speaking: keep what they said so far.
      try { await finishAnswer(); } catch (e) { /* too short to keep: fine */ }
      if (!stopped()) await speakInterrupt("wrap_up");
    } else if (aiBusy || uploading) {
      pendingWrapUp = true;            // say it as soon as the current step finishes
    } else {
      await speakInterrupt("wrap_up");
    }
  }

  // Time is up. A candidate who is mid-answer is never cut off: they finish, click Stop, and then
  // the interviewer concludes. If nothing is in progress we conclude straight away.
  async function triggerTimeUp() {
    if (timeUp || ended) return;
    timeUp = true;
    clearInterval(timerInterval);
    if (isRecording) {
      wrapBanner.textContent = "Time is up. Finish your answer, then click \u201cStop & send answer\u201d. The interviewer will then conclude.";
      wrapBanner.style.display = "block";
      graceTimer = setTimeout(() => concludeInterview("time_up"), GRACE_SECONDS * 1000);   // safety net
      return;
    }
    wrapBanner.style.display = "none";
    if (aiBusy || uploading || interruptSpeaking) return;   // concluded as soon as that step finishes
    await concludeInterview("time_up");
  }

  // The closing sequence: save any answer still being recorded, speak the closing line, end the interview.
  // kind "closing"  = the candidate has just finished their answer.
  // kind "time_up"  = nothing was in progress (or the grace period ran out): "sorry, we're out of time".
  async function concludeInterview(kind) {
    if (concluding || ended) return;
    concluding = true;
    clearTimeout(graceTimer);
    wrapBanner.style.display = "none";
    hideAnswerControls();
    if (isRecording) { try { await finishAnswer(); } catch (e) { /* too short to keep */ } }
    else { await pendingUpload; }
    await speakInterrupt(kind);
    await endInterview("TIME_EXPIRED");
  }

  // ── the interviewer speaking ────────────────────────────────────────────
  // item = { text, bytes, duration }: shows the sentence word by word while its audio plays.
  function playItem(item) {
    return new Promise((resolve) => {
      const words = item.text.split(/\s+/).filter(Boolean);
      const starts = U.wordStarts(words);
      const url = URL.createObjectURL(new Blob([item.bytes], { type: "audio/wav" }));
      let shown = 0, raf = null, done = false;

      const reveal = (n) => { while (shown < n && shown < words.length) appendWord(aiLine.textEl, words[shown++]); };
      const finish = (interrupted) => {
        if (done) return;
        done = true;
        cancelAnimationFrame(raf);
        if (!interrupted) reveal(words.length);      // a cut-off sentence stays cut off
        URL.revokeObjectURL(url);
        aiAudio.onended = aiAudio.onerror = null;
        currentPlayFinish = null;
        resolve();
      };
      const loop = () => {
        const d = aiAudio.duration && isFinite(aiAudio.duration) ? aiAudio.duration : item.duration;
        if (d > 0) reveal(U.revealCount(starts, aiAudio.currentTime / d + 0.03));
        raf = requestAnimationFrame(loop);
      };

      currentPlayFinish = finish;
      aiAudio.onended = () => finish(false);
      aiAudio.onerror = () => finish(false);
      aiAudio.src = url;
      aiAudio.play().then(() => {
        startTimerOnce();
        setOrb("speaking");
        loop();
      }).catch((e) => {
        if (done) return;                            // we paused it ourselves (an interruption)
        console.error(e);
        showError("Your browser blocked audio playback. Click anywhere on the page, then try again.");
        finish(false);
      });
    });
  }

  async function pumpQueue() {
    if (playing) return;
    playing = true;
    while (playQueue.length && !stopAi) await playItem(playQueue.shift());
    playing = false;
    maybeFinishAiTurn();
  }

  function maybeFinishAiTurn() {
    if (!aiBusy || !aiStreamDone || playing || playQueue.length) return;
    aiBusy = false;
    if (errorBox.style.display === "none") setOrb("idle");
    afterAiTurn();
  }

  function afterAiTurn() {
    if (stopped()) return;
    if (timeUp) { concludeInterview("time_up"); return; }
    if (!spokeAnything) { startControls.style.display = "flex"; startBtn.disabled = false; liveControls.style.display = "none"; return; }
    if (pendingWrapUp) { pendingWrapUp = false; speakInterrupt("wrap_up"); return; }
    showAnswerControls();
  }

  function stopAiOutput() {
    stopAi = true;
    playQueue.length = 0;
    if (aiAbort) { try { aiAbort.abort(); } catch (e) { /* ignore */ } }
    if (!aiAudio.paused) aiAudio.pause();
    if (currentPlayFinish) currentPlayFinish(true);
    aiBusy = false; aiStreamDone = true;
  }

  function handleAiEvent(ev) {
    if (ev.type === "sentence") {
      if (!aiLine) aiLine = createLine("AI");
      spokeAnything = true;
      const bytes = U.base64ToBytes(ev.audio);
      playQueue.push({ text: ev.text, bytes, duration: U.wavDurationSeconds(bytes) });
      pumpQueue();
    } else if (ev.type === "done") {
      if (ev.wrap_up) { wrapNoticeGiven = true; pendingWrapUp = false; }   // the reply itself already wraps up
    } else if (ev.type === "error") {
      showError(ev.detail || "The interviewer ran into a problem.");
    }
  }

  async function runAiTurn() {
    if (stopped()) return;
    aiBusy = true; aiStreamDone = false; stopAi = false; aiLine = null;
    hideAnswerControls();
    clearError();
    setOrb("thinking");
    aiAbort = new AbortController();
    try {
      const res = await fetch(`/api/interviews/${interviewId}/ai-turn`, { method: "POST", signal: aiAbort.signal });
      if (!res.ok) throw new Error(await readError(res));
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buf = "";
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        let nl;
        while ((nl = buf.indexOf("\n")) >= 0) {
          const line = buf.slice(0, nl).trim();
          buf = buf.slice(nl + 1);
          if (line) handleAiEvent(JSON.parse(line));
        }
      }
    } catch (e) {
      if (e.name !== "AbortError") {
        console.error(e);
        showError("Couldn't reach the AI interviewer. " + (e.message || ""));
      }
    }
    aiStreamDone = true;
    maybeFinishAiTurn();
  }

  // One-off spoken interruption: the wrap-up warning, or the closing line when time is up.
  async function speakInterrupt(kind) {
    stopAiOutput();
    stopAi = false;
    hideAnswerControls();
    setOrb("thinking");
    interruptSpeaking = true;
    try {
      await pendingUpload;                         // keep the transcript in order
      const res = await fetch(`/api/interviews/${interviewId}/interrupt`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ kind }),
      });
      if (!res.ok) throw new Error(await readError(res));
      const text = U.base64ToUtf8(res.headers.get("X-AI-Text-Base64"));
      const bytes = new Uint8Array(await res.arrayBuffer());
      // A late wrap-up warning is dropped if time ran out or the interview was ended meanwhile.
      const drop = kind === "wrap_up" ? (stopped() || timeUp) : ended;
      if (!drop) {
        aiLine = createLine("AI");
        await playItem({ text, bytes, duration: U.wavDurationSeconds(bytes) });
      }
    } catch (e) {
      console.error(e);
    } finally {
      interruptSpeaking = false;
    }
    if (kind === "wrap_up" && !stopped()) {
      if (timeUp) { await concludeInterview("time_up"); return; }   // time ran out during the warning
      setOrb("idle");
      showAnswerControls();
    }
  }

  // ── your answer ─────────────────────────────────────────────────────────
  function renderUser() {
    if (userLine) { userLine.textEl.textContent = userShown.join(" "); transcriptEl.scrollTop = transcriptEl.scrollHeight; }
  }
  function stepUser() {
    userShown = U.stepWords(userShown, userTarget);
    renderUser();
    if (U.sameWords(userShown, userTarget)) { clearInterval(userStepTimer); userStepTimer = null; }
  }
  function animateUserText(text) {
    userTarget = text.split(/\s+/).filter(Boolean);
    if (!userStepTimer && !U.sameWords(userShown, userTarget)) userStepTimer = setInterval(stepUser, 80);
  }
  function clearUserTimer() { if (userStepTimer) { clearInterval(userStepTimer); userStepTimer = null; } }
  function finalizeUserLine(text) {
    clearUserTimer();
    if (userLine) { userLine.textEl.textContent = text; userLine.line.classList.remove("live"); }
    userLine = null; userShown = []; userTarget = [];
  }
  function discardUserLine() {
    clearUserTimer();
    if (userLine) userLine.line.remove();
    userLine = null; userShown = []; userTarget = [];
  }

  function startPartialLoop() {
    const myId = recordingId;
    partialTimer = setInterval(async () => {
      if (!isRecording || partialBusy || myId !== recordingId || !recordedChunks.length) return;
      const blob = new Blob(recordedChunks, { type: recordingMime });
      if (blob.size < 6000) return;
      partialBusy = true;
      try {
        const form = new FormData();
        form.append("audio", blob, "partial.webm");
        const res = await fetch(`/api/interviews/${interviewId}/partial-transcript`, { method: "POST", body: form });
        if (res.ok && isRecording && myId === recordingId) animateUserText((await res.json()).text || "");
      } catch (e) { /* drafts are best-effort */ }
      partialBusy = false;
    }, 1200);
  }
  function stopPartialLoop() { if (partialTimer) { clearInterval(partialTimer); partialTimer = null; } }
  function releaseStream() { if (activeStream) { activeStream.getTracks().forEach((t) => t.stop()); activeStream = null; } }

  async function startRecording() {
    clearError();
    if (!window.isSecureContext || !navigator.mediaDevices) {
      showError(`The browser blocks the microphone because this page is open at "${location.host}". Open http://localhost:8000 instead (not 0.0.0.0 or an IP address).`);
      return;
    }
    try {
      activeStream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch (e) {
      const reasons = {
        NotAllowedError: "Microphone permission is blocked. Click the lock/site-settings icon in the address bar, set Microphone to Allow, then reload the page. Also check Ubuntu Settings > Privacy > Microphone.",
        NotFoundError: "No microphone was found on this computer. Check that one is plugged in and selected in Ubuntu Sound settings.",
        NotReadableError: "Your microphone is being used by another app. Close it and try again.",
      };
      showError(reasons[e.name] || `Couldn't access your microphone (${e.name}: ${e.message}).`);
      return;
    }
    if (stopped() || timeUp) { releaseStream(); return; }
    recordedChunks = [];
    recordingId += 1;
    recordingMime = MediaRecorder.isTypeSupported("audio/webm;codecs=opus") ? "audio/webm;codecs=opus" : "audio/webm";
    mediaRecorder = new MediaRecorder(activeStream, { mimeType: recordingMime });
    mediaRecorder.ondataavailable = (e) => { if (e.data && e.data.size > 0) recordedChunks.push(e.data); };
    mediaRecorder.start(1000);                        // a chunk per second -> drafts while you talk
    isRecording = true;
    recordBtn.textContent = "Stop & send answer";
    setOrb("listening");
    userLine = createLine("USER");
    userLine.line.classList.add("live");
    userShown = []; userTarget = [];
    startPartialLoop();
  }

  function stopRecorder() {
    return new Promise((resolve) => {
      if (!mediaRecorder || mediaRecorder.state === "inactive") return resolve();
      mediaRecorder.onstop = () => resolve();
      mediaRecorder.stop();
    });
  }

  // Stops the mic, uploads the recording, and resolves with the final transcript.
  function finishAnswer() {
    isRecording = false;
    recordBtn.textContent = "Start answering";
    stopPartialLoop();
    const job = (async () => {
      uploading = true;
      try {
        await stopRecorder();
        releaseStream();
        setOrb("transcribing");
        const form = new FormData();
        form.append("audio", new Blob(recordedChunks, { type: recordingMime }), "answer.webm");
        const res = await fetch(`/api/interviews/${interviewId}/user-turn`, { method: "POST", body: form });
        if (!res.ok) throw new Error(await readError(res));
        const text = (await res.json()).text;
        finalizeUserLine(text);
        return text;
      } catch (e) {
        discardUserLine();
        throw e;
      } finally {
        uploading = false;
      }
    })();
    pendingUpload = job.catch(() => {});
    return job;
  }

  async function afterUserAnswer() {
    if (stopped()) return;
    if (timeUp) { await concludeInterview("closing"); return; }   // they finished their last answer
    if (pendingWrapUp) { pendingWrapUp = false; await speakInterrupt("wrap_up"); return; }
    await runAiTurn();
  }

  async function onRecordClick() {
    if (stopped()) return;
    if (!isRecording) { if (timeUp) return; await startRecording(); return; }
    try {
      await finishAnswer();
    } catch (e) {
      showError("Couldn't process your answer. " + (e.message || ""));
      if (timeUp) { await concludeInterview("time_up"); return; }
      showAnswerControls();
      return;
    }
    await afterUserAnswer();
  }

  // ── ending ──────────────────────────────────────────────────────────────
  async function endInterview(status) {
    if (ended) return;
    ended = true; closing = true;
    clearInterval(timerInterval); clearTimeout(graceTimer);
    stopPartialLoop(); stopAiOutput(); releaseStream();
    setOrb("finished");
    startControls.style.display = answerControls.style.display = liveControls.style.display = "none";
    wrapBanner.style.display = "none";

    const titles = { COMPLETED: "Interview complete", QUIT: "Interview ended early", TIME_EXPIRED: "Time's up" };
    const answers = transcriptEl.querySelectorAll(".transcript-line.user").length;
    endedTitle.textContent = titles[status] || "Interview ended";
    endedSummary.textContent = `You spoke for ${fmt(secondsElapsed)} and gave ${answers} answer${answers === 1 ? "" : "s"}.`;
    reportLink.href = `/interviews/${interviewId}/report`;
    endedPanel.style.display = "block";

    try {
      await fetch(`/api/interviews/${interviewId}/end`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status, actual_duration: secondsElapsed }),
      });
    } catch (e) { console.error(e); }
    pollEvaluation();
  }

  async function pollEvaluation() {
    const messages = {
      PENDING: "Your interviewer is writing your performance report. This takes 1 to 3 minutes.",
      NONE: "Your interviewer is writing your performance report. This takes 1 to 3 minutes.",
      COMPLETED: "Your performance report is ready.",
      SKIPPED: "There weren't enough spoken answers to write a report.",
      FAILED: "The report couldn't be written. Open it to try again.",
    };
    for (let i = 0; i < 300; i++) {
      try {
        const res = await fetch(`/api/interviews/${interviewId}/evaluation-status`);
        if (res.ok) {
          const data = await res.json();
          evalStatus.textContent = messages[data.status] || "";
          if (data.status === "COMPLETED") reportLink.classList.add("btn-ready");
          if (["COMPLETED", "SKIPPED", "FAILED"].includes(data.status)) return;
        }
      } catch (e) { /* keep polling */ }
      await new Promise((r) => setTimeout(r, 4000));
    }
  }

  async function manualEnd() {
    if (ended || closing || concluding) return;
    if (!confirm("End this interview now?")) return;
    closing = true;
    hideAnswerControls();
    stopAiOutput();
    if (isRecording) { try { await finishAnswer(); } catch (e) { /* too short: ignore */ } }
    else { await pendingUpload; }
    await endInterview(secondsElapsed >= TOTAL_SECONDS * 0.5 ? "COMPLETED" : "QUIT");
  }

  // ── wiring ──────────────────────────────────────────────────────────────
  startBtn.addEventListener("click", async () => {
    startBtn.disabled = true;
    clearError();
    startControls.style.display = "none";
    liveControls.style.display = "flex";
    await runAiTurn();
  });
  recordBtn.addEventListener("click", onRecordClick);
  endBtn.addEventListener("click", manualEnd);

  window.addEventListener("beforeunload", () => {
    if (!ended && secondsElapsed > 0) {
      navigator.sendBeacon(`/api/interviews/${interviewId}/end`,
        new Blob([JSON.stringify({ status: "QUIT", actual_duration: secondsElapsed })], { type: "application/json" }));
    }
  });
});
