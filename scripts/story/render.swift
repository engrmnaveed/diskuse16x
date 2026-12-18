import AppKit
import CoreText
import Foundation

// Draws the CLI story's frames from the timeline that build.py writes.
//
//   render TIMELINE FROM TO        raw BGRA frames FROM..<TO on standard output, for FFmpeg
//   render TIMELINE --still FRAME FILE.png
//
// Every position is in a 1920 x 1080 frame with the origin at the top left.

// MARK: Timeline

struct Span: Decodable { let c: Int; let t: String; let f: UInt32; let b: UInt32?; let w: Bool }

struct Item: Decodable {
    let type: String
    let t0: Double, t1: Double
    let x: Double, y: Double
    var w: Double?, h: Double?, x2: Double?, y2: Double?
    var text: String?, size: Double?, color: UInt32?, font: String?, weight: Double?, align: String?, anim: String?
    var fill: UInt32?, stroke: UInt32?, r: Double?, lw: Double?, alpha: Double?
    var arrow: Bool?, flow: Bool?, name: String?, pan: Double?
}

struct Head: Decodable { let t0: Double, t1: Double; let text: String }
struct Key: Decodable { let t: Double; let label: String }
struct Mark: Decodable { let t0: Double, t1: Double; let c: Double, r: Double, w: Double, h: Double; let label: String?; let color: UInt32 }
/// One stretch of time in which the terminal shows the same rows, or types one command.
struct View: Decodable {
    let t0: Double, t1: Double
    let rows: [[Span]]
    var typeRow: Int?, typeFrom: Double?, typeTo: Double?, prompt: String?, command: String?
    var reveal: Int?  // rows from here on fade in
}

struct Window: Decodable {
    let title: String
    let cols: Int, rows: Int
    let views: [View], marks: [Mark], keys: [Key]
}

struct Scene: Decodable {
    let t0: Double, t1: Double
    let chapter: Int
    let heads: [Head], items: [Item]
    var window: Window?
}

struct Timeline: Decodable {
    let fps: Int
    let duration: Double
    var plain: Bool?  // a picture on its own, without the chapter and the progress line
    let fonts: [String]
    let images: [String: String]
    let chapters: [String]
    let chapterStarts: [Double]
    let scenes: [Scene]
}

// MARK: Motion

func clamp(_ value: Double, _ low: Double = 0, _ high: Double = 1) -> Double { min(max(value, low), high) }
func ease(_ value: Double) -> Double { let t = clamp(value); return t * t * (3 - 2 * t) }
func easeOut(_ value: Double) -> Double { 1 - pow(1 - clamp(value), 3) }
func backOut(_ value: Double) -> Double {
    let t = clamp(value) - 1
    return 1 + 2.2 * t * t * t + 1.2 * t * t
}

// MARK: Drawing

let mint: UInt32 = 0x4DF2CF
let space = CGColorSpace(name: CGColorSpace.sRGB)!

func color(_ value: UInt32, _ alpha: Double = 1) -> CGColor {
    CGColor(colorSpace: space, components: [CGFloat((value >> 16) & 255) / 255, CGFloat((value >> 8) & 255) / 255,
                                            CGFloat(value & 255) / 255, CGFloat(alpha)])!
}

final class Renderer {
    static let size = CGSize(width: 1920, height: 1080)
    let timeline: Timeline
    let context: CGContext
    private var fonts: [String: CTFont] = [:]
    private var lines: [String: CTLine] = [:]
    private var images: [String: CGImage] = [:]
    private var backdrop: CGImage!
    private var glow: CGImage!

    init(_ timeline: Timeline) {
        self.timeline = timeline
        context = Renderer.canvas(Int(Renderer.size.width), Int(Renderer.size.height))
        for path in timeline.fonts { CTFontManagerRegisterFontsForURL(URL(filePath: path) as CFURL, .process, nil) }
        for (name, path) in timeline.images {
            guard let source = CGImageSourceCreateWithURL(URL(filePath: path) as CFURL, nil),
                  let image = CGImageSourceCreateImageAtIndex(source, 0, nil) else { fatalError("No image at \(path)") }
            images[name] = image
        }
        backdrop = drawBackdrop()
        glow = drawGlow()
    }

