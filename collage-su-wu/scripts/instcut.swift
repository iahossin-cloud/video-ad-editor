// instcut (ماك بس واختياري): كل غرض يلقاه Apple Vision بملف لحاله بنفس مقاس الصورة ومكانه
// البناء مرة وحدة: swiftc -O instcut.swift -o instcut
// instcut <in.png> <outdir>
// يطلّع <outdir>/inst_NN.png (RGBA بمقاس الصورة) ويطبع عدد الأغراض
import Foundation
import Vision
import CoreImage

let a = CommandLine.arguments
guard a.count >= 3 else { print("usage: instcut <in> <outdir>"); exit(2) }
let outdir = URL(fileURLWithPath: a[2], isDirectory: true)
try? FileManager.default.createDirectory(at: outdir, withIntermediateDirectories: true)
guard let img = CIImage(contentsOf: URL(fileURLWithPath: a[1])) else { print("cannot read"); exit(2) }
let req = VNGenerateForegroundInstanceMaskRequest()
let h = VNImageRequestHandler(ciImage: img, options: [:])
try h.perform([req])
guard let r = req.results?.first else { print("instances=0"); exit(3) }
let ctx = CIContext()
let cs = CGColorSpace(name: CGColorSpace.sRGB)!
for i in r.allInstances {
    let buf = try r.generateMaskedImage(ofInstances: IndexSet(integer: i), from: h, croppedToInstancesExtent: false)
    let f = outdir.appendingPathComponent(String(format: "inst_%02d.png", i))
    try ctx.writePNGRepresentation(of: CIImage(cvPixelBuffer: buf), to: f, format: .RGBA8, colorSpace: cs)
}
print("instances=\(r.allInstances.count)")
