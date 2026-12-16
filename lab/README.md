# Offline evaluation only

The live provider never imports this directory. The helper accepts a simulated application name and one text sample and selects fixed editing reminders. It cannot inspect the screen, window title, clipboard, files or history. The caller must keep every existing input and output check. This preview does not supply approval or change the selected model.

Run the boundary tests with the repository Python. The formatter tests run separately as part of the same suite.

    mise exec -- python3 -m unittest -q test_context_preview
    mise exec -- python3 -m unittest -q

The opt-in dictation-to-prompt skill lives at `.agents/skills/dictation-to-prompt` with a project-local Claude link. Its rubric governs offline selection. Neither the skill nor the preview automatically intercepts prompts.

Before wiring up the provider, evaluate a trusted foreground app identifier captured at dictation start. Discard it on a focus change, missing permission or unknown app. Keep the original transcript and all safety checks. Confirm rubric thresholds against fresh examples on the target machines before enabling a new model. Keep auto-send off.

## Practice

Open [the practice page](practice/index.html) in a browser. It uses the existing dictation shortcut or typed input. No microphone capture, account, local model or new service is required. Navigate through two takes, highlighting evidence for each applicable checklist item. Ratings describe confirmed details in a practice prompt. They cannot measure education, engineering seniority or the model's quality. Saved browser records contain a date, domain, task type, drill status and the two checklists. Export by filter, clear scores from Progress, or start over to discard unsaved text. Source files load adjacent scripts and styles. The bundled copy embeds the assets. Neither version transmits the text. Score changes require browser storage and Web Locks on localhost or a supported file origin. FluidVoice and browser-level features have their own settings.

## Training with reviewed edits

Keep raw notes, reviewer output, learned weights and evaluation records in the private FluidVoice research archive. The live provider does not load research checkpoints.

1. Compare each proposed edit with the exact original substring and its surrounding request. Record two independent judgments. Use matching yes and no votes to teach the single-edit decision. Set aside linked changes and disagreements. Moving a qualifier needs its destination and its removal to be evaluated together.
2. Group every version of a dictation under the same source before fitting. Screen for lexical overlap across training, validation and replay. Build proposal patterns on training groups only. Measure how many endorsed changes can be found without supplying the answer. Counting only decisions on supplied suggestions can hide a failed proposer.
3. For a complete rewrite, have one instructor draft and a second review. Preserve the actor, condition and affected action as a unit. Check every named topic, even when it appears as a sentence fragment. Track whether each accepted target would also pass the output checks. Keep a record of incompatible targets.
4. The joint experiment used a low-rank adapter on the last four layers of a local Qwen3.5 9B model. Each group of 18 updates combined 12 whole drafts with three positive and three negative decisions. Select checkpoints on source-disjoint validation data. Stop after three batches without a gain or 144 updates. Lower training loss does not demonstrate rewrite quality.
5. Freeze a selected candidate before replay. Count each eligible fallback, timeout and copy as a miss. Report protected inputs separately. Score complete drafts blind with reviewers independent of the instructors. Never extrapolate a screened subset to all notes. Keep model execution time separate from mic release to visible insertion.

The [release rubric](../.agents/skills/dictation-to-prompt/references/rubric.md) controls deployment. The experiments above have not qualified for use with the shortcut. Keep the final evaluation bank sealed while development checks fail.

## Intent preservation experiments

The local research archive holds two additional designs. Neither is imported by the provider. The word tagger uses frozen Qwen token states, two temporal convolutions and separate decisions for deletions, punctuation and capitalization. Its renderer copies the original words in order and applies local vetoes. A second adapter gives greater training weight to roles, modals, conditions, numbers and short standalone topics. Its post-generation checks compare the ordered markers and the nearby content of a condition. Word checks alone cannot tell which action a condition qualifies.

For a follow-up experiment, measure the following before fitting.

- Give the renderer the reference actions on each **development** source. Report the number of notes with a reachable reference change per operation. If there are none, mark that selection measure uninformative. In this study the final word rules could express no reference edit on any of the six development notes. Keeping the copy baseline supplied no evidence that an edit was correct.
- Feed the accepted drafts directly through the proposed runtime checks. Count rejections by cause on fitting and development partitions separately. Here the stricter checks rejected 15 of 28 fitting targets and none of six development targets. This mismatch makes validation loss a poor guide to usable coverage.
- Pair a faithful paraphrase with an example where a condition governs the wrong action. Check pronoun direction, optionality, negation and each distinct topic. Keep all versions of a source in a single partition. Preserve examples of ordinary preference and comparison when removing hesitation words.
- Compare fresh drafts with the actual installed editor using one masked review batch. Score all eligible unchanged returns as misses. Keep bypass results, synthetic controls, screened real notes and local-only notes separate. Measure latency from stop to insertion on the physical system before relying on any time claim.

## Long-note evaluation

Treat the complete recording as the unit of evaluation. Give writers the whole request with marked segment boundaries. A natural pause can occur between a condition and its action. Never infer that the segments are independent instructions.

1. Split by source before generating training labels. Keep every draft and identity example from a source in the same group. Check overlapping windows as well as the entire note. Withhold a separate group of long recordings from teachers and fitting.
2. Ask two writers to review shuffled alternatives against the source and adjacent sections. Use only jointly accepted edits that pass runtime checks. Drop disputed segments from fitting. An unresolved stutter is a poor example of clean prose.
3. Train on edited examples and copies of clean targets. Track the two validation losses separately. A lower loss on edits can conceal damage to correct text. Retain the zero-update checkpoint if no trained checkpoint clears both tests.
4. Replay on the target computer. Compare the installed editor, the same generator without fine-tuning, and a word tagger. Change the order between blocks, warm each method, record timeouts and count unchanged eligible outputs as misses. A tagger can delete a qualifier even when every remaining word is copied.
5. Judge the reassembled note. Separate mechanical coverage from correctness, keep one version of each source per grading session and test graders with deliberately misplaced conditions. Report disputes, missing evidence and local-only material separately. No offline time is evidence of the complete mic-to-editor latency.

The experiments and data remain outside the provider. See [LaserTagger](https://aclanthology.org/D19-1510/) for learning small edits from limited data and [Mind the Pause](https://aclanthology.org/2026.acl-long.2137/) for using disfluency tags to guide generation. The [Yapp Tidy model card](https://huggingface.co/struan-assembly/yapp-tidy) describes the ONNX comparison. Its additional app-specific rules are outside this baseline.