    /// A bitmap with the origin at the top left.
    static func canvas(_ width: Int, _ height: Int) -> CGContext {
        let info = CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue
        let context = CGContext(data: nil, width: width, height: height, bitsPerComponent: 8, bytesPerRow: width * 4,
                                space: space, bitmapInfo: info)!
        context.translateBy(x: 0, y: CGFloat(height))
        context.scaleBy(x: 1, y: -1)
        context.interpolationQuality = .high
        return context
    }

    private func drawBackdrop() -> CGImage {
        let canvas = Renderer.canvas(1920, 1080)
        let gradient = CGGradient(colorsSpace: space, colors: [color(0x0A1722), color(0x060E16)] as CFArray, locations: [0, 1])!
        canvas.drawLinearGradient(gradient, start: .zero, end: CGPoint(x: 0, y: 1080), options: [])
        canvas.setStrokeColor(color(0x5FB8C8, 0.045))
        canvas.setLineWidth(1)
        for x in stride(from: 0.5, through: 1920, by: 60) { canvas.move(to: CGPoint(x: x, y: 0)); canvas.addLine(to: CGPoint(x: x, y: 1080)) }
        for y in stride(from: 0.5, through: 1080, by: 60) { canvas.move(to: CGPoint(x: 0, y: y)); canvas.addLine(to: CGPoint(x: 1920, y: y)) }
        canvas.strokePath()
        return canvas.makeImage()!
    }

    private func drawGlow() -> CGImage {
        let canvas = Renderer.canvas(1000, 1000)
        let gradient = CGGradient(colorsSpace: space, colors: [color(0x1C8F86, 0.34), color(0x1C8F86, 0)] as CFArray, locations: [0, 1])!
        canvas.drawRadialGradient(gradient, startCenter: CGPoint(x: 500, y: 500), startRadius: 0,
                                  endCenter: CGPoint(x: 500, y: 500), endRadius: 500, options: [])
        return canvas.makeImage()!
    }

    private func font(_ role: String, _ size: Double, _ weight: Double) -> CTFont {
        let key = "\(role)|\(size)|\(weight)"
        if let font = fonts[key] { return font }
        let family = ["head": "Space Grotesk", "mono": "JetBrains Mono", "text": "Inter Variable"][role] ?? "Inter Variable"
        // 'wght' is the variable fonts' weight axis.
        let descriptor = CTFontDescriptorCreateWithAttributes([
            kCTFontFamilyNameAttribute: family,
            kCTFontVariationAttribute: [0x77676874: min(weight, role == "head" ? 700 : 800)],
        ] as CFDictionary)
        let font = CTFontCreateWithFontDescriptor(descriptor, size, nil)
        guard CTFontCopyFamilyName(font) as String == family else { fatalError("The font \(family) isn't loaded.") }
        fonts[key] = font
        return font
    }

    private func ctLine(_ text: String, _ role: String, _ size: Double, _ weight: Double, _ value: UInt32) -> CTLine {
        let key = "\(role)|\(size)|\(weight)|\(value)|\(text)"
        if let line = lines[key] { return line }
        // Printed words take a curved apostrophe. Commands keep the straight one.
        let text = role == "mono" ? text : text.replacingOccurrences(of: "'", with: "’")
        let attributes: [NSAttributedString.Key: Any] = [
            .init(kCTFontAttributeName as String): font(role, size, weight),
            .init(kCTForegroundColorAttributeName as String): color(value),
            .init(kCTLigatureAttributeName as String): 0,
        ]
        let line = CTLineCreateWithAttributedString(NSAttributedString(string: text, attributes: attributes))
        if lines.count > 6000 { lines.removeAll() }
        lines[key] = line
        return line
    }

    private func draw(_ line: CTLine, _ x: Double, _ baseline: Double) {
        context.saveGState()
        context.translateBy(x: x, y: baseline)
        context.scaleBy(x: 1, y: -1)
        context.textMatrix = .identity
        context.textPosition = .zero
        CTLineDraw(line, context)
        context.restoreGState()
    }

