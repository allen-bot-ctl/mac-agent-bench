// 前置检查 §5.3：读某个应用的辅助功能树，报告角色分布、窗口数、能读出的文字，以及期望字符串是否出现。
// 用法：axprobe <bundle id> [期望字符串...]   输出一行 JSON
import AppKit
import ApplicationServices
let bid = CommandLine.arguments[1]
let wants = Array(CommandLine.arguments.dropFirst(2))
func attr(_ e: AXUIElement, _ a: String) -> AnyObject? { var v: AnyObject?; return AXUIElementCopyAttributeValue(e, a as CFString, &v) == .success ? v : nil }
func emit(_ o: [String: Any]) { let d = try! JSONSerialization.data(withJSONObject: o); print(String(data: d, encoding: .utf8)!) }
guard let app = NSRunningApplication.runningApplications(withBundleIdentifier: bid).first else { emit(["running": false, "bundle": bid, "trusted": AXIsProcessTrusted()]); exit(0) }
let root = AXUIElementCreateApplication(app.processIdentifier)
let windows = (attr(root, kAXWindowsAttribute) as? [AXUIElement]) ?? []
var roles: [String: Int] = [:]
var texts: [String] = []
var found: [String: Bool] = [:]
for w in wants { found[w] = false }
var queue: [(AXUIElement, Int)] = [(root, 0)]
var seen = 0, maxDepth = 0
while !queue.isEmpty && seen < 8000 {
  let (e, d) = queue.removeFirst(); seen += 1; maxDepth = max(maxDepth, d)
  let role = (attr(e, kAXRoleAttribute) as? String) ?? "?"
  let sub = (attr(e, kAXSubroleAttribute) as? String) ?? ""
  roles[sub.isEmpty ? role : role + "/" + sub, default: 0] += 1
  for a in [kAXValueAttribute, kAXTitleAttribute, kAXDescriptionAttribute] {
    if let s = attr(e, a) as? String, !s.isEmpty {
      if texts.count < 80 { texts.append(role + "." + a.replacingOccurrences(of: "AX", with: "") + "=" + String(s.prefix(80))) }
      for w in wants where s.contains(w) { found[w] = true }
    }
  }
  if let kids = attr(e, kAXChildrenAttribute) as? [AXUIElement] { for k in kids { queue.append((k, d + 1)) } }
}
let top = roles.sorted { $0.value > $1.value }.prefix(25).map { ["role": $0.key, "n": $0.value] }
emit(["running": true, "bundle": bid, "trusted": AXIsProcessTrusted(), "windows": windows.count, "nodes": seen, "maxDepth": maxDepth, "roles": top, "found": found, "texts": texts])
