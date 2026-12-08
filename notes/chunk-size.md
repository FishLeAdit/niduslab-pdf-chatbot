# Why this chunk size

Claude Code proposed it and wrote this note; the owner approved the plan.

## The choice

There is no fixed size. A chunk is **one concept**, and the book's structure sets
where it starts and ends:

- a definition box or a paragraph with a bold term starts a chunk;
- a paragraph or list without a bold term joins the one before it, in the same section;
- each table, figure, worked example, other box and exercise set is one chunk;
- a numbered formula stays with the text that introduces it;
- there is no overlap, because no chunk is cut in the middle of anything.

## The sizes that result

| | Tokens |
|---|---|
| Number of chunks | 268 |
| Median chunk | 64 (47 words) |
| Largest chunk | 645 (Figure 4.1.1) |
| Largest chunk that is not a figure | 271 (Table A.1.1) |
| Embedding model's input limit | 512 |

Counted with the embedding model's own tokenizer, without the section heading.

## Why

1. **The book is already written this way.** Most of it is one idea per paragraph or box.
2. **Sharper matching.** A chunk gets one vector. If it holds several definitions,
   that vector is a blend of all of them.
3. **Nothing is split.** A fixed length would cut tables, formulas and worked examples.
4. **Clearer sources.** A small chunk points to one idea in one place.
5. **It fits the model.** Text past 512 tokens is silently ignored. Only six figure
   descriptions are longer, so each is indexed as two pieces, and a match on either
   returns the whole figure.

## Main alternative

Pack neighbouring paragraphs into chunks of about 300 tokens, usually with some
overlap. Each result would carry more context, but matching would be vaguer and
each source would cover several ideas.

## The cost, and what makes up for it

- A small chunk has little context, and few words to match a reworded question.
  The section heading is added to the embedded text to help.
- Because chunks are small, many can be sent to the LLM: 15 chunks usually come to
  about 1,700 tokens.
- A joined chunk can blur its topic. The linear-model formula shares a chunk that is
  mostly about the intercept, which is the likely reason it ranked low.

## Not tested

Other chunk sizes were not built or compared. The choice rests on the book's
structure and the token limit, not on a measured comparison.
