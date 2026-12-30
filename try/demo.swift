import CryptoKit
// what a C caller sees
@_cdecl("sha256") public func sha256(_ p: UnsafePointer<UInt8>, _ n: Int, _ out: UnsafeMutablePointer<UInt8>) {
    for (i, b) in SHA256.hash(data: UnsafeBufferPointer(start: p, count: n)).enumerated() { out[i] = b }
}
// ordinary Swift, no C name
public func plain_add(_ a: Int, _ b: Int) -> Int { return a + b }
import Foundation
// a Swift class that Objective-C sees
@objc(Greeter) public class Greeter: NSObject {
    var times = 0
    @objc public func greet(_ name: String) -> String { times += 1; return "hello \(name), \(times)" }
    @objc public func each(_ n: Int, call: (Int) -> Void) { for i in 0..<n { call(i) } }
}
