// 独立判分/预检：读取某个应用辅助功能树（0.2.0 §8-1）。用法：axread <bundle id> [all|static|clear]
//  all    ：全部文字值（默认）
//  static ：只输出 AXStaticText 的 AXValue（按树顺序；计算器：先是算式、最后一个是结果显示区），不含按钮
//  clear  ：按下「All Clear / Clear」按钮（AX 按下，不动鼠标）
import AppKit
import ApplicationServices
let bid = CommandLine.arguments[1]
let mode = CommandLine.arguments.count > 2 ? CommandLine.arguments[2] : "all"
guard let app = NSRunningApplication.runningApplications(withBundleIdentifier: bid).first else { print(mode == "clear" ? "notrunning" : "[]"); exit(0) }
let root = AXUIElementCreateApplication(app.processIdentifier)
func attr(_ e: AXUIElement, _ a: String) -> AnyObject? { var v: AnyObject?; return AXUIElementCopyAttributeValue(e, a as CFString, &v) == .success ? v : nil }
var out: [[String: String]] = []
var statics: [String] = []
var queue: [AXUIElement] = [root]; var seen = 0
var pressed = false
while !queue.isEmpty && seen < 6000 {
  let e = queue.removeFirst(); seen += 1
  let role = (attr(e, kAXRoleAttribute) as? String) ?? ""
  if mode == "clear" && role == "AXButton" && !pressed {
    let d = (attr(e, kAXDescriptionAttribute) as? String) ?? ""
    if d == "All Clear" || d == "Clear" { AXUIElementPerformAction(e, kAXPressAction as CFString); pressed = true }
  }
  if mode == "static" {
    if role == "AXStaticText" {
      if let s = attr(e, kAXValueAttribute) as? String { statics.append(s) }
      else if let n = attr(e, kAXValueAttribute) as? NSNumber { statics.append(n.stringValue) }
    }
  } else if mode == "all" {
    for a in [kAXValueAttribute, kAXTitleAttribute, kAXDescriptionAttribute] {
      if let s = attr(e, a) as? String, !s.isEmpty { out.append(["role": role, "attr": a, "v": s]) }
      else if let n = attr(e, a) as? NSNumber, a == kAXValueAttribute, role == "AXStaticText" { out.append(["role": role, "attr": a, "v": n.stringValue]) }
    }
  }
  if let kids = attr(e, kAXChildrenAttribute) as? [AXUIElement] { queue.append(contentsOf: kids) }
}
if mode == "clear" { print(pressed ? "pressed" : "notfound"); exit(0) }
let obj: Any = mode == "static" ? statics : out
let d = try! JSONSerialization.data(withJSONObject: obj)
print(String(data: d, encoding: .utf8)!)