    private func put(_ image: CGImage, in rect: CGRect) {
        context.saveGState()
        context.translateBy(x: rect.minX, y: rect.maxY)
        context.scaleBy(x: 1, y: -1)
        context.draw(image, in: CGRect(origin: .zero, size: rect.size))
        context.restoreGState()
    }

    private func rounded(_ rect: CGRect, _ radius: Double) -> CGPath {
        let limit = max(0, min(radius, rect.width / 2, rect.height / 2))
        return CGPath(roundedRect: rect, cornerWidth: limit, cornerHeight: limit, transform: nil)
    }

    private func faded(_ alpha: Double, _ body: () -> Void) {
        guard alpha > 0.002 else { return }
        context.saveGState()
        context.setAlpha(alpha)
        if alpha < 0.999 { context.beginTransparencyLayer(auxiliaryInfo: nil) }
        body()
        if alpha < 0.999 { context.endTransparencyLayer() }
        context.restoreGState()
    }

    // MARK: A frame

    func render(_ time: Double) {
        context.saveGState()
        put(backdrop, in: CGRect(origin: .zero, size: Renderer.size))
        let drift = sin(time / 9) * 160
        put(glow, in: CGRect(x: 1150 + drift, y: -420 + cos(time / 11) * 90, width: 1300, height: 1300))
        put(glow, in: CGRect(x: -520 - drift * 0.6, y: 420 + sin(time / 13) * 80, width: 1150, height: 1150))

        // Scenes overlap by a short crossfade.
        let fade = 0.36
        for (index, scene) in timeline.scenes.enumerated() where time >= scene.t0 - fade / 2 && time < scene.t1 + fade / 2 {
            let fadeIn = index == 0 ? ease((time - scene.t0) / 0.8) : ease((time - scene.t0 + fade / 2) / fade)
            let fadeOut = index == timeline.scenes.count - 1 ? ease((scene.t1 - time) / 1.4) : ease((scene.t1 + fade / 2 - time) / fade)
            faded(min(fadeIn, fadeOut)) { draw(scene, time) }
        }
        if timeline.plain != true { chrome(time) }
        context.restoreGState()
    }

    /// The chapter's name at the top and the progress line at the bottom.
    private func chrome(_ time: Double) {
        let chapter = timeline.chapterStarts.lastIndex { $0 <= time } ?? 0
        let shown = min(ease((time - timeline.chapterStarts[chapter] - 0.2) / 0.5), ease((timeline.duration - time) / 1.4))
        faded(shown) {
            let number = ctLine(String(format: "%02d", chapter + 1), "mono", 24, 700, mint)
            draw(number, 80, 66)
            draw(ctLine(timeline.chapters[chapter], "text", 24, 600, 0x9DB4C2), 124, 66)
            let brand = ctLine("DiskUse16x", "head", 24, 600, 0x6F8797)
            draw(brand, 1840 - CTLineGetTypographicBounds(brand, nil, nil, nil), 66)
        }
        context.setFillColor(color(0xFFFFFF, 0.07))
        context.fill(CGRect(x: 0, y: 1074, width: 1920, height: 6))
        context.setFillColor(color(mint, 0.85))
        context.fill(CGRect(x: 0, y: 1074, width: 1920 * clamp(time / timeline.duration), height: 6))
        for start in timeline.chapterStarts.dropFirst() {
            context.setFillColor(color(0x060E16))
            context.fill(CGRect(x: 1920 * start / timeline.duration - 1.5, y: 1074, width: 3, height: 6))
        }
    }

    private func draw(_ scene: Scene, _ time: Double) {
        if let window = scene.window { draw(window, scene, time) }
        for item in scene.items where time >= item.t0 && time < item.t1 + 0.3 { draw(item, time) }
        for head in scene.heads where time >= head.t0 - 0.02 && time < head.t1 + 0.2 {
            let shown = min(ease((time - head.t0) / 0.35), ease((head.t1 + 0.2 - time) / 0.2))
            faded(shown) {
                draw(ctLine(head.text, "head", 50, 700, 0xF4FAFD), 80, 134 + 14 * (1 - easeOut((time - head.t0) / 0.45)))
            }
        }
    }

