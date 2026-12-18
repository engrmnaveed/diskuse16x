import AVFoundation
import Foundation
import Speech

/// Writes what it hears in each WAV file, one line each, with macOS's on-device speech model.
/// voice.py compares that with the script, since a speech model can garble a word. It uses a
/// model macOS already has, and never downloads one.
@main struct Transcribe {
    static func main() async throws {
        guard let locale = await SpeechTranscriber.installedLocales.first(where: { $0.identifier(.bcp47) == "en-US" })
        else { FileHandle.standardError.write(Data("No on-device English speech model.\n".utf8)); exit(3) }
        for path in CommandLine.arguments.dropFirst() {
            let transcriber = SpeechTranscriber(locale: locale, preset: .transcription)
            let analyzer = SpeechAnalyzer(modules: [transcriber])
            let file = try AVAudioFile(forReading: URL(filePath: path))
            async let text = transcriber.results.reduce(into: "") { $0 += String($1.text.characters) }
            if let end = try await analyzer.analyzeSequence(from: file) {
                try await analyzer.finalizeAndFinish(through: end)
            } else {
                await analyzer.cancelAndFinishNow()
            }
            print(path, try await text, separator: "\t")
        }
    }
}
