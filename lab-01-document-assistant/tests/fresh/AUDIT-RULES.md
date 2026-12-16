# Fresh-set question audit rules (WP-4c, step 1)

You audit questions about one part of "The Strange Case of Dr. Jekyll and Mr. Hyde" (Project Gutenberg #43, chapters 1-5 excerpt). You see ONLY the files in your working directory: this file, corpus/pg43-chapters-1-5.txt, paras.py, and questions.json (the questions with their intended gold paragraph). Do not open, list or search any other path on this machine (no parent directory). Write only into out/. No network (do not use web_search or web_fetch). python3 -B.

For each question decide, by reading the corpus and using paras.py (including "paras.py search WORD..."):
1. FULL ANSWER: does the gold paragraph alone contain the full answer to every part of the question (a two-part question needs both parts)? Is the reference_answer_note correct and supported by that paragraph?
2. UNIQUE: is there any OTHER paragraph anywhere in the whole excerpt (chapters 1-5) that answers the question equally well or also answers it? Search for the key names, objects and phrases and quote what you find.
3. SELF-CONTAINED: could a reader who knows the book answer it without seeing the passage? Does it refer to "the passage", paragraph numbers, or hidden context?
4. FAIR: is it a real question (not yes/no, not a request to quote), and is the wording not a long verbatim copy of the paragraph?
Verdict per question: OK, or DEFECT with one concrete minimal fix (a rewording, or drop the question). Be strict and give evidence: the exact lines or quotes. Do not suggest changes you cannot justify from the text.

Write out/audit.md: a short table (id, verdict, one-line reason) followed by a section per question with the evidence. Your final message: the table only.