    // MARK: Cards

    private func draw(_ item: Item, _ time: Double) {
        let age = time - item.t0
        let out = item.t1 < time ? 1 - clamp((time - item.t1) / 0.3) : 1
        let shown = ease(age / 0.38) * out
        let anim = item.anim ?? "fade"
        switch item.type {
        case "text":
            let line = ctLine(item.text ?? "", item.font ?? "text", item.size ?? 40, item.weight ?? 500, item.color ?? 0xFFFFFF)
            let width = CTLineGetTypographicBounds(line, nil, nil, nil)
            let left = item.align == "left" ? item.x : item.align == "right" ? item.x - width : item.x - width / 2
            faded(shown) {
                if anim == "pop" {
                    let scale = 0.86 + 0.14 * backOut(age / 0.45)
                    let middle = item.y - (item.size ?? 40) * 0.35
                    context.translateBy(x: left + width / 2, y: middle)
                    context.scaleBy(x: scale, y: scale)
                    context.translateBy(x: -left - width / 2, y: -middle)
                }
                draw(line, left, item.y + (anim == "rise" ? 22 * (1 - easeOut(age / 0.55)) : 0))
            }
        case "rect":
            var rect = CGRect(x: item.x, y: item.y, width: item.w ?? 0, height: item.h ?? 0)
            if anim == "grow" { rect.size.width = max(2, rect.width * easeOut(age / 0.9)) }
            if anim == "pop" {
                let inset = (1 - backOut(age / 0.45)) * 0.08
                rect = rect.insetBy(dx: rect.width * inset, dy: rect.height * inset)
            }
            faded(shown * (item.alpha ?? 1)) {
                let path = rounded(rect, item.r ?? 0)
                context.addPath(path)
                context.setFillColor(color(item.fill ?? 0))
                context.fillPath()
                context.addPath(path)
                context.setStrokeColor(color(item.stroke ?? 0))
                context.setLineWidth(item.lw ?? 2)
                context.strokePath()
            }
        case "line":
            let progress = easeOut(age / 0.6)
            let start = CGPoint(x: item.x, y: item.y), goal = CGPoint(x: item.x2 ?? 0, y: item.y2 ?? 0)
            let tip = CGPoint(x: start.x + (goal.x - start.x) * progress, y: start.y + (goal.y - start.y) * progress)
            faded(shown) {
                context.setStrokeColor(color(item.color ?? mint))
                context.setLineWidth(item.lw ?? 4)
                context.setLineCap(.round)
                context.move(to: start)
                context.addLine(to: tip)
                context.strokePath()
                if item.arrow == true && progress > 0.9 {
                    let angle = atan2(goal.y - start.y, goal.x - start.x)
                    for side in [-0.5, 0.5] {
                        context.move(to: tip)
                        context.addLine(to: CGPoint(x: tip.x - 26 * cos(angle + side), y: tip.y - 26 * sin(angle + side)))
                    }
                    context.strokePath()
                }
                if item.flow == true && progress > 0.95 {
                    context.setFillColor(color(0xFFFFFF))
                    for offset in 0..<4 {
                        let place = (age * 0.45 + Double(offset) / 4).truncatingRemainder(dividingBy: 1)
                        let point = CGPoint(x: start.x + (goal.x - start.x) * place, y: start.y + (goal.y - start.y) * place)
                        context.setAlpha(sin(place * .pi))
                        context.fillEllipse(in: CGRect(x: point.x - 8, y: point.y - 8, width: 16, height: 16))
                    }
                }
            }
        case "image":
            guard let image = images[item.name ?? ""] else { fatalError("No image named \(item.name ?? "")") }
            var rect = CGRect(x: item.x, y: item.y, width: item.w ?? 0, height: item.h ?? 0)
            if anim == "pop" {
                let inset = (1 - backOut(age / 0.5)) * 0.1
                rect = rect.insetBy(dx: rect.width * inset, dy: rect.height * inset)
            }
            faded(shown) {
                context.addPath(rounded(rect, item.r ?? 0))
                context.clip()
                let height = rect.width * Double(image.height) / Double(image.width)
                // A tall picture slides up slowly, to show more of it.
                let slide = min(item.pan ?? 0, max(0, height - rect.height)) * ease((age - 1.6) / 7)
                put(image, in: CGRect(x: rect.minX, y: rect.minY - slide, width: rect.width, height: height))
            }
        default:
            fatalError("Unknown item \(item.type)")
        }
    }

