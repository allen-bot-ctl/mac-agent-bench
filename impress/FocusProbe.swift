// 不抢焦点采样 §5.5：每 200 ms 记一次最前应用的 bundle id 和鼠标位置（JSONL），直到被 SIGTERM/SIGINT 结束。
//   focusprobe sample OUT.jsonl     采样
//   focusprobe nudge DX DY          把鼠标移动 (DX,DY)（只用于判官自检里的负例）
import AppKit
import CoreGraphics
func mouse() -> CGPoint { CGEvent(source: nil)?.location ?? CGPoint(x: -1, y: -1) }
func shell(_ args: [String]) -> String {
  let p = Process(); p.executableURL = URL(fileURLWithPath: args[0]); p.arguments = Array(args.dropFirst())
  let pipe = Pipe(); p.standardOutput = pipe; p.standardError = Pipe()
  do { try p.run() } catch { return "" }
  p.waitUntilExit()
  return String(data: pipe.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8) ?? ""
}
func lsFront() -> String {
  let asn = shell(["/usr/bin/lsappinfo", "front"]).trimmingCharacters(in: .whitespacesAndNewlines)
  if asn.isEmpty { return "" }
  let info = shell(["/usr/bin/lsappinfo", "info", "-only", "bundleid", asn])
  if let r = info.range(of: "=\"") { return String(info[r.upperBound...]).trimmingCharacters(in: CharacterSet(charactersIn: "\"\n ")) }
  return ""
}
let args = CommandLine.arguments
if args.count >= 4 && args[1] == "nudge" {
  let p = mouse(); CGWarpMouseCursorPosition(CGPoint(x: p.x + Double(args[2])!, y: p.y + Double(args[3])!)); exit(0)
}
guard args.count >= 3 && args[1] == "sample" else { print("usage"); exit(2) }
FileManager.default.createFile(atPath: args[2], contents: nil)
let fh = FileHandle(forWritingAtPath: args[2])!
var stop = false
signal(SIGTERM) { _ in stop = true }
signal(SIGINT) { _ in stop = true }
let t0 = Date(); var n = 0
while !stop {
  RunLoop.current.run(until: Date().addingTimeInterval(0.2))   // 让 NSWorkspace 收到前台切换通知
  let f = NSWorkspace.shared.frontmostApplication
  let m = mouse()
  var o: [String: Any] = ["t": Int(Date().timeIntervalSince(t0) * 1000), "front": f?.bundleIdentifier ?? "nil", "pid": Int(f?.processIdentifier ?? -1), "x": m.x, "y": m.y]
  if n % 5 == 0 { o["ls"] = lsFront() }   // 每秒再用 lsappinfo 对一次，防止 NSWorkspace 缓存过期
  n += 1
  fh.write((String(data: try! JSONSerialization.data(withJSONObject: o), encoding: .utf8)! + "\n").data(using: .utf8)!)
}
