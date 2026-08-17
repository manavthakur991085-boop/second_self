# SecondSelf Edge Cases & Corner Scenarios

This document captures the key edge cases, failure modes, and recovery behaviors for the SecondSelf project based on the architecture and implementation plan. It is intended to be used as a working checklist during implementation and QA.

---

## 1. General Project Principles to Preserve

- Raw captures are immutable and should never be overwritten.
- Re-running any stage must be idempotent where possible.
- `wiki/` files are the source of truth for human-readable knowledge.
- Generated artifacts like embeddings, links, and `graph.json` should be regenerable.
- The system should fail safely: degrade gracefully, log issues, and avoid data corruption.

---

## 2. Capture Pipeline Edge Cases

### 2.1 `capture.py` input validation

| ID | Scenario | Risk | Expected behavior |
|-----|----------|------|-------------------|
| C-01 | Empty note text submitted | Creates useless capture | Reject with clear validation error and exit code 1 |
| C-02 | Link input is malformed or non-HTTP URL | Bad raw data | Reject or store minimal metadata with warning |
| C-03 | File path does not exist | Failed capture | Abort with explicit error and no incomplete folder |
| C-04 | File is huge or unreadable | Memory/disk failure | Warn, truncate if needed, or fail without corrupting raw data |
| C-05 | Same note captured twice with identical text | Duplicate records | Keep both if they are separate captures, but avoid accidental duplicate IDs |
| C-06 | Special characters in note content | Broken filenames or JSON encoding | Sanitize only for storage; preserve original content in raw files |
| C-07 | Unsupported file type | Incomplete processing later | Record type as unsupported and store metadata + original file info |
| C-08 | Raw capture folder path already exists | Collision on generated ID | Ensure unique ID generation includes timestamp + UUID |
| C-09 | Content hash mismatch after writing | File corruption | Recompute hash and compare; fail if mismatch |
| C-10 | Network unavailable while fetching link metadata | Incomplete link capture | Still save URL and basic metadata; mark title fetch as failed |

### 2.2 Capture storage

| ID | Scenario | Risk | Expected behavior |
|-----|----------|------|-------------------|
| C-11 | `raw/` directory missing | Pipeline cannot start | Create required directories at repo setup or fail with actionable message |
| C-12 | `meta.json` missing required fields | Broken downstream processing | Validate meta schema before accepting as valid capture |
| C-13 | `content.txt` is empty but meta file exists | Silent bad data | Reject or flag as invalid capture |
| C-14 | Original file copied with same name as another file | Overwrite risk | Store under unique capture folder instead of flat naming |
| C-15 | File extension unexpectedly changes | content type confusion | Use captured file extension from original, not guessed extension only |

---

## 3. Classification Pipeline Edge Cases

### 3.1 Input and file processing

| ID | Scenario | Risk | Expected behavior |
|-----|----------|------|-------------------|
| CL-01 | Raw capture folder is malformed | Broken classification | Skip invalid captures and log an error |
| CL-02 | A capture has already been classified | Duplicate wiki notes | Skip it by checking `wiki/_index.json` or note ID match |
| CL-03 | Empty raw content from link or file | Classify fails or produces empty summary | Fallback to source title / extracted text and warn |
| CL-04 | PDF extraction returns blank text | Low-quality classification | Fall back to filename and metadata, mark review needed |
| CL-05 | LLM returns invalid JSON | Pipeline break | Retry up to 3 times and log structured error |
| CL-06 | LLM returns a category outside PARA | Wrong folder placement | Reject output and re-prompt or log invalid classification |
| CL-07 | Tags payload is empty or malformed | Missing metadata | Default to empty list or generic tags and continue |
| CL-08 | Summary too long or too short | Poor note quality | Enforce normalization and fallback formatting |
| CL-09 | Title contains illegal filename characters | Broken markdown file naming | Sanitize title for filename while keeping original title in frontmatter |
| CL-10 | `wiki/` folder does not exist | Pipeline crash | Create missing directories automatically |

### 3.2 Idempotence and repeats