    // MARK: The terminal

    struct Grid {
        let origin: CGPoint, cell: Double, row: Double, frame: CGRect, size: Double
    }

    private func grid(_ window: Window) -> Grid {
        // As large as fits, so a short report is easy to read, but never huge.
        let pad = 34.0, bar = 46.0
        let cell = min(1572 / Double(window.cols), 750 / Double(window.rows) / 2.06, 22)
        let row = (cell * 2.06).rounded()
        let width = cell * Double(window.cols) + 2 * pad
        let height = bar + 2 * pad * 0.8 + row * Double(window.rows)
        let left = 960 - width / 2, top = max(176, 570 - height / 2)
        return Grid(origin: CGPoint(x: left + pad, y: top + bar + pad * 0.8), cell: cell, row: row,
                    frame: CGRect(x: left, y: top, width: width, height: height), size: cell / 0.6)
    }

    private func draw(_ window: Window, _ scene: Scene, _ time: Double) {
        let grid = grid(window)
        context.saveGState()
        context.setShadow(offset: CGSize(width: 0, height: -24), blur: 60, color: color(0x000000, 0.55))
        context.addPath(rounded(grid.frame, 18))
        context.setFillColor(color(0x0B1620))
        context.fillPath()
        context.restoreGState()
        context.saveGState()
        context.addPath(rounded(grid.frame, 18))
        context.clip()
        context.setFillColor(color(0x132532))
        context.fill(CGRect(x: grid.frame.minX, y: grid.frame.minY, width: grid.frame.width, height: 46))
        for (index, dot) in [UInt32(0xFF5F57), 0xFEBC2E, 0x28C840].enumerated() {
            context.setFillColor(color(dot, 0.9))
            context.fillEllipse(in: CGRect(x: grid.frame.minX + 22 + Double(index) * 24, y: grid.frame.minY + 16, width: 14, height: 14))
        }
        let title = ctLine(window.title, "text", 20, 500, 0x8FA6B5)
        draw(title, grid.frame.midX - CTLineGetTypographicBounds(title, nil, nil, nil) / 2, grid.frame.minY + 30)

        if let view = window.views.last(where: { $0.t0 <= time }) { draw(view, grid, time) }
        context.restoreGState()
        context.addPath(rounded(grid.frame, 18))
        context.setStrokeColor(color(0x2B4A5B))
        context.setLineWidth(1.5)
        context.strokePath()

        for mark in window.marks where time >= mark.t0 && time < mark.t1 + 0.22 { draw(mark, grid, time) }
        for key in window.keys where time >= key.t - 0.12 && time < key.t + 1.5 { draw(key, grid, time) }
    }

