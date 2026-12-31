# 0010. Word matching, not embeddings, to use the resume

**Choice:** for each new topic, `app/services/grounding.py` finds the best-fitting piece of the
resume or job description with BM25 word matching, and the question is linked to it.

**Why not embeddings:** a resume is a page or two. Embeddings would need another model in
memory and more waiting, on a computer that already runs three. A small list of related words
("production" also looks for "deployed", "Docker") covers the common gaps.

**When nothing fits,** nothing is quoted. A forced link sounds worse than none.

**Cost:** it misses matches that use entirely different words.