| ID | Scenario | Risk | Expected behavior |
|-----|----------|------|-------------------|
| CL-11 | Running `classify.py` twice | Duplicate wiki files | Check if note ID already exists before writing |
| CL-12 | `wiki/_index.json` is stale or corrupted | Index mismatch | Rebuild index from filesystem; do not trust stale data blindly |
| CL-13 | Multiple raw captures share same hash | Duplicate content in different origins | Accept as distinct captures but flag near-duplicate content |
| CL-14 | Classification partially succeeds but file write fails | Inconsistent state | Write atomically or rollback partial output |

### 3.3 External dependency failures

| ID | Scenario | Risk | Expected behavior |
|-----|----------|------|-------------------|
| CL-15 | GROQ API key missing | Full classification fails | Show friendly configuration error and stop before writing data |
| CL-16 | API rate limit / throttling | Temporary failure | Retry with backoff, then log failure per capture |
| CL-17 | Network timeout / API outage | Intermittent failure | Retry up to 3x; continue others rather than halting all processing |
| CL-18 | Classification output includes unsupported markdown or YAML | Invalid wiki file | Sanitize frontmatter and preserve content body |

---

## 4. Linking & Embedding Edge Cases

### 4.1 Embeddings

| ID | Scenario | Risk | Expected behavior |
|-----|----------|------|-------------------|
| L-01 | Embedding model unavailable or not installed | Linking fails | Raise clear dependency error and stop with actionable setup steps |
| L-02 | One note has no embedding | Missing similarity data | Skip it and create embedding before comparison |
| L-03 | Embedding file exists but is corrupted | Broken similarity results | Regenerate embedding and replace bad file |
| L-04 | Note body has too little content | Weak embedding quality | Use title + summary + first 500 tokens fallback |
| L-05 | Large note causes memory issues | CPU / RAM pressure | Batch process notes and avoid loading all embeddings at once if unnecessary |
| L-06 | `metadata/embeddings/` folder missing | Link script fails | Create directory if absent |

### 4.2 Similarity and links

| ID | Scenario | Risk | Expected behavior |
|-----|----------|------|-------------------|
| L-07 | Similarity threshold is too low or too high | Poor link quality | Keep threshold configurable; test against real notes before finalizing |
| L-08 | Self-link is generated | Noisy graph | Skip comparison when `id_a == id_b` |
| L-09 | Duplicate links appear | Repeated `[[id]]` entries | Deduplicate before writing frontmatter or body |
| L-10 | Existing link already present | Duplicate edge in metadata | Check before adding and avoid repeated edges |
| L-11 | Note file cannot be parsed due to malformed YAML frontmatter | Link updates fail | Log warning and skip only that note instead of crashing entire batch |
| L-12 | Similarity returns NaN or invalid values | Broken edge generation | Ignore invalid scores and log sanitization |
| L-13 | Linking script runs before classification | No notes to link | Stop with clear message: classify first |
| L-14 | `metadata/links.json` missing or corrupted | Broken graph build | Rebuild from wiki files and note metadata instead of trusting stale JSON |

### 4.3 Batch processing

| ID | Scenario | Risk | Expected behavior |
|-----|----------|------|-------------------|
| L-15 | One note fails embedding generation | Entire batch aborts unexpectedly | Continue processing others; track per-note failure log |
| L-16 | Existing notes added later are not linked | Partial graph | Run `link_all_notes()` after each batch so new notes are enrolled |
| L-17 | Semantic link between unrelated notes is strong by accident | False positive relation | Use threshold tuning and manual review for weak edges |

---

## 5. Graph Generation Edge Cases

### 5.1 Data parsing

| ID | Scenario | Risk | Expected behavior |
|-----|----------|------|-------------------|
| G-01 | `wiki/**/*.md` includes non-note files or hidden files | Incorrect graph nodes | Exclude `_index.json` and other non-note artifacts |
| G-02 | Some notes are missing frontmatter | Broken node parse | Read body-only fallback; warn and continue |
| G-03 | Wikilink references a note that does not exist | Broken edge | Log warning and skip orphan edge |
| G-04 | Frontmatter `links` contains duplicates | Redundant edges | De-duplicate edge list before export |
| G-05 | Graph file is missing or generated empty | Frontend has nothing to render | Emit clear error and allow rebuild |
| G-06 | Node `id` duplicates across categories | Ambiguous graph | Enforce unique note IDs, reject collisions |
| G-07 | Markdown contains malformed `[[wikilink]]` patterns | Broken parser | Use a tolerant regex and skip invalid matches |

