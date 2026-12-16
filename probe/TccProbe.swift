import Foundation
import ApplicationServices
import CoreGraphics
let ax = AXIsProcessTrusted()
let sc = CGPreflightScreenCaptureAccess()
let out = CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : "/tmp/tccprobe"
let p = Process()
p.executableURL = URL(fileURLWithPath: "/usr/sbin/screencapture")
p.arguments = ["-x", out + ".png"]
var shotRc: Int32 = -1
do { try p.run(); p.waitUntilExit(); shotRc = p.terminationStatus } catch {}
let s = "{\"bundle\":\"\(Bundle.main.bundleIdentifier ?? "none")\",\"ax\":\(ax),\"screen_preflight\":\(sc),\"shot_rc\":\(shotRc)}"
try? s.write(toFile: out + ".json", atomically: true, encoding: .utf8)
print(s)
