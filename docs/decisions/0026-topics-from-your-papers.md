# 0026. The resume and job description decide what is asked

**Before:** the topics came from a fixed list for each job. Your papers were only used to word a question
about one of those topics, so a skill that was only in the job ad might never come up.

**Choice** (`app/services/focus.py`): the local model picks up to four topics from the job description and three from the
resume. They take turns with the usual ones: job, resume, usual, job, and so on.

**Made-up topics can't get in.** The model has to copy the line each topic comes from, and the code checks
that the line is really in the text. The interviewer gets that line with the topic.

**When:** while you are still setting up, so there is no wait at the start, and you can see the topics and
leave some out. If the model isn't there, everything works as before ([0010](0010-word-matching-for-the-resume.md)).

**Files:** PDF through `pypdf` (BSD, plain Python, nothing else needed). Word files are opened with Python's own zip and XML
tools. Files are recognised by what is in them, at most 5 MB, read in memory and never stored; only the
text is kept with the interview.

**Cost:** 10 to 20 seconds of work for each paper. A scan has no text in it, so it has to be pasted.