### 5.2 Graph export

| ID | Scenario | Risk | Expected behavior |
|-----|----------|------|-------------------|
| G-08 | `graph.json` is stale compared to `wiki/` | UI reflects old links | Regenerate graph after each pipeline or provide a rebuild action |
| G-09 | Large graph slows browser rendering | UI performance degradation | Cap nodes/edge density or use simplified display for large sets |
| G-10 | Some notes have missing summaries or labels | Display gaps | Use fallback label from file name or title |
| G-11 | Node categories do not match expected set | Graph colors inconsistent | Enforce known PARA categories only |
| G-12 | Weighting values are negative or invalid | Visual distortion | Normalize and clamp weights to valid range |

### 5.3 Frontend rendering

| ID | Scenario | Risk | Expected behavior |
|-----|----------|------|-------------------|
| G-13 | Browser cannot load local `graph.json` because of CORS restrictions | Graph fails to load | Serve via local file or appropriate web server; avoid cross-origin issues |
| G-14 | Graph HTML is opened directly and fetch fails | Blank graph | Provide explicit instructions or local server fallback |
| G-15 | Many nodes overlap visually | Hard to interpret graph | Use force-directed layout and node-size scaling |
| G-16 | Hover or click fails on a node | Interactivity break | Validate DOM and ensure edge/node IDs are mapped correctly |
| G-17 | `vis-network` library not loaded | Graph not rendered | Check CDN/network access and fail gracefully with message |

---

## 6. Ask / Retrieval Edge Cases

### 6.1 Query handling

| ID | Scenario | Risk | Expected behavior |
|-----|----------|------|-------------------|
| Q-01 | Empty question submitted | Invalid query | Reject with friendly validation error |
| Q-02 | Question is too vague | Low-quality retrieval | Return no-answer or ask for more specificity |
| Q-03 | Question mentions unrelated or misspelled terms | Retrieval misses valid notes | Use embedding search with fuzzy/noisy query tolerance where feasible |
| Q-04 | User asks for current info not contained in notes | Hallucinated answer risk | Force answer to be derived only from context and say insufficient information |

### 6.2 Retrieval quality

| ID | Scenario | Risk | Expected behavior |
|-----|----------|------|-------------------|
| Q-05 | No note meets similarity threshold | Empty result set | Return a clear “not enough information” failure message |
| Q-06 | Only low-similarity but relevant notes exist | Missed answer | Use fallback threshold tuning or a second-pass broader retrieval |
| Q-07 | Retrieved note set is too large | Prompt context overflow | Enforce top-k and token budget limits |
| Q-08 | Note snippets are too long | LLM prompt exceeds token limit | Keep truncated snippets with source IDs and summaries |
| Q-09 | One retrieved note is stale or mismatched to question | Wrong answer | Check score ordering and include only sources above minimum threshold |

### 6.3 LLM synthesis

| ID | Scenario | Risk | Expected behavior |
|-----|----------|------|-------------------|
| Q-10 | LLM response hallucinates unsupported facts | Incorrect answer | Prompt clearly: answer using only retrieved context |
| Q-11 | LLM refuses to answer because of missing context | Poor UX | Rephrase as “I don’t have enough information in your notes” |
| Q-12 | API key missing for Groq | Ask fails | Show friendly error in Streamlit and CLI |
| Q-13 | API timeout or transient error | User sees broken response | Retry with exception handling and graceful fallback |

---

## 7. Streamlit App & Deployment Edge Cases

### 7.1 App startup

| ID | Scenario | Risk | Expected behavior |
|-----|----------|------|-------------------|
| S-01 | `GROQ_API_KEY` not set | App startup with broken features | Show friendly error and disable ask actions |
| S-02 | Environment differs from local machine | Dependency mismatch | Use `requirements.txt` and a clean venv setup |
| S-03 | App runs without `graph.json` | Empty graph panel | Show fallback warning and provide rebuild button |
| S-04 | User opens app on public deploy with private data | Privacy exposure | Use sanitized demo dataset or explicit privacy warning |

### 7.2 User actions

