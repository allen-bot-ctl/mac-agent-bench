// 独立判分：读取某个应用辅助功能树里的全部文字值，输出 JSON（不信模型自述，0.2.0 §8-1）
import AppKit
import ApplicationServices
let bid = CommandLine.arguments[1]
guard let app = NSRunningApplication.runningApplications(withBundleIdentifier: bid).first else { print("[]"); exit(0) }
let root = AXUIElementCreateApplication(app.processIdentifier)
func attr(_ e: AXUIElement, _ a: String) -> AnyObject? { var v: AnyObject?; return AXUIElementCopyAttributeValue(e, a as CFString, &v) == .success ? v : nil }
var out: [[String: String]] = []
var queue: [AXUIElement] = [root]; var seen = 0
while !queue.isEmpty && seen < 6000 {
  let e = queue.removeFirst(); seen += 1
  let role = (attr(e, kAXRoleAttribute) as? String) ?? ""
  for a in [kAXValueAttribute, kAXTitleAttribute, kAXDescriptionAttribute] {
    if let s = attr(e, a) as? String, !s.isEmpty { out.append(["role": role, "attr": a, "v": s]) }
    else if let n = attr(e, a) as? NSNumber, a == kAXValueAttribute, role == "AXStaticText" { out.append(["role": role, "attr": a, "v": n.stringValue]) }
  }
  if let kids = attr(e, kAXChildrenAttribute) as? [AXUIElement] { queue.append(contentsOf: kids) }
}
let d = try! JSONSerialization.data(withJSONObject: out)
print(String(data: d, encoding: .utf8)!)
