import Foundation
import CoreImage
import ImageIO
import UniformTypeIdentifiers

// Genera el código QR del repositorio para las portadas de la memoria y de la documentación técnica.
// Uso: swift scripts/generar_qr_repositorio.swift https://github.com/AlejandroVarela05/AquaTwin-Sentinel assets/qr_repositorio_github.png
let args = CommandLine.arguments
let url = args[1]
let out = URL(fileURLWithPath: args[2])

let filtro = CIFilter(name: "CIQRCodeGenerator")!
filtro.setValue(url.data(using: .utf8)!, forKey: "inputMessage")
filtro.setValue("M", forKey: "inputCorrectionLevel")
let base = filtro.outputImage!
// Escalado sin interpolación para que los módulos queden nítidos
let escala: CGFloat = 24
let grande = base.samplingNearest().transformed(by: CGAffineTransform(scaleX: escala, y: escala))
// Margen blanco (zona de silencio) de 4 módulos
let margen = 4 * escala
let lienzo = CIImage(color: CIColor.white).cropped(to: grande.extent.insetBy(dx: -margen, dy: -margen))
let final = grande.composited(over: lienzo)

let ctx = CIContext()
let cg = ctx.createCGImage(final, from: final.extent)!
let dest = CGImageDestinationCreateWithURL(out as CFURL, UTType.png.identifier as CFString, 1, nil)!
CGImageDestinationAddImage(dest, cg, nil)
CGImageDestinationFinalize(dest)
print("generado \(cg.width)x\(cg.height) px")

// Comprobación: leer el QR recién generado con el detector del sistema
let leido = CIImage(contentsOf: out)!
let detector = CIDetector(ofType: CIDetectorTypeQRCode, context: ctx, options: [CIDetectorAccuracy: CIDetectorAccuracyHigh])!
let textos = detector.features(in: leido).compactMap { ($0 as? CIQRCodeFeature)?.messageString }
print("leído: \(textos)")
print(textos == [url] ? "OK: el QR contiene exactamente la URL" : "ERROR: no coincide")
