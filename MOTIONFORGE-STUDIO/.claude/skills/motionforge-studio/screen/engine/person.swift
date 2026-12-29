// Finds the person in every frame, with the Vision library that is already inside macOS (nothing leaves the computer).
// person <folder with jpg frames> <output folder>   → one grey mask per frame + faces.json
// Based on personmask.swift by Majed Alzaabi (MIT, see CREDITS.md).
import Foundation
import Vision
import CoreImage

let a = CommandLine.arguments
guard a.count >= 3 else { print("usage: person <inDir> <outDir>"); exit(2) }
let inDir = a[1], outDir = a[2]
try? FileManager.default.createDirectory(atPath: outDir, withIntermediateDirectories: true)
let ctx = CIContext(options: [.useSoftwareRenderer: false])
let files = (try FileManager.default.contentsOfDirectory(atPath: inDir)).filter { $0.hasSuffix(".jpg") }.sorted()
let seg = VNGeneratePersonSegmentationRequest()
seg.qualityLevel = .accurate
seg.outputPixelFormat = kCVPixelFormatType_OneComponent8
let face = VNDetectFaceRectanglesRequest()

var meta: [[String: Any]] = []
for f in files {
    var row: [String: Any] = ["f": f]
    autoreleasepool {
        guard let img = CIImage(contentsOf: URL(fileURLWithPath: inDir + "/" + f)) else { return }
        let W = img.extent.width, H = img.extent.height
        let h = VNImageRequestHandler(ciImage: img, options: [:])
        do { try h.perform([seg, face]) } catch { return }
        guard let obs = seg.results?.first as? VNPixelBufferObservation else { return }
        var m = CIImage(cvPixelBuffer: obs.pixelBuffer)
        m = m.transformed(by: CGAffineTransform(scaleX: W / m.extent.width, y: H / m.extent.height))
        m = m.clampedToExtent().applyingFilter("CIGaussianBlur", parameters: [kCIInputRadiusKey: 1.5]).cropped(to: CGRect(x: 0, y: 0, width: W, height: H))
        let out = URL(fileURLWithPath: outDir + "/" + f.replacingOccurrences(of: ".jpg", with: ".png"))
        try? ctx.writePNGRepresentation(of: m, to: out, format: .L8, colorSpace: CGColorSpaceCreateDeviceGray())
        if let fo = (face.results as? [VNFaceObservation])?.max(by: { $0.boundingBox.width < $1.boundingBox.width }) {
            let b = fo.boundingBox
            row["face"] = [b.minX * W, (1 - b.maxY) * H, b.width * W, b.height * H]
        }
    }
    meta.append(row)
}
try JSONSerialization.data(withJSONObject: meta, options: []).write(to: URL(fileURLWithPath: outDir + "/faces.json"))
print("frames: \(meta.count)")