    private func draw(_ view: View, _ grid: Grid, _ time: Double) {
        for (index, row) in view.rows.enumerated() {
            let fadeIn = view.reveal.map { index >= $0 ? ease((time - view.t0 - Double(index - $0) * 0.018) / 0.14) : 1 } ?? 1
            guard fadeIn > 0 else { continue }
            context.setAlpha(fadeIn)
            draw(row, index, grid)
        }
        context.setAlpha(1)
        guard let row = view.typeRow, let command = view.command, let prompt = view.prompt else { return }
        let from = view.typeFrom ?? view.t0, to = view.typeTo ?? view.t0
        let share = to > from ? clamp((time - from) / (to - from)) : 1
        let typed = String(command.prefix(Int((Double(command.count) * share).rounded(.down))))
        let baseline = grid.origin.y + Double(row) * grid.row + grid.row * 0.7
        draw(ctLine(prompt, "mono", grid.size, 700, mint), grid.origin.x, baseline)
        let start = grid.origin.x + Double(prompt.count + 1) * grid.cell
        if !typed.isEmpty { draw(ctLine(typed, "mono", grid.size, 600, 0xF4FAFD), start, baseline) }
        let blinking = share <= 0 || share >= 1
        if !blinking || (time * 1.7).truncatingRemainder(dividingBy: 1) < 0.55 {
            context.setFillColor(color(mint, 0.9))
            context.fill(CGRect(x: start + Double(typed.count) * grid.cell + 1, y: baseline - grid.size * 0.82,
                                width: grid.cell - 2, height: grid.size * 1.08))
        }
    }

    private func draw(_ row: [Span], _ index: Int, _ grid: Grid) {
        let top = grid.origin.y + Double(index) * grid.row
        for span in row {
            let x = grid.origin.x + Double(span.c) * grid.cell
            if let background = span.b {
                context.setFillColor(color(background))
                context.fill(CGRect(x: x, y: top, width: Double(span.t.count) * grid.cell, height: grid.row))
            }
            // Cell by cell for anything but plain ASCII, so a wide glyph can't push the rest along.
            if span.t.utf8.count == span.t.count {
                draw(ctLine(span.t, "mono", grid.size, span.w ? 700 : 450, span.f), x, top + grid.row * 0.7)
            } else {
                for (offset, character) in span.t.enumerated() where character != " " {
                    cell(character, x + Double(offset) * grid.cell, top, span, grid)
                }
            }
        }
    }

    /// One cell. Bars and box lines are drawn as shapes, so they join across rows.
    private func cell(_ character: Character, _ x: Double, _ top: Double, _ span: Span, _ grid: Grid) {
        let middle = CGPoint(x: x + grid.cell / 2, y: top + grid.row / 2)
        func stroke(_ left: Bool, _ right: Bool, _ up: Bool, _ down: Bool) {
            context.setFillColor(color(span.f, 0.8))
            let thick = 2.0
            if left { context.fill(CGRect(x: x - 0.5, y: middle.y - thick / 2, width: grid.cell / 2 + 1, height: thick)) }
            if right { context.fill(CGRect(x: middle.x - 0.5, y: middle.y - thick / 2, width: grid.cell / 2 + 1, height: thick)) }
            if up { context.fill(CGRect(x: middle.x - thick / 2, y: top - 0.5, width: thick, height: grid.row / 2 + 1)) }
            if down { context.fill(CGRect(x: middle.x - thick / 2, y: middle.y - 0.5, width: thick, height: grid.row / 2 + 1)) }
        }
        switch character {
        case "█", "░":
            context.setFillColor(color(span.f, character == "█" ? 1 : 0.2))
            context.fill(CGRect(x: x, y: top + grid.row * 0.24, width: grid.cell + 0.4, height: grid.row * 0.52))
        case "─": stroke(true, true, false, false)
        case "│": stroke(false, false, true, true)
        case "┌": stroke(false, true, false, true)
        case "┐": stroke(true, false, false, true)
        case "└": stroke(false, true, true, false)
        case "┘": stroke(true, false, true, false)
        default:
            draw(ctLine(String(character), "mono", grid.size, span.w ? 700 : 450, span.f), x, top + grid.row * 0.7)
        }
    }

