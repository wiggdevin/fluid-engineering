# FluidVoice Engineering

A local, optional dictation style for FluidVoice 1.6.14 on Apple Silicon. Press Control–Option–Command–E to start and press it again to finish in toggle mode. In hold mode release to finish. Normal dictation stays on Fluid-1. Review the inserted text before sending.

## What the style does

FluidVoice handles recording, transcription and insertion. It sends the custom profile's JSON transcript to a loopback provider. The provider uses local Ollama with Qwen 3.5 4B, thinking disabled. The editor reconstructs the output from source words and uses the model for punctuation, sentence capitalization and paragraph breaks. The small glossary requires nearby technical context. “Quinn model” and “Quinn needs help” should resolve differently.

The provider accepts OpenAI-compatible chat completions on 127.0.0.1:11472 and sends inference only to 127.0.0.1:11434. It keeps no request history. FluidVoice's own history, dictionary and final text formatting still apply. There is no new screen reader, external model fallback, agent hook or auto-submit. The active editor will see the text you dictate. A terminal may interpret pasted newlines, so review in an editable draft.

The formatter may return the input unchanged. Examples include literal text, multiline input, a busy model, an invalid completion and model errors. It does not detect whether a person actually meant to run a command. Punctuation and homophone corrections still require judgment. FluidVoice assigns a style hotkey to its secondary dictation selection when used.

## Local operation

Run from this checkout with the host's mise Python 3.12 and Xcode command-line tools. Ollama needs the local qwen3.5:4b model. No package installs are required.

    mise exec -- python3 -m unittest -q
    mise exec -- python3 install.py plan
    mise exec -- python3 install.py install
    mise exec -- python3 install.py check

The plan checks the existing configuration and constructs the proposed changes in memory. The install backs up the relevant settings, verifies a real local inference and the streaming protocol, and reloads an idle app. The login agent is com.zerosum.fluid-engineering. The runtime is a private copy under ~/Library/Application Support/ZeroSum/FluidEngineering/. Editing the checkout alone does not change the active process.

## Rollback

    mise exec -- python3 install.py remove

This removes the dedicated profile, connection and login agent. Backups and the retired runtime remain under ~/Backups/fluidvoice/engineering/. Ollama models are left installed. The pilot is scoped to the tested FluidVoice version. If the app changes versions, review the current settings format first. Do not replace the entire preferences file with a partial backup.

## Checks

    mise exec -- python3 smoke.py
    mise exec -- python3 compare.py

The first uses both chat response formats. The second runs fixed synthetic examples directly through the editor at both model sizes. No personal dictations are in this repository.
