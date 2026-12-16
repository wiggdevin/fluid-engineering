import AppKit
import Carbon
import CoreAudio
import Foundation

let bundle = "com.FluidApp.app"
let cfBundle = bundle as CFString
let action = CommandLine.arguments.last!
let keys = [
  "SavedProviders", "AvailableModelsByProvider", "SelectedModelByProvider",
  "AISettingsAddedProviderIDs", "VerifiedProviderFingerprints", "ProviderModelVerificationsV1",
  "DictationPromptProfiles", "DictationPromptConfigurations", "PromptModeSelectedPromptID",
  "SecondaryDictationPromptOff",
]
let watch = [
  "SelectedDictationPromptID", "DictationPromptOff", "HotkeyMode", "PressAndHoldMode",
  "PrimaryDictationShortcuts", "HotkeyShortcutKey", "SpokenSendEnabled",
  "AutoSendDictationShortcuts", "AppPromptBindings", "DictationPromptRoutingScope",
  "PromptModeShortcutEnabled", "CommandModeHotkeyShortcut", "RewriteModeHotkeyShortcut",
  "PromptModeHotkeyShortcut", "MeetingRecordingHotkeyShortcut", "CancelRecordingHotkeyShortcut",
  "PasteLastTranscriptionHotkeyShortcut",
]
func stop(_ why: String) -> Never {
  FileHandle.standardError.write(Data((why + "\n").utf8))
  exit(1)
}
func snapshot() -> [String: Any] {
  guard CFPreferencesAppSynchronize(cfBundle) else { stop("sync failed") }
  var data = [String: Any]()
  for k in keys + watch {
    if let value = CFPreferencesCopyAppValue(k as CFString, cfBundle) { data[k] = value }
  }
  return data
}
func apps() -> [NSRunningApplication] {
  NSRunningApplication.runningApplications(withBundleIdentifier: bundle)
}
func property(_ id: AudioObjectID, _ key: AudioObjectPropertySelector) -> [UInt32]? {
  var addr = AudioObjectPropertyAddress(
    mSelector: key, mScope: kAudioObjectPropertyScopeGlobal,
    mElement: kAudioObjectPropertyElementMain)
  var size: UInt32 = 0
  guard AudioObjectGetPropertyDataSize(id, &addr, 0, nil, &size) == noErr else { return nil }
  if size == 0 { return [] }
  var result = [UInt32](repeating: 0, count: Int(size) / 4)
  guard AudioObjectGetPropertyData(id, &addr, 0, nil, &size, &result) == noErr else {
    return nil
  }
  return Array(result.prefix(Int(size) / 4))
}
// true: the app has audio input or output running; nil: the state could not be read.
func audioActive(_ pid: pid_t) -> Bool? {
  guard
    let list = property(
      AudioObjectID(kAudioObjectSystemObject), kAudioHardwarePropertyProcessObjectList)
  else { return nil }
  for id in list {
    guard let owner = property(id, kAudioProcessPropertyPID) else { return nil }
    if owner.first == UInt32(pid) {
      guard let running = property(id, kAudioProcessPropertyIsRunning) else { return nil }
      if running.first != 0 { return true }
    }
  }
  return false
}
// Sample across a grace period; the run loop must spin for isActive to update.
func idle(_ app: NSRunningApplication) {
  let pid = app.processIdentifier
  guard pid > 0 else { stop("FluidVoice not ready") }
  for sample in 0..<7 {
    if sample > 0 { RunLoop.current.run(until: Date().addingTimeInterval(0.25)) }
    guard !app.isTerminated, !app.isActive, app.isFinishedLaunching,
      app.bundleURL?.path == "/Applications/FluidVoice.app"
    else { stop("FluidVoice active or starting") }
    var state = audioActive(pid)
    for _ in 0..<3 where state == nil {
      RunLoop.current.run(until: Date().addingTimeInterval(0.05))
      state = audioActive(pid)
    }
    guard let busy = state else { stop("audio state unavailable") }
    if busy { stop("audio in progress") }
  }
}
func checkShortcut() {
  var ref: EventHotKeyRef?
  let status = RegisterEventHotKey(
    14, UInt32(cmdKey | optionKey | controlKey), EventHotKeyID(signature: 0x5a53_4556, id: 1),
    GetApplicationEventTarget(), 0, &ref)
  guard status == noErr, let ref = ref else { stop("system shortcut conflict") }
  UnregisterEventHotKey(ref)
}
switch action {
case "read":
  let data = try PropertyListSerialization.data(
    fromPropertyList: snapshot(), format: .binary, options: 0)
  FileHandle.standardOutput.write(data)
case "check", "close":
  if action == "check" { checkShortcut() }
  let running = apps()
  guard running.count <= 1 else { stop("multiple FluidVoice processes") }
  guard let app = running.first else {
    print("closed")
    exit(0)
  }
  idle(app)
  if action == "close" {
    // Polite quit only; never force quit.
    guard app.terminate() else { stop("app did not accept quit") }
    for _ in 0..<100 {
      if app.isTerminated {
        print("closed cleanly")
        exit(0)
      }
      RunLoop.current.run(until: Date().addingTimeInterval(0.1))
    }
    stop("app still busy")
  }
  print("idle")
case "write":
  guard apps().isEmpty else { stop("settings require idle, closed app") }
  let data = FileHandle.standardInput.readDataToEndOfFile()
  guard
    let spec = try PropertyListSerialization.propertyList(from: data, format: nil)
      as? [String: Any], let before = spec["before"] as? [String: Any],
    let after = spec["after"] as? [String: Any],
    NSDictionary(dictionary: before).isEqual(to: snapshot())
  else { stop("settings changed") }
  for k in keys {
    if before[k] == nil && after[k] == nil { continue }
    if let old = before[k] as? NSObject, old.isEqual(after[k]) { continue }
    if let value = after[k] {
      CFPreferencesSetAppValue(k as CFString, value as CFPropertyList, cfBundle)
    } else {
      CFPreferencesSetAppValue(k as CFString, nil, cfBundle)
    }
  }
  guard CFPreferencesAppSynchronize(cfBundle),
    NSDictionary(dictionary: after).isEqual(to: snapshot())
  else { stop("readback mismatch") }
  print("settings readback ok")
default: stop("invalid action")
}