    /// A frame around some cells. The rest of the terminal dims a little.
    private func draw(_ mark: Mark, _ grid: Grid, _ time: Double) {
        let shown = min(ease((time - mark.t0) / 0.28), 1 - clamp((time - mark.t1) / 0.22))
        let spread = 14 * (1 - easeOut((time - mark.t0) / 0.4))
        let rect = CGRect(x: grid.origin.x + mark.c * grid.cell, y: grid.origin.y + mark.r * grid.row,
                          width: mark.w * grid.cell, height: mark.h * grid.row).insetBy(dx: -9 - spread, dy: -3 - spread)
        faded(shown) {
            let body = CGRect(x: grid.frame.minX, y: grid.frame.minY + 46, width: grid.frame.width, height: grid.frame.height - 46)
            context.saveGState()
            context.addPath(rounded(grid.frame, 18))
            context.clip()
            context.addRect(body)
            context.addPath(rounded(rect, 10))
            context.setFillColor(color(0x060E16, 0.5))
            context.fillPath(using: .evenOdd)
            context.restoreGState()
            context.addPath(rounded(rect, 10))
            context.setStrokeColor(color(mark.color))
            context.setLineWidth(3.5)
            context.strokePath()
            guard let label = mark.label else { return }
            let line = ctLine(label, "text", 28, 650, 0x06231F)
            let width = CTLineGetTypographicBounds(line, nil, nil, nil)
            let pill = CGRect(x: min(max(rect.midX - width / 2 - 20, grid.frame.minX + 20), grid.frame.maxX - width - 60),
                              y: rect.maxY + 16, width: width + 40, height: 52)
            context.addPath(rounded(pill, 26))
            context.setFillColor(color(mark.color))
            context.fillPath()
            draw(line, pill.minX + 20, pill.minY + 36)
        }
    }

    /// The key being pressed, as a keycap under the terminal's lower right corner.
    private func draw(_ key: Key, _ grid: Grid, _ time: Double) {
        let age = time - key.t + 0.12
        let shown = min(ease(age / 0.12), ease((1.62 - age) / 0.3))
        let line = ctLine(key.label, "mono", 40, 700, 0xF4FAFD)
        let width = max(104, CTLineGetTypographicBounds(line, nil, nil, nil) + 64)
        let press = age > 0.1 && age < 0.34 ? 7.0 : 0
        faded(shown) {
            let cap = CGRect(x: grid.frame.maxX - width, y: min(964, grid.frame.maxY + 24) + press, width: width, height: 78)
            context.setShadow(offset: CGSize(width: 0, height: -10), blur: 30, color: color(0x000000, 0.6))
            context.addPath(rounded(cap.offsetBy(dx: 0, dy: 9 - press), 18))
            context.setFillColor(color(0x0B5A50))
            context.fillPath()
            context.setShadow(offset: .zero, blur: 0, color: nil)
            context.addPath(rounded(cap, 20))
            context.setFillColor(color(0x17343C))
            context.fillPath()
            context.addPath(rounded(cap, 20))
            context.setStrokeColor(color(mint))
            context.setLineWidth(3)
            context.strokePath()
            draw(line, cap.midX - CTLineGetTypographicBounds(line, nil, nil, nil) / 2, cap.minY + 53)
        }
    }
}

// MARK: Command line

let arguments = CommandLine.arguments
guard arguments.count >= 4, let data = FileManager.default.contents(atPath: arguments[1]) else {
    FileHandle.standardError.write(Data("Usage: render TIMELINE FROM TO | TIMELINE --still FRAME FILE.png\n".utf8))
    exit(2)
}
let timeline = try JSONDecoder().decode(Timeline.self, from: data)
let renderer = Renderer(timeline)
if arguments[2] == "--still" {
    // Several stills in one run: --still FRAME FILE FRAME FILE …
    for index in stride(from: 3, to: arguments.count - 1, by: 2) {
        renderer.render(Double(arguments[index])! / Double(timeline.fps))
        let png = NSBitmapImageRep(cgImage: renderer.context.makeImage()!).representation(using: .png, properties: [:])!
        try png.write(to: URL(filePath: arguments[index + 1]))
    }
} else {
    let output = FileHandle.standardOutput.fileDescriptor
    for frame in Int(arguments[2])!..<Int(arguments[3])! {
        autoreleasepool {
            renderer.render(Double(frame) / Double(timeline.fps))
            var offset = 0
            let total = 1920 * 1080 * 4
            while offset < total {
                let written = write(output, renderer.context.data! + offset, total - offset)
                if written <= 0 { exit(1) }
                offset += written
            }
        }
    }
}
