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
