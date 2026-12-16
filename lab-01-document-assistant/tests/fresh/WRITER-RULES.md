# Fresh-set question writer rules (WP-4c, step 1)

You write NEW answerable questions about one part of the public-domain book "The Strange Case of Dr. Jekyll and Mr. Hyde" (Project Gutenberg #43), chapters 1-5 excerpt. You see ONLY the files in your working directory: this file, the corpus excerpt (corpus/pg43-chapters-1-5.txt), the helper paras.py, and EXCLUDE.txt. Do not open, list or search any other path on this machine (no repository, no other work directory, no parent directory, no results or output files of any kind). Write only into your own out/ folder. No network (do not use web_search or web_fetch). Use python3 -B.

## What a question is (the WP-1 test-set rules)
- Answerable: the full answer is contained in ONE paragraph of the excerpt. A paragraph is a blank-line-delimited block of corpus/pg43-chapters-1-5.txt. That paragraph is the gold passage.
- Exactly one gold paragraph: no other paragraph in the whole excerpt (all five chapters) may be an equally valid answer. Before you finish, search the excerpt for the key names and phrases of each question and make sure no second paragraph answers it.
- Self-contained: the question names its subject (who, which scene or object) so a reader who knows the book can answer it without seeing the passage. Never say "in this passage", "in the paragraph", or refer to paragraph numbers.
- A real question a user would ask about the book: not a yes/no question, not a request to quote a line, not a trick. Wording should be your own, not a copy of a long run of words from the paragraph.
- kind is one of: character, event, setting, dialogue.
- reference_answer_note: one or two sentences giving the answer, supported by the gold paragraph (a short quote with quotation marks is fine).
- The gold paragraph must be an ELIGIBLE paragraph: at least 20 words and not listed in EXCLUDE.txt (the listed paragraphs are already used by other questions). paras.py eligible lists them.

## Your assignment
Your assignment (chapter, the range of paragraph numbers you may use, and the number of questions N) is in your first message. Pick N different eligible paragraphs inside your range. Use at least two different kinds when N is 4 or more. The paragraph choice and the wording are yours; choose paragraphs you find substantive, not ones you guess are easy or hard for any particular search method. You have not been told anything about how the questions will be used, and you must not try to find out.
If, after checking, fewer than N eligible paragraphs in your range can carry a question that has exactly one answering paragraph, write fewer and say which paragraphs you rejected and why in your final message. Do not write a weak question to reach N.

## Helper
python3 -B paras.py CHAPTER            prints every paragraph of that chapter as: CHAPTER, paragraph number, line range, word count, text.
python3 -B paras.py CHAPTER N          prints paragraph N only.
python3 -B paras.py eligible CHAPTER LO HI   lists the eligible paragraphs of that chapter with numbers LO to HI (number and word count).
python3 -B paras.py search WORD...     prints chapter, paragraph number and a short context for every paragraph of the whole excerpt that contains ALL the given words (case-insensitive), for the uniqueness check.

## Output
Write out/draft.json: a JSON list of objects (N of them, or fewer as above), each with exactly these keys:
{"chapter": <int>, "paragraph_in_chapter": <int>, "question": "<text>", "kind": "character|event|setting|dialogue", "reference_answer_note": "<text>", "uniqueness_check": "<the words you searched with paras.py search and what you found: which paragraphs contain them, and why only the gold paragraph answers the question>"}
Use plain double quotes for JSON; the curly quotes of the corpus may appear inside strings. Validate the file by loading it with python3 -B -c "import json;print(len(json.load(open('out/draft.json'))))" before you finish. Your final message: the questions in one line each (number, chapter, paragraph, kind, question) and any doubt you have about uniqueness.