| ID | Scenario | Risk | Expected behavior |
|-----|----------|------|-------------------|
| S-05 | User submits empty capture form | Invalid data | Reject and provide inline validation |
| S-06 | User uploads unsupported file type | Unexpected behavior | Display friendly message and skip processing |
| S-07 | User clicks “Run Pipeline” while LLM is unavailable | Partial failure | Show progress and do not leave app in inconsistent state |
| S-08 | User triggers capture/classify/link repeatedly | Duplicate entries | Ensure idempotence checks and avoid duplicate processing |
| S-09 | App loads a stale `graph.json` after new notes are added | Confusing UX | Rebuild or refresh graph after pipeline runs |

### 7.3 Deployment

| ID | Scenario | Risk | Expected behavior |
|-----|----------|------|-------------------|
| S-10 | Public deployment uses real private notes | Sensitive data leak | Prefer demo/sanitized dataset for public sharing |
| S-11 | Secrets not properly set in hosting provider | Runtime error | Validate env setup before deployment |
| S-12 | Large metadata or raw capture set fails to deploy | Storage limits | Keep generated outputs in repo or provide rebuild instructions |
| S-13 | Cloud environment cannot access external CDN | Graph JS fails to load | Bundle assets locally or use a fallback loader |

---

## 8. Data Integrity & Recovery Edge Cases

| ID | Scenario | Risk | Expected behavior |
|-----|----------|------|-------------------|
| D-01 | `wiki/_index.json` becomes out of sync | Missing or duplicate notes | Rebuild index from real wiki files |
| D-02 | `metadata/links.json` contains invalid edges | Broken graph logic | Validate edges and drop malformed entries |
| D-03 | Raw capture gets modified after classification | Data drift | Treat raw as immutable; never mutate after capture |
| D-04 | Partial write during `classify.py` or `link.py` | Half-created notes or corrupted metadata | Use atomic writes and temp files when possible |
| D-05 | Same note appears in multiple PARA categories | Conflicting knowledge organization | Enforce one canonical category and log conflicts |
| D-06 | Manual edits to generated markdown break frontmatter parsing | System misreads notes | Log error and recover from backup or regenerate metadata |

---

## 9. Operational Edge Cases

| ID | Scenario | Risk | Expected behavior |
|-----|----------|------|-------------------|
| O-01 | Repo is cloned without `.env` | App fails at runtime | Provide `.env.example` and friendly setup instructions |
| O-02 | Python version mismatch | Dependency errors | Require Python 3.11+ per implementation plan |
| O-03 | `requirements.txt` incomplete | Package import errors | Validate dependency list during setup |
| O-04 | User runs pipeline with no data in `raw/` | Empty processing result | Skip gracefully and report “no new captures found” |
| O-05 | One capture fails but others succeed | User loses trust in pipeline | Log failures without halting the full run unless process is critical |

---

## 10. Minimum Acceptance Test Matrix

Use these as the minimum regression checks before claiming the project is working:

1. Capture a valid note, valid link, and valid file.
2. Attempt invalid input: empty note, bad URL, missing file path.
3. Run classification twice and confirm idempotence.
4. Force a malformed LLM response and confirm retry + log behavior.
5. Create a note with no relevant neighbors and verify no false links.
6. Create a note with a strong semantic match and verify reciprocal linking.
7. Build graph from notes with orphan wikilinks and ensure warnings are not fatal.
8. Ask a question with no matching context and confirm graceful fallback.
9. Run the app with no `GROQ_API_KEY` and verify a friendly warning.
10. Deploy with a sanitized public dataset and verify the public app loads without exposing private data.

---

## 11. Recommended Implementation Rules

- Treat every pipeline stage as retryable and loggable.
- Write all generated metadata in a recoverable form.
- Validate inputs before writing to `raw/`, `wiki/`, or `metadata/`.
- Keep each stage independent: capture, classify, link, graph, ask.
- Use a single source of truth for note identity: the capture ID.
- Always prefer “skip + warn” over “crash + corrupt state” for non-critical data issues.

---

## 12. Final Risk Summary

The highest-risk scenarios are:

- malformed or duplicate capture IDs
- broken/partial LLM outputs
- failed embeddings or invalid similarity scores
- orphan wikilinks or stale graph metadata
- empty retrieval results and hallucinated answer risk
- sensitive data exposure in a public deployment

These areas should be treated as first-class QA items before each phase is considered complete.
